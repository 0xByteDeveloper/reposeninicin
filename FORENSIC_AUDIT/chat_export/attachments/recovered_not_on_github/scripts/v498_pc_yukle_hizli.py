#!/usr/bin/env python3
"""V498 — HIZLI PC yükleyici: qos=0 boru hattı + kayıp parça yeniden yayını.
fs.write mesajlarını sıraya dizer (beklemesiz), pc_evt yanıtlarından id bazlı
doğrular, kaybolanları yeniden yollar. Sonra PC'de birleştir + SHA256 + junction.
"""
import base64, importlib.util, json, time, hashlib, secrets, os

spec = importlib.util.spec_from_file_location('zbx', '/home/z/my-project/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'
PCH = 400 * 1024   # b64 karakter sayısı
DOSYALAR = [
    ('/home/z/my-project/work/unp/loader.OEP.exe', 'metin2-mobware-v3-loader.exe'),
    ('/home/z/my-project/work/unp/dll.OEP.dll',     'metin2-mobware-v3.dll'),
]

k = zbx.Kopru(bekle=10); k.ac()

def sha(ham): return hashlib.sha256(ham).hexdigest()

def parca_yay(hedef, i, b64_altparcasi):
    cid = secrets.token_hex(8)
    zarf = {'v': 4, 'type': 'cmd', 'id': cid, 'ts': time.time(),
            'from': 'ai', 'token': zbx.TOKEN,
            'cmd': 'fs.write',
            'args': {'path': rf'{PCD}\parts\{hedef}.{i:03d}.b64', 'b64': b64_altparcasi}}
    k.c.publish(zbx.T_CMD, zbx.sifrele(zarf), qos=0)
    return cid

try:
    # temizlik + parts dizini
    k.cagri('sh', {'cmd': rf'del {PCD}\parts\*.b64 /q 2>nul & if not exist {PCD}\parts mkdir {PCD}\parts'}, 30)
    time.sleep(1)

    for yerel, hedef in DOSYALAR:
        ham = open(yerel, 'rb').read()
        b64 = base64.b64encode(ham).decode()
        n = (len(b64) + PCH - 1) // PCH
        print(f'{hedef}: {len(ham)} B → {n} parça — boru hattı...', flush=True)
        istenen = {parca_yay(hedef, i, b64[i*PCH:(i+1)*PCH]): i for i in range(n)}
        t0 = time.time()
        for tur in range(8):
            bekle = set(istenen) - set(k.sonuclar)
            if not bekle: break
            time.sleep(12)
            # kayıpları yeniden yolla
            for cid in list(bekle)[:40]:
                i = istenen[cid]
                yeni = parca_yay(hedef, i, b64[i*PCH:(i+1)*PCH])
                istenen[yeni] = i
        tamam = sum(1 for cid in istenen if cid in k.sonuclar)
        print(f'  yanıt: {tamam}/{n} parça ({time.time()-t0:.0f}s)', flush=True)

    # PC tarafı: doğrulama + birleştirme + junction
    ps = r'''
$ErrorActionPreference = 'Stop'
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
foreach ($ad in @('metin2-mobware-v3-loader.exe','metin2-mobware-v3.dll')) {
  $ps = Get-ChildItem ($PCD + '\parts') -Filter ($ad + '.*.b64') | Sort-Object Name
  if ($ps.Count -eq 0) { Write-Output ("HIC_PARCA " + $ad); continue }
  $cik = $PCD + '\' + $ad
  $fs = [System.IO.File]::Create($cik)
  foreach ($p in $ps) { $b = [System.IO.File]::ReadAllBytes($p.FullName); $fs.Write($b, 0, $b.Length) }
  $fs.Close()
  $h = (Get-FileHash $cik -Algorithm SHA256).Hash
  Write-Output ($ad + " " + (Get-Item $cik).Length + "B SHA256=" + $h)
}
if (-not (Test-Path 'C:\mobware_mt2')) {
  $j = New-Item -ItemType Junction -Path 'C:\mobware_mt2' -Target $PCD
  Write-Output ("JUNCTION: " + $j.FullName + " -> " + $j.Target)
} else { Write-Output "JUNCTION: zaten var" }
'''.replace('\n', '\r\n')
    import secrets as s2
    r = k.cagri('fs.write', {'path': PCD + r'\kur2.ps1', 'b64': base64.b64encode(ps.encode()).decode()}, 60)
    print('kur2.ps1:', str(r.get('ret'))[:60], flush=True)
    for deneme in range(3):
        r = k.cagri('sh', {'cmd': 'powershell -NoProfile -ExecutionPolicy Bypass -File "C:\\Users\\Admib\\Desktop\\mobware_mt2\\kur2.ps1"'}, 100)
        out = (r.get('ret') or {}).get('out', '')
        if 'SHA256' in out: break
        time.sleep(3)
    print(out, flush=True)
finally:
    k.kapat()

print('\nYEREL SHA256 (karşılaştırma):')
for yerel, hedef in DOSYALAR:
    print(f'  {hedef} {sha(open(yerel,"rb").read())}')
