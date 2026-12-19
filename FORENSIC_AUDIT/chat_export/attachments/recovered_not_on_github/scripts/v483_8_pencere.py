#!/usr/bin/env python3
"""V483-8: VM pencere envanteri (ps1 uzerinden) + Mobware'in 0x001703D2 penceresinin kimligi."""
import sys, os, base64, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
TOOLS = f'{KOK}\\tools'
LOGS = f'{TOOLS}\\logs'

PS1 = r'''
Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class W {
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
  public delegate bool EnumWindowsProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetParent(IntPtr h);
}
"@
$rows = New-Object System.Collections.Generic.List[string]
$cb = {
  param($h, $l)
  $sb = New-Object System.Text.StringBuilder 256
  [void][W]::GetClassName($h, $sb, 256); $cls = $sb.ToString()
  $sb.Clear() | Out-Null
  [void][W]::GetWindowText($h, $sb, 256); $ttl = $sb.ToString()
  $pid2 = 0; [void][W]::GetWindowThreadProcessId($h, [ref]$pid2)
  $vis = [W]::IsWindowVisible($h)
  $par = [W]::GetParent($h)
  if ($pid2 -eq 2604 -or $ttl -ne "" -or $vis) {
    $rows.Add(("hwnd=0x{0:X} pid={1} vis={2} parent=0x{3:X} class={4} title={5}" -f $h, $pid2, $vis, $par, $cls, $ttl))
  }
  return $true
}
[W]::EnumWindows($cb, [IntPtr]::Zero) | Out-Null
$rows | ForEach-Object { Write-Output $_ }
Write-Output ("TOPLAM " + $rows.Count)
'''

k = Kopru(bekle=45)
k.ac()

def sh(cmd, bekle=35):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

r = k.cagri('fs.write', {'path': f'{TOOLS}\\pencere.ps1',
                         'b64': base64.b64encode(PS1.encode('utf-8-sig')).decode()}, 30)
print('[ps1 yazildi]', r.get('ret', {}).get('bytes'))
cik, kod = sh(f'powershell -NoProfile -ExecutionPolicy Bypass -File "{TOOLS}\\pencere.ps1"', 45)
print(cik[:4000])
k.kapat()
