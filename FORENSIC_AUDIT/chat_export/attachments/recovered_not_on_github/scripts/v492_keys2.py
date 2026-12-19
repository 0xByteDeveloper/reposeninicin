#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""key_sender.ps1'i PC'ye yaz + INSERT/F12 gönder + SS çek."""
import sys, os, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps, kaydet, dosya_cek, bmp_jpeg, surec_yasiyor, MWH, KANIT

PS1 = r'''param([string]$vk = "0x2D")
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class WK {
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr FindWindow(string c, string t);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
}
"@
$h = [WK]::FindWindow('Metin2Window','Metin2')
if ($h -eq [IntPtr]::Zero) { Write-Output 'HWND_YOK' }
else {
  Write-Output ("HWND=" + $h.ToString('X'))
  $vkp = [IntPtr][int]$vk
  $null = [WK]::PostMessage($h, 0x0100, $vkp, [IntPtr]::zero)
  Start-Sleep -Milliseconds 100
  $null = [WK]::PostMessage($h, 0x0101, $vkp, [IntPtr]::zero)
  Write-Output 'POST_OK'
}
'''

def ps1_kur(k):
    b64 = base64.b64encode(PS1.replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8')).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{MWH}\\key_sender.ps1',[Convert]::FromBase64String('{b64}'))")

def tus_yolla(k, vk):
    return sh(k, f'powershell -NoProfile -ExecutionPolicy Bypass -File "{MWH}\\key_sender.ps1" {vk}', bekle=45).strip()

def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        ps1_kur(k)
        print('ps1 kuruldu')
        print('host yasiyor:', surec_yasiyor(k, 'metin2client.exe'))
        ss0 = sh(k, f'dir /b "{MWH}\\screenshot_*.bmp" 2>nul').strip()
        print('mevcut SS:', ss0 or '(yok)')
        for ad, vk in (('INSERT', '0x2D'), ('F12', '0x7B')):
            out = tus_yolla(k, vk)
            print(f'{ad}:', out)
            time.sleep(3)
        ss1 = sh(k, f'dir /b "{MWH}\\screenshot_*.bmp" 2>nul').strip()
        print('SS listesi:', ss1 or '(yok)')
        if ss1 and ss1 != ss0:
            f = ss1.split('\r\n')[-1].strip()
            jb = bmp_jpeg(k, MWH + '\\' + f, MWH + '\\post1.jpg', 900, 65)
            if jb > 0:
                dosya_cek(k, MWH + '\\post1.jpg', KANIT + '/post1_insert.jpg')
        r = ps(k, f"if (Test-Path '{MWH}\\run_log.txt') {{ Get-Content '{MWH}\\run_log.txt' | Select-Object -Last 5 }}")
        print(r)
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
