#!/usr/bin/env python3
"""V482-2: Zarf varyant matrisi (sozdizimi duzeltmesi: 'from' rezerve kelime)."""
import sys, os, json, time, secrets
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import sifrele, coz, CFG
import paho.mqtt.client as mqtt

S = CFG['session_id']
TOKEN = CFG['auth_token']
kayitlar = []

def on_connect(c, u, f, rc, props=None):
    c.subscribe('zbx4/#', qos=0)

def on_message(c, u, m):
    if m.topic.endswith('/presence'):
        return
    if not m.payload.startswith(b'ZBX4.'):
        return
    obj = coz(m.payload)
    if obj is None:
        kayitlar.append({'tur': 'baska_session', 'konu': m.topic, 'ts': time.time()})
        print('[DIS-SESSION]', m.topic, len(m.payload), flush=True)
        return
    kim = obj.get('id', '')
    benim = kim.startswith('v') and kim[1:].isdigit()
    kayitlar.append({'tur': 'benim' if benim else 'YANIT', 'konu': m.topic,
                     'obj': obj, 'ts': time.time()})
    print(('[KENDI ' + kim + ']') if benim else ('[YANIT!! ' + kim + ']'),
          m.topic, json.dumps(obj, ensure_ascii=False, default=str)[:300], flush=True)

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='matris-' + secrets.token_hex(4))
c.on_connect = on_connect
c.on_message = on_message
c.connect(CFG['broker'], CFG['port'], 30)
c.loop_start()
time.sleep(2)

def temel(v):
    return {'type': 'cmd', 'id': f'v{v}', 'ts': int(time.time()),
            'from': 'ai', 'token': TOKEN, 'cmd': 'sys.info', 'args': {}}

def sil(d, *anahtarlar):
    return {k: x for k, x in d.items() if k not in anahtarlar}

varyantlar = [
    ('v1_orta_float_ts', {**temel(1), 'ts': time.time()}),
    ('v2_args_yok', sil(temel(2), 'args')),
    ('v3_from_pc', {**temel(3), 'from': 'pc'}),
    ('v4_from_yok', sil(temel(4), 'from')),
    ('v5_params', {**sil(temel(5), 'args'), 'params': {}}),
    ('v6_to_pc', {**temel(6), 'to': 'pc'}),
    ('v7_auth_alani', {**sil(temel(7), 'token'), 'auth': TOKEN}),
    ('v8_ts_yok', sil(temel(8), 'ts')),
    ('v9_type_req', {**temel(9), 'type': 'req'}),
    ('v10_ekstra', {**temel(10), 'yetki': 'admin', 'seq': 1}),
]

for ad, z in varyantlar:
    c.publish(f'zbx4/{S}/pc_cmd', sifrele(z), qos=1)
    print(f'[gonderildi] {ad} id={z.get("id")}', flush=True)
    time.sleep(6)

print('60 sn dinleme...', flush=True)
time.sleep(60)
c.loop_stop(); c.disconnect()

yanitlar = [k for k in kayitlar if k['tur'] == 'YANIT']
dis = [k for k in kayitlar if k['tur'] == 'baska_session']
ozet = {'yanit_sayisi': len(yanitlar), 'dis_session_mesaj': len(dis),
        'sonuc': 'PROTOKOL COZULDU — varyant bulundu' if yanitlar else 'yine yanit yok',
        'yanitlar': [k['obj'] for k in yanitlar][:6]}
print('\n==== MATRIS SONUC ====')
print(json.dumps(ozet, ensure_ascii=False, indent=1, default=str)[:2500])
json.dump({'ozet': ozet, 'kayitlar': kayitlar},
          open('/home/z/my-project/scripts/v482_2_matris.json', 'w'),
          indent=1, default=str)
