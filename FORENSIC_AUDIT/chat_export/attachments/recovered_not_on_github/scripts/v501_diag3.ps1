param([string]$baslik = 'metin2-mobware-v3-loader.exe')
# V501 diag3 - basligi verilen diyalogu WM_CLOSE ile kapat
Add-Type -Namespace W4 -Name U -MemberDefinition @'
[DllImport("user32.dll")] public static extern IntPtr FindWindow(string c, string t);
[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
'@
$h = [W4.U]::FindWindow('#32770', $baslik)
if ($h -eq [IntPtr]::Zero) { $h = [W4.U]::FindWindow($null, $baslik) }
if ($h -eq [IntPtr]::Zero) {
  Write-Output 'DIALOG_YOK'
} else {
  Write-Output ("HWND=0x" + $h.ToString('X'))
  [W4.U]::PostMessage($h, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null
  Write-Output 'WM_CLOSE_YOLLANDI'
}
Start-Sleep 3
Write-Output '=== loader durumu ==='
Get-Process metin2-mobware-v3-loader -ErrorAction SilentlyContinue |
  ForEach-Object { Write-Output ("pid={0} baslik=[{1}] canli={2}" -f $_.Id, $_.MainWindowTitle, $_.Responding) }
Write-Output '=== TANI3 TAMAM ==='
