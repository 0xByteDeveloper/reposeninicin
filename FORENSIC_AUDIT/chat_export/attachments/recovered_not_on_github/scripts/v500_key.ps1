param([string]$vk = '0x2D', [int]$tekrar = 1)
# V500 key - Metin2 penceresine VK postla (0x2D=INSERT, 0x7B=F12, 0x0D=ENTER)
Add-Type -Namespace W3 -Name U -MemberDefinition @'
[DllImport("user32.dll")] public static extern IntPtr FindWindow(string c, string t);
[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
'@
$h = [W3.U]::FindWindow('Metin2Window','Metin2')
if ($h -eq [IntPtr]::Zero) { Write-Output 'HWND_YOK'; exit 1 }
Write-Output ("HWND=0x" + $h.ToString('X'))
$vkI = [int]$vk
for ($i=0; $i -lt $tekrar; $i++) {
  [W3.U]::PostMessage($h, 0x0100, [IntPtr]$vkI, [IntPtr]::Zero) | Out-Null
  Start-Sleep -Milliseconds 60
  [W3.U]::PostMessage($h, 0x0101, [IntPtr]$vkI, [IntPtr]::Zero) | Out-Null
  Start-Sleep -Milliseconds 400
}
Write-Output 'POST_OK'
