#!/usr/bin/env python3
"""koz_v523_tur — KozVM-32 PC koşusunun orkestrasyonu (nazik disiplin).

Adımlar:
  0. Ön kontrol: ajan + loader SHA + eski süreç temizliği
  1. v523_kosu.ps1'i PC'ye yükle (fs.write — tek parça, ~17KB)
  2. Detached başlat (start powershell) — hemen dön
  3. +30/+60/+95s'de logu çek (site isabetleri görülür mü)
  4. win.list → loader penceresi + INSERT (input.keys)
  5. shot → ekran kanıtı (download/v523_kanit/)
"""
import sys, os, json, time, base64, hashlib, importlib.util

KOK = '/home/z/my-project'
spec = importlib.util.spec_from_file_location('zbx', f'{KOK}/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'
KANIT = f'{KOK}/download/v523_kanit'
os.makedirs(KANIT, exist_ok=True)

def bekle(sn):
    time.sleep(sn)

def kaydet(r, ad, uz='json'):
    p = f'{KANIT}/{ad}.{uz}'
    with open(p, 'wb') as f:
        f.write(json.dumps(r, ensure_ascii=False, default=str, indent=1).encode()
                if uz == 'json' else r)
    print(f'[kanıt] {p}')
    return p

def tur(k, cmd, sn=30):
    r = k.cagri('sh', {'cmd': cmd}, sn)
    return (r.get('ret') or {}).get('out', ''), r

def ana():
    k = zbx.Kopru(bekle=30); k.ac()
    print('[0] ön kontrol')
    out, _ = tur(k, f'certutil -hashfile {PCD}\\metin2-mobware-v3-loader.exe SHA256', 40)
    print(out[:400])
    out, _ = tur(k, 'tasklist /FI "IMAGENAME eq metin2-mobware-v3-loader.exe"', 25)
    print(out[:300])
    if 'metin2-mobware' in out:
        tur(k, 'taskkill /F /IM metin2-mobware-v3-loader.exe', 25)
        bekle(1)
        print('eski loader öldürüldü')

    print('[1] yükleme (nazik)')
    yerel = f'{KOK}/scripts/v523_kosu.ps1'
    ham = open(yerel, 'rb').read()
    print(f'  {len(ham)} bayt')
    r = k.cagri('fs.write', {'path': f'{PCD}\\v523_kosu.ps1', 'b64': base64.b64encode(ham).decode()}, 60)
    print('  fs.write:', json.dumps(r.get('ret', r))[:200])
    bekle(1)

    print('[2] detached başlat')
    out, r = tur(k, f'cmd /c start "" /min powershell -ExecutionPolicy Bypass -File {PCD}\\v523_kosu.ps1', 25)
    print((out or '')[:200])

    for t in (30, 60, 95):
        print(f'[3] +{t}s log:')
        bekle(30 if t == 30 else 30)
        out, _ = tur(k, f'type {PCD}\\v523_kosu.log', 25)
        print((out or '')[-800:])

    print('[4] pencereler + INSERT')
    r = k.cagri('win.list', {'filter': ''}, 30)
    pencereler = (r.get('ret') or {}).get('windows') or []
    kaydet(r, 'win_list')
    aday = []
    for w in pencereler:
        if not isinstance(w, dict):
            continue
        bas = str(w.get('title', ''))
        if any(s in bas.lower() for s in ('mobware', 'client', 'loader', 'metin2')) or bas.strip() == '':
            aday.append(w)
    print('aday pencereler:', json.dumps(aday, ensure_ascii=False)[:400])
    for w in aday:
        hw = w.get('hwnd')
        if not hw:
            continue
        r2 = k.cagri('input.keys', {'hwnd': str(hw), 'keys': '{INSERT}'}, 20)
        print(f"INSERT → hwnd={hw} ({w.get('title')!r}):", json.dumps(r2.get('ret', r2))[:120])
        bekle(3)

    print('[5] ekran görüntüleri')
    bekle(5)
    for ad, bekl in (('v523_t_insert_sonrasi', 8), ('v523_t_insert_15sn', 10)):
        bekle(bekl)
        r = k.cagri('shot', {}, 60)
        ret = r.get('ret') or {}
        b64 = ret.get('png') or ret.get('png_b64') or ret.get('b64') or ret.get('img')
        if b64:
            veri = base64.b64decode(b64)
            p = f'{KANIT}/{ad}.png'
            open(p, 'wb').write(veri)
            print(f'[kanıt] {p} ({len(veri):,} B)')
        else:
            kaydet(r, ad + '_ham')
    print('TAMAM')

if __name__ == '__main__':
    ana()
