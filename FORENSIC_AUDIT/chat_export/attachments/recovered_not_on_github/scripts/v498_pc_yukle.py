#!/usr/bin/env python3
"""V498 — PC'ye büyük ikilileri parça-parça yükle (fs.write 512KB parçalar + certutil)."""
import base64, importlib.util, json, sys, time, os

spec = importlib.util.spec_from_file_location('zbx', '/home/z/my-project/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\v498'          # hedef dizin
PARCA_HAM = 400 * 1024    # 400KB ham → ~533KB b64

def yukle(k, yerel, hedef):
    ham = open(yerel, 'rb').read()
    b64 = base64.b64encode(ham).decode()
    n = (len(b64) + PARCA_HAM - 1) // PARCA_HAM
    ad = os.path.basename(hedef)
    print(f'{ad}: {len(ham)} B → {n} parça')
    for i in range(n):
        alt = b64[i*PARCA_HAM:(i+1)*PARCA_HAM]
        ok = False
        for deneme in range(3):
            r = k.cagri('fs.write', {'path': f'{PCD}\\parts\\{ad}.{i:03d}.b64', 'b64': alt}, 40+20*deneme)
            if 'err' not in r and r.get('ret') is not None:
                ok = True; break
            print(f'  parça {i} deneme {deneme+1} hata, tekrar...')
        if not ok:
            print(f'  parça {i} KALICI HATA: {json.dumps(r)[:120]}')
            return False
    # birleştir + çöz (PowerShell — uzun tek satır base64'ü certutil sevmiyor)
    birlestir = (
        f'cmd /c "copy /b {PCD}\\parts\\{ad}.*.b64 {PCD}\\parts__join.txt" >nul & '
        f'powershell -NoProfile -c "$s=[IO.File]::ReadAllText(\'{PCD}\\parts__join.txt\');'
        f"[IO.File]::WriteAllBytes('{PCD}\\{ad}',[Convert]::FromBase64String($s))\" & "
        f'del {PCD}\\parts__join.txt')
    r = k.cagri('sh', {'cmd': birlestir}, 60)
    out = (r.get('ret') or {}).get('out', '')
    print('  birlestirme:', out.strip()[:100])
    r2 = k.cagri('sh', {'cmd': f'dir {PCD}\\{ad}'}, 30)
    print('  hedef:', (r2.get('ret') or {}).get('out', '').strip()[-160:])
    return True

if __name__ == '__main__':
    k = zbx.Kopru(bekle=40)
    k.ac()
    try:
        k.cagri('fs.mkdir', {'path': f'{PCD}\\parts'})
        for yerel, hedef in [
            ('/tmp/pcstage/metin2-mobware-v3-loader.exe', 'metin2-mobware-v3-loader.exe'),
            ('/tmp/pcstage/metin2-mobware-v3.dll', 'metin2-mobware-v3.dll'),
        ]:
            ok = yukle(k, yerel, hedef)
            print(('OK ' if ok else 'HATA ') + hedef)
    finally:
        k.kapat()
