# V500 diag2 - 'test 1' diyalogunu bul ve WM_CLOSE ile kapat
Add-Type -Namespace W2 -Name U -MemberDefinition @'
[DllImport("user32.dll")] public static extern IntPtr FindWindow(string c, string t);
[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
[DllImport("user32.dll")] public static extern int GetClassName(IntPtr h, System.Text.StringBuilder s, int n);
'@
$h = [W2.U]::FindWindow('#32770','test 1')
if ($h -eq [IntPtr]::Zero) {
  $h = [W2.U]::FindWindow($null,'test 1')
}
if ($h -eq [IntPtr]::Zero) {
  Write-Output 'DIALOG_YOK'
} else {
  $hex = $h.ToString('X')
  Write-Output ("HWND=0x" + $hex)
  [W2.U]::PostMessage($h, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null
  Write-Output 'WM_CLOSE_YOLLANDI'
}
Start-Sleep 2
$mt = Get-Process metin2client -ErrorAction SilentlyContinue | ForEach-Object { ("pid={0} baslik=[{1}] canli={2}" -f $_.Id, $_.MainWindowTitle, $_.Responding) }
Write-Output $mt
Write-Output '=== TANI2 TAMAM ==='
