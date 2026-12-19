#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Metin2 penceresinin WndProc'unu kim tutuyor? (subclass kontrolü)"""
import sys, os, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps, MWH

PS1 = r'''Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class W2 {
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr FindWindow(string c, string t);
  [DllImport("user32.dll")] public static extern IntPtr GetWindowLongPtrW(IntPtr h, int i);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
}
"@
$h = [W2]::FindWindow('Metin2Window','Metin2')
if ($h -eq [IntPtr]::Zero) { Write-Output 'HWND_YOK' }
else {
  $pid2 = 0
  $t = [W2]::GetWindowThreadProcessId($h, [ref]$pid2)
  $wp = [W2]::GetWindowLongPtrW($h, -4)
  Write-Output ("PID=" + $pid2 + " THREAD=" + $t)
  Write-Output ("WNDPROC=0x" + $wp.ToString('X'))
}
'''
def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        b64 = base64.b64encode(PS1.replace('\r\n','\n').replace('\n','\r\n').encode()).decode()
        ps(k, f"[IO.File]::WriteAllBytes('{MWH}\\wndproc.ps1',[Convert]::FromBase64String('{b64}'))")
        out = sh(k, f'powershell -NoProfile -ExecutionPolicy Bypass -File "{MWH}\\wndproc.ps1"', bekle=45)
        print(out)
        # modul tabanlari: metin2client + mob dll tabani ne?
        out2 = sh(k, 'tasklist /m /fi "IMAGENAME eq metin2client.exe" 2>nul | findstr /i "mobware kalkan dxgi d3d"').strip()
        print(out2 or '(modul listesi kisa)')
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
