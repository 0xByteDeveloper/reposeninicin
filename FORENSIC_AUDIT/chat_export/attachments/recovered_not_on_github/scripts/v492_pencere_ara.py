#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1) F2 postla → host log tepki veriyor mu (mesaj alınıyor mu)?
2) PID 2524'ün TÜM pencereleri (overlay var mı?)
3) WndProc 32-bit okuma (subclass?)"""
import sys, os, base64, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps, MWH

PS1 = r'''param([int]$hedefPid)
Add-Type -TypeDefinition @"
using System;
using System.Text;
using System.Runtime.InteropServices;
using System.Collections.Generic;
public class WE {
  public delegate bool CB(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(CB cb, IntPtr l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassNameW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowLongW(IntPtr h, int i);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr FindWindow(string c, string t);
}
"@
$r = New-Object System.Collections.ArrayList
$cb = {
  param($h, $l)
  $p = 0
  [WE]::GetWindowThreadProcessId($h, [ref]$p) | Out-Null
  if ($p -eq $hedefPid) {
    $t = New-Object System.Text.StringBuilder 256
    $c = New-Object System.Text.StringBuilder 256
    [WE]::GetWindowTextW($h, $t, 256) | Out-Null
    [WE]::GetClassNameW($h, $c, 256) | Out-Null
    $vis = [WE]::IsWindowVisible($h)
    $wp = [WE]::GetWindowLongW($h, -4)
    $r.Add(("hwnd=0x" + $h.ToString("X") + " sinif=" + $c.ToString() + " baslik=" + $t.ToString() + " gorunur=" + $vis + " wndproc=0x" + $wp.ToString("X"))) | Out-Null
  }
  return $true
}
[WE]::EnumWindows($cb, [IntPtr]::Zero) | Out-Null
$r | ForEach-Object { Write-Output $_ }
'''
def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        # 0) host pid bul
        pid = sh(k, 'powershell -NoProfile -Command "(Get-Process metin2client -ErrorAction SilentlyContinue).Id"').strip()
        print('host pid:', pid)
        # 1) F2 postla
        sh(k, f'powershell -NoProfile -ExecutionPolicy Bypass -File "{MWH}\\key_sender.ps1" 0x71')
        time.sleep(2)
        log = ps(k, f"if (Test-Path '{MWH}\\run_log.txt') {{ Get-Content '{MWH}\\run_log.txt' | Select-Object -Last 4 }}")
        print('--- F2 sonrasi host log ---')
        print(log)
        # 2) pencere sayisi once
        b64 = base64.b64encode(PS1.replace('\r\n','\n').replace('\n','\r\n').encode()).decode()
        ps(k, f"[IO.File]::WriteAllBytes('{MWH}\\pencere_ara.ps1',[Convert]::FromBase64String('{b64}'))")
        out = sh(k, f'powershell -NoProfile -ExecutionPolicy Bypass -File "{MWH}\\pencere_ara.ps1" {pid}', bekle=60)
        print('--- PID pencereleri ---')
        print(out)
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
