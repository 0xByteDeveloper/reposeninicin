#!/usr/bin/env python3
"""V498 — PC sahne kurulumu:
C:\\Users\\Admib\\Desktop\\mobware_mt2\\ oluştur → OEP çiftini parça-parça yükle →
birleştir + SHA256 doğrula → C:\\mobware_mt2 junction'ı kur (loader'ın sabit kodlu yol).
"""
import base64, importlib.util, json, time, hashlib

spec = importlib.util.spec_from_file_location('zbx', '/home/z/my-project/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'
PCH = 400 * 1024
DOSYALAR = [
    ('/home/z/my-project/work/unp/loader.OEP.exe', 'metin2-mobware-v3-loader.exe'),
    ('/home/z/my-project/work/unp/dll.OEP.dll',     'metin2-mobware-v3.dll'),
]

def sha(ham):
    return hashlib.sha256(ham).hexdigest()

k = zbx.Kopru(bekle=35); k.ac()
def yaz(path, b64, deneme=4):
    for d in range(deneme):
        r = k.cagri('fs.write', {'path': path, 'b64': b64}, 30+15*d)
        if isinstance(r.get('ret'), dict) and r['ret'].get('path'):
            return True
        time.sleep(2)
    return False

try:
    r = k.cagri('fs.mkdir', {'path': PCD}, 20)
    print('mkdir:', str(r.get('ret'))[:80])
    r = k.cagri('fs.mkdir', {'path': PCD + r'\parts'}, 20)

    for yerel, hedef in DOSYALAR:
        ham = open(yerel, 'rb').read()
        b64 = base64.b64encode(ham).decode()
        n = (len(b64) + PCH - 1) // PCH
        print(f'{hedef}: {len(ham)} B → {n} parça (SHA256 {sha(ham)[:16]}…)')
        hata = 0
        for i in range(n):
            if not yaz(f'{PCD}\\parts\\{hedef}.{i:03d}.b64', b64[i*PCH:(i+1)*PCH]):
                hata += 1
        print(f'  yazım bitti, hatalı parça: {hata}')
    # birleştir (ikili — ajan fs.write b64'ü çözer!) + doğrula
    ps = r'''
$ErrorActionPreference = 'Stop'
foreach ($ad in @('metin2-mobware-v3-loader.exe','metin2-mobware-v3.dll')) {
  $ps = Get-ChildItem 'C:\Users\Admib\Desktop\mobware_mt2\parts' -Filter ($ad + '.*.b64') | Sort-Object Name
  $cik = "C:\Users\Admib\Desktop\mobware_mt2\" + $ad
  $fs = [System.IO.File]::Create($cik)
  foreach ($p in $ps) {
    $b = [System.IO.File]::ReadAllBytes($p.FullName)
    $fs.Write($b, 0, $b.Length)
  }
  $fs.Close()
  $h = (Get-FileHash $cik -Algorithm SHA256).Hash
  Write-Output ($ad + " " + (Get-Item $cik).Length + "B SHA256=" + $h)
}
if (-not (Test-Path 'C:\mobware_mt2')) {
  $j = New-Item -ItemType Junction -Path 'C:\mobware_mt2' -Target 'C:\Users\Admib\Desktop\mobware_mt2'
  Write-Output ("JUNCTION kuruldu: " + $j.FullName + " → " + $j.Target)
} else { Write-Output "C:\mobware_mt2 zaten var (atlandi)" }
Get-ChildItem 'C:\Users\Admib\Desktop\mobware_mt2' | Select-Object -ExpandProperty Name | ForEach-Object { Write-Output ("SAHNE: " + $_) }
'''.replace('\n', '\r\n')
    yaz(r'C:\Users\Admib\Desktop\mobware_mt2\kur.ps1', base64.b64encode(ps.encode()).decode())
    r = k.cagri('sh', {'cmd': 'powershell -NoProfile -ExecutionPolicy Bypass -File "C:\\Users\\Admib\\Desktop\\mobware_mt2\\kur.ps1"'}, 100)
    print((r.get('ret') or {}).get('out', ''))
finally:
    k.kapat()

for yerel, hedef in DOSYALAR:
    print(f'YEREL {hedef}: {sha(open(yerel,"rb").read())}')
