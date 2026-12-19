#!/usr/bin/env python3
"""ZBX sonda v2: ajan canlılığı + komut yanıt döngüsü tespiti.

Yapar:
 1) zbx4/# ağacının TAMAMINA abone olur (presence dahil).
 2) 8. saniyede TEK sys.info komutu gönderir (from=ai, pc_cmd, qos=1).
 3) 75 sn dinler; kendi yayınladığı mesajları ayırt eder.
 4) Çıktı: presence tazeligi (ajan canli mi?), ret/yanit var mi,
    ve ajan kaynakli SIFRESIZ mesajlarin tam listesi.
Karar kurallari:
  - presence ts < 40 sn -> AJAN CANLI
  - kendi id'me eslesen ret -> KOMUT DONGUSU CALISIYOR
"""
import sys, os, json, time, base64, secrets
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import sifrele, coz, CFG
import paho.mqtt.client as mqtt

S = CFG['session_id']
BENIM = set()
kayitlar = []

def on_connect(c, u, f, rc, props=None):
    c.subscribe('zbx4/#', qos=0)
    print('[baglandi] zbx4/# abonesi kuruldu', flush=True)

def on_message(c, u, m):
    konu = m.topic
    ham = m.payload
    if konu.endswith('/presence'):
        try:
            govde = json.loads(ham.decode('utf-8', 'replace'))
        except Exception:
            govde = {'ham': ham[:80].decode('utf-8', 'replace')}
        kayitlar.append({'tur': 'presence', 'konu': konu, 'govde': govde,
                         'yerel_ts': time.time()})
        print('[PRESENCE]', json.dumps(govde, ensure_ascii=False)[:200], flush=True)
        return
    if ham.startswith(b'ZBX4.'):
        obj = coz(ham)
        if obj is None:
            kayitlar.append({'tur': 'sifreli_cozulemedi', 'konu': konu,
                             'uzunluk': len(ham)})
            print('[SIFRELI?] cozulemedi', konu, len(ham), flush=True)
            return
        benimmi = obj.get('id') in BENIM
        kayitlar.append({'tur': ('benim_kendi' if benimmi else 'DIS_KAYNAK'),
                         'konu': konu, 'tip': obj.get('type'),
                         'kimden': obj.get('from'), 'cmd': obj.get('cmd'),
                         'ret': obj.get('result') if not benimmi else None,
                         'obj': obj if not benimmi else None})
        etiket = 'KENDI' if benimmi else 'DIS_KAYNAK!!'
        print(f'[{etiket}]', konu, obj.get('type'), obj.get('from'),
              obj.get('cmd'), str(obj.get('result'))[:300] if not benimmi else '',
              flush=True)
    else:
        kayitlar.append({'tur': 'acik_metin', 'konu': konu,
                         'ilk': ham[:120].decode('utf-8', 'replace')})
        print('[ACIK]', konu, ham[:120].decode('utf-8', 'replace'), flush=True)

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                client_id='sonda2-' + secrets.token_hex(4))
c.on_connect = on_connect
c.on_message = on_message
c.connect(CFG['broker'], CFG['port'], 30)
c.loop_start()
time.sleep(8)

cid = secrets.token_hex(8)
BENIM.add(cid)
zarf = {'type': 'cmd', 'id': cid, 'ts': time.time(), 'from': 'ai',
        'token': CFG['auth_token'], 'cmd': 'sys.info', 'args': {}}
c.publish(f'zbx4/{S}/pc_cmd', sifrele(zarf), qos=1)
print(f'[GONDERILDI] sys.info id={cid} -> zbx4/{S}/pc_cmd', flush=True)

time.sleep(67)
c.loop_stop(); c.disconnect()

# ---- kararlama ----
simdi = time.time()
presence_ts = [k['govde'].get('ts') for k in kayitlar if k['tur'] == 'presence']
en_taze = max([t for t in presence_ts if t], default=None)
canli = en_taze and (simdi - en_taze) < 40
ret_var = any(k['tur'] == 'DIS_KAYNAK' and k.get('tip') == 'ret' for k in kayitlar)
dis_kaynak = [k for k in kayitlar if k['tur'] == 'DIS_KAYNAK']

rapor = {
    'sure_sn': 75, 'ajan_canli': bool(canli),
    'en_taze_presence_ts': en_taze, 'guncel_fark_sn': round(simdi - en_taze, 1) if en_taze else None,
    'presence_sayisi': len(presence_ts),
    'ret_geldi': ret_var, 'dis_kaynak_sayisi': len(dis_kaynak),
    'karar': ('KOMUT DONGUSU CALISIYOR' if ret_var else
              ('AJAN CANLI AMA KOMUTA YANIT YOK — protokol/tip sorunu' if canli else
               'AJAN YOK (presence taze degil) — konsol kapali olabilir')),
}
print('\n==== KARAR ====')
print(json.dumps(rapor, ensure_ascii=False, indent=1))
json.dump({'rapor': rapor, 'kayitlar': kayitlar},
          open('/home/z/my-project/scripts/zbx_sonda2.json', 'w'), indent=1, default=str)
