#!/usr/bin/env python3
"""V498 — PC'de: parçaları birleştir + SHA256 doğrula + junction kur +
eski çöpü temizle + OEP loader'ı başlat."""
import base64, importlib.util, time

spec = importlib.util.spec_from_file_location('zbx', '/home/z/my-project/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'

ps = r'''
$ErrorActionPreference = 'Stop'
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
# eski çöp + birleşme öncesi temizlik
Remove-Item ($PCD + '\kur*.ps1'), ($PCD + '\*.bin') -ErrorAction SilentlyContinue
Remove-Item ($PCD + '\metin2-mobware-v3-loader.exe'), ($PCD + '\metin2-mobware-v3.dll') -ErrorAction SilentlyContinue
foreach ($ad in @('metin2-mobware-v3-loader.exe','metin2-mobware-v3.dll')) {
  $ps = Get-ChildItem ($PCD + '\parts') -Filter ($ad + '.*.b64') | Sort-Object Name
  if ($ps.Count -eq 0) { Write-Output ("HIC_PARCA " + $ad); continue }
  $fs = [System.IO.File]::Create($PCD + '\' + $ad)
  foreach ($p in $ps) { $b = [System.IO.File]::ReadAllBytes($p.FullName); $fs.Write($b, 0, $b.Length) }
  $fs.Close()
  $h = (Get-FileHash ($PCD + '\' + $ad) -Algorithm SHA256).Hash
  Write-Output ("BIRLESTI " + $ad + " " + (Get-Item ($PCD + '\' + $ad)).Length + "B SHA256=" + $h)
}
# junction: C:\mobware_mt2 — mevcut içeriğine bak
$m = 'C:\mobware_mt2'
if (Test-Path $m) {
  $eski = Get-ChildItem $m -ErrorAction SilentlyContinue
  if ($eski) {
    # gerçek dosyalıysa (loader'ın yazdığı config) — Desktop'a taşı, sonra junction
    Move-Item ($m + '\*') $PCD -Force -ErrorAction SilentlyContinue
    Write-Output ("MOBWARE_ESKI_ICERIK tasindi: " + ($eski.Count) + " oge")
  }
  $ti = (Get-Item $m).LinkType
  if (-not $ti) { cmd /c rmdir $m 2>$null; Remove-Item $m -Recurse -Force -ErrorAction SilentlyContinue }
}
if (-not (Test-Path $m)) {
  $j = New-Item -ItemType Junction -Path $m -Target $PCD
  Write-Output ("JUNCTION: " + $j.FullName + " -> " + $j.Target)
} else { Write-Output ("JUNCTION: mevcut (" + ((Get-Item $m).LinkType) + ")") }
Get-ChildItem $PCD | ForEach-Object { Write-Output ("SAHNE: " + $_.Name + " " + $_.Length) }
'''.replace('\n', '\r\n')

k = zbx.Kopru(bekle=30); k.ac()
try:
    r = k.cagri('fs.write', {'path': PCD + r'\final.ps1', 'b64': base64.b64encode(ps.encode()).decode()}, 40)
    print('final.ps1:', str(r.get('ret'))[:60])
    for deneme in range(3):
        r = k.cagri('sh', {'cmd': 'powershell -NoProfile -ExecutionPolicy Bypass -File "C:\\Users\\Admib\\Desktop\\mobware_mt2\\final.ps1"'}, 90)
        out = (r.get('ret') or {}).get('out', '')
        if 'BIRLESTI' in out: break
        time.sleep(3)
    print(out)
    # koş!
    r = k.cagri('ps.start', {'exe': PCD + r'\metin2-mobware-v3-loader.exe', 'cwd': PCD}, 30)
    print('ps.start:', str(r.get('ret'))[:100])
finally:
    k.kapat()
