#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PostMessage ile Metin2 penceresine tuş gönder + F12 screenshot al.
VK: INSERT=0x2D HOME=0x24 DELETE=0x2E F1-F12=0x70-0x7B END=0x23"""
import sys, os, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps, kaydet, dosya_cek, bmp_jpeg, surec_yasiyor, MWH, KANIT

PS_TIP = r"""
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class W {
  [DllImport(\"user32.dll\")] public static extern IntPtr FindWindow(string c, string t);
  [DllImport(\"user32.dll\")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport(\"user32.dll\")] public static extern bool SetForegroundWindow(IntPtr h);
}
"@
$h=[W]::FindWindow('Metin2Window','Metin2')
if ($h -eq [IntPtr]::Zero) { 'HWND_YOK' } else {
  $hex=$h.ToString('X')
  "HWND=$hex"
  [W]::PostMessage($h, 0x0100, [IntPtr]::VK, [IntPtr]::0) | Out-Null
  Start-Sleep -Milliseconds 80
  [W]::PostMessage($h, 0x0101, [IntPtr]::VK, [IntPtr]::0) | Out-Null
  'POST_OK'
}
"""

def tus_yolla(k, vk_hex):
    ifade = PS_TIP.replace('VK', vk_hex).replace('\n', ' ').replace('"', '`"')
    out = ps(k, f'powershell -NoProfile -Command "{ifade}"', bekle=45)
    return out.strip()

def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        print('host yasiyor:', surec_yasiyor(k, 'metin2client.exe'), '| MobWareHost:', surec_yasiyor(k, 'MobWareHost_console.exe'))
        ss0 = sh(k, f'dir /b "{MWH}\\screenshot_*.bmp" 2>nul').strip()
        print('mevcut SS:', ss0 or '(yok)')
        # 1) hwnd bul
        out = tus_yolla(k, '0x2D')   # INSERT
        print('INSERT yollandi:', out)
        time.sleep(3)
        # 2) F12 → host screenshot
        out = tus_yolla(k, '0x7B')   # F12
        print('F12 yollandi:', out)
        time.sleep(3)
        ss1 = sh(k, f'dir /b "{MWH}\\screenshot_*.bmp" 2>nul').strip()
        print('SS listesi:', ss1 or '(yok)')
        if ss1 != ss0 and ss1:
            f = ss1.split('\r\n')[-1].strip()
            jb = bmp_jpeg(k, MWH + '\\' + f, MWH + '\\post1.jpg', 900, 65)
            if jb > 0:
                dosya_cek(k, MWH + '\\post1.jpg', KANIT + '/post1_insert.jpg')
        # 3) host log son 6
        r = ps(k, f"if (Test-Path '{MWH}\\run_log.txt') {{ Get-Content '{MWH}\\run_log.txt' | Select-Object -Last 6 }}")
        print(r)
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
