#!/usr/bin/env python3
"""V499 PC TUR — mini zincir (ajan dirildiğinde koş):
  1) v499_pc_yama.ps1 + v499_kosu.ps1 yükle (2 küçük fs.write — kilitleme riski yok)
  2) yerinde yamayı koştur → SHA doğrulama çıktısını oku
  3) koşu motorunu ayrık başlat
  4) 6 dk izle: log + t+30/90/180/300 ekran görüntüleri
Kullanım: python3 scripts/v499_pc_tur.py"""
import base64, importlib.util, json, time, sys

KOK = '/home/z/my-project'
spec = importlib.util.spec_from_file_location('zbx', f'{KOK}/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'

def P(m):
    print(time.strftime('%H:%M:%S'), m, flush=True)

k = zbx.Kopru(bekle=35); k.ac()
try:
    # ---- 1) küçük yükleme ----
    for yerel, uzak in [(f'{KOK}/download/v499_pc_yama.ps1', 'v499_pc_yama.ps1'),
                        (f'{KOK}/download/v499_kosu.ps1',   'v499_kosu.ps1')]:
        b64 = base64.b64encode(open(yerel, 'rb').read()).decode()
        r = k.cagri('fs.write', {'path': rf'{PCD}\{uzak}', 'b64': b64}, 30)
        ret = r.get('ret') or {}
        P(f'yükleme {uzak}: {ret.get("path", "HATA " + str(ret)[:60])}')
        time.sleep(2)

    # ---- 2) yerinde yama ----
    P('yerinde yama koşuluyor (v499_pc_yama.ps1)…')
    r = k.cagri('sh', {'cmd': rf'powershell -NoProfile -ExecutionPolicy Bypass -File "{PCD}\v499_pc_yama.ps1"'}, 120)
    out = (r.get('ret') or {}).get('out', '')
    P('yama çıktısı:\n' + out.strip()[:600])
    if 'DOGRULANDI' not in out:
        P('!! SHA doğrulaması başarısız — durduruldu'); sys.exit(1)

    # ---- 3) koşu motoru ----
    P('koşu motoru ayrık başlatılıyor…')
    r = k.cagri('sh', {'cmd': rf'start /D {PCD} powershell -NoProfile -ExecutionPolicy Bypass -File {PCD}\v499_kosu.ps1'}, 25)
    P('start: ' + json.dumps(r.get('ret'))[:120])

    # ---- 4) izleme + SS ----
    import os
    os.makedirs(f'{KOK}/download/v499_kanit', exist_ok=True)
    SS = {30: 'pc_t30', 90: 'pc_t90', 180: 'pc_t180', 300: 'pc_t300', 420: 'pc_t420'}
    bas = time.time(); son = ''
    while time.time() - bas < 480:
        sn = int(time.time() - bas)
        rr = k.cagri('sh', {'cmd': rf'type {PCD}\v499_kosu.log'}, 20)
        out = (rr.get('ret') or {}).get('out', '')
        if out and out != son:
            son = out
            P(f'[t+{sn}] ' + out.strip().split('\n')[-1][:150])
        if sn in SS:
            P(f'[t+{sn}] ekran görüntüsü: {SS[sn]}')
            yan = k.cagri('shot', {'name': SS[sn]}, 50)
            ret = yan.get('ret') or {}
            b64 = ret.get('png_b64') or ret.get('b64') or (yan.get('png_b64') if isinstance(yan, dict) else None)
            if b64:
                yol = f'{KOK}/download/v499_kanit/{SS[sn]}.png'
                open(yol, 'wb').write(base64.b64decode(b64))
                P(f'  kayıt: {yol}')
            else:
                P('  shot alınamadı: ' + json.dumps(yan)[:150])
        time.sleep(15)
    P('TUR BİTTİ')
finally:
    k.kapat()
