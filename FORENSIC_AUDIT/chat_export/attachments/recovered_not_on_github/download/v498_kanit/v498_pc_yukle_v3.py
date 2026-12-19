#!/usr/bin/env python3
"""V498 — PC yükleyici v3: qos=1 yayı + dir-ile-doğrulama.
fs.write'i yanıt beklemeden arka arkaya yayar (paho qos=1 teslim garantisi),
parçaların PC'de varlığını/dir boyutunu sh ile yoklar, eksikleri yeniden yollar.
"""
import base64, importlib.util, time, hashlib, secrets

spec = importlib.util.spec_from_file_location('zbx', '/home/z/my-project/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'
PCH = 400 * 1024
DOSYALAR = [
    ('/home/z/my-project/work/unp/loader.OEP.exe', 'metin2-mobware-v3-loader.exe'),
    ('/home/z/my-project/work/unp/dll.OEP.dll',     'metin2-mobware-v3.dll'),
]

k = zbx.Kopru(bekle=10); k.ac()

def sha(ham): return hashlib.sha256(ham).hexdigest()

def parca_yay(hedef, i, alt):
    zarf = {'v': 4, 'type': 'cmd', 'id': secrets.token_hex(8), 'ts': time.time(),
            'from': 'ai', 'token': zbx.TOKEN, 'cmd': 'fs.write',
            'args': {'path': rf'{PCD}\parts\{hedef}.{i:03d}.b64',
                     'b64': alt}}
    k.c.publish(zbx.T_CMD, zbx.sifrele(zarf), qos=1)

def dir_parcalar(hedef):
    r = k.cagri('sh', {'cmd': rf'dir {PCD}\parts\{hedef}.*.b64 2>nul'}, 40)
    out = (r.get('ret') or {}).get('out', '')
    bilgi = {}
    for satir in out.replace('\r', '').split('\n'):
        for ad in ('metin2-mobware-v3-loader.exe', 'metin2-mobware-v3.dll'):
            if ad + '.' in satir and satir.strip().endswith('.b64'):
                parca = satir.split()[-1]
                try:
                    boyut = int(satir.split()[-2].replace(',', ''))
                    idx = int(parca.split('.')[-3])
                    bilgi[idx] = boyut
                except Exception:
                    pass
    return bilgi

try:
    k.cagri('sh', {'cmd': rf'del {PCD}\parts\*.b64 /q 2>nul & if not exist {PCD}\parts mkdir {PCD}\parts'}, 30)
    time.sleep(2)
    for yerel, hedef in DOSYALAR:
        ham = open(yerel, 'rb').read()
        b64 = base64.b64encode(ham).decode()
        n = (len(b64) + PCH - 1) // PCH
        beklenen = {}
        for i in range(n):
            alt = b64[i*PCH:(i+1)*PCH]
            beklenen[i] = (len(alt) // 4) * 3
        print(f'{hedef}: {len(ham)} B → {n} parça', flush=True)
        t0 = time.time()
        eksik = set(range(n))
        for tur in range(10):
            for i in sorted(eksik):
                parca_yay(hedef, i, b64[i*PCH:(i+1)*PCH])
            time.sleep(10)
            durum = dir_parcalar(hedef)
            eksik = {i for i in range(n)
                     if durum.get(i) != beklenen[i]}
            print(f'  tur {tur}: {n-len(eksik)}/{n} tamam ({time.time()-t0:.0f}s)', flush=True)
            if not eksik: break
        print(f'  SONUÇ: {n-len(eksik)}/{n}, eksik={sorted(eksik)[:6]}', flush=True)

    ps = r'''
$ErrorActionPreference = 'Stop'
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
foreach ($ad in @('metin2-mobware-v3-loader.exe','metin2-mobware-v3.dll')) {
  $ps = Get-ChildItem ($PCD + '\parts') -Filter ($ad + '.*.b64') | Sort-Object Name
  if ($ps.Count -eq 0) { Write-Output ("HIC_PARCA " + $ad); continue }
  $fs = [System.IO.File]::Create($PCD + '\' + $ad)
  foreach ($p in $ps) { $b = [System.IO.File]::ReadAllBytes($p.FullName); $fs.Write($b, 0, $b.Length) }
  $fs.Close()
  $h = (Get-FileHash ($PCD + '\' + $ad) -Algorithm SHA256).Hash
  Write-Output ($ad + " " + (Get-Item ($PCD + '\' + $ad)).Length + "B SHA256=" + $h)
}
'''.replace('\n', '\r\n')
    for deneme in range(3):
        r = k.cagri('fs.write', {'path': PCD + r'\kur3.ps1', 'b64': base64.b64encode(ps.encode()).decode()}, 50)
        if isinstance(r.get('ret'), dict): break
        time.sleep(2)
    for deneme in range(3):
        r = k.cagri('sh', {'cmd': 'powershell -NoProfile -ExecutionPolicy Bypass -File "C:\\Users\\Admib\\Desktop\\mobware_mt2\\kur3.ps1"'}, 90)
        out = (r.get('ret') or {}).get('out', '')
        if 'SHA256' in out: break
        time.sleep(3)
    print(out, flush=True)
finally:
    k.kapat()

print('\nYEREL SHA256:')
for yerel, hedef in DOSYALAR:
    print(f'  {hedef} {sha(open(yerel,"rb").read())}')
