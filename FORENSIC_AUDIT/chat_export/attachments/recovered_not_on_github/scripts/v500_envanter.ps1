# V500 envanter: mobware_mt2 icerigi + SHA + MobWareHost + oyun arama
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
Write-Output '=== mobware_mt2 icerigi ==='
Get-ChildItem -LiteralPath $PCD | ForEach-Object {
  if ($_.PSIsContainer) { Write-Output ("[DIR ] {0}" -f $_.Name) }
  else { Write-Output ("{0,12} {1}" -f $_.Length, $_.Name) }
}
Write-Output '=== parts sayisi ==='
$p = Join-Path $PCD 'parts'
if (Test-Path $p) { Write-Output ("parts dosya sayisi: {0}" -f (Get-ChildItem $p -File).Count) }
Write-Output '=== SHA256 (kritik dosyalar) ==='
foreach ($f in @('metin2-mobware-v3.dll', 'metin2-mobware-v3.dll.ORIGINAL.dll',
                 'metin2-mobware-v3-loader.exe', 'metin2-mobware-v3-loader.VM499.exe',
                 'v499_kosu.ps1', 'v499_kosu.log')) {
  $y = Join-Path $PCD $f
  if (Test-Path $y) {
    $h = (Get-FileHash -LiteralPath $y -Algorithm SHA256).Hash.ToLower()
    Write-Output ("{0} = {1}" -f $f, $h)
  } else { Write-Output ("{0} = YOK" -f $f) }
}
Write-Output '=== MobWareHost_v1.0.0 ==='
$mwh = 'C:\Users\Admib\Desktop\MobWareHost_v1.0.0'
if (Test-Path $mwh) {
  Get-ChildItem -LiteralPath $mwh | ForEach-Object {
    if ($_.PSIsContainer) { Write-Output ("[DIR ] {0}" -f $_.Name) }
    else { Write-Output ("{0,12} {1}" -f $_.Length, $_.Name) }
  }
} else { Write-Output 'MobWareHost_v1.0.0 yok' }
Write-Output '=== oyun arama (metin2client.exe) ==='
$koklar = @('C:\Users\Admib\Desktop', 'C:\mobware_mt2', 'C:\Program Files (x86)', 'C:\Program Files')
foreach ($k in $koklar) {
  if (Test-Path $k) {
    Get-ChildItem -Path $k -Filter 'metin2client.exe' -Recurse -ErrorAction SilentlyContinue |
      ForEach-Object { Write-Output ("BULUNDU: {0} ({1} B)" -f $_.FullName, $_.Length) }
  }
}
Write-Output '=== ENVANTER SONU ==='
