# V501 host temiz restart - DLL YOK, sadece pencere (loader inject icin hedef)
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
Get-Process metin2client -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep 2
# config.ini: DLLPath YOK (loader inject edecek)
$ini = "WindowTitle=Metin2`r`nWindowClass=Metin2Window`r`nWidth=1280`r`nHeight=720`r`nWindowed=1`r`nFPSCap=60"
[IO.File]::WriteAllText("$PCD\config.ini", $ini)
# temiz log
Remove-Item "$PCD\v500_host.log" -ErrorAction SilentlyContinue
Remove-Item "$PCD\v500_host_err.log" -ErrorAction SilentlyContinue
Start-Process -FilePath "$PCD\metin2client.exe" -WorkingDirectory $PCD `
  -RedirectStandardOutput "$PCD\v501_host.log" -RedirectStandardError "$PCD\v501_host_err.log"
Start-Sleep 4
Write-Output '=== temiz host ==='
Get-Process metin2client -ErrorAction SilentlyContinue |
  ForEach-Object { Write-Output ("pid={0} baslik={1}" -f $_.Id, $_.MainWindowTitle) }
Write-Output '=== HOST_TEMIZ ==='
