#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ölüm otopsisi: mwh_err.txt + WER olay kaydı + süreç durumu."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps, kaydet, MWH, LOG, ERR, MOB_DLL

def ana():
    k = Kopru(bekle=30); k.ac()
    try:
        print('== süreç durumu ==')
        t = sh(k, 'tasklist /fi "IMAGENAME eq MobWareHost_console.exe" 2>nul')
        kaydet('olum_tasklist.txt', t)
        print(t)
        print('== mwh_err.txt ==')
        err = ps(k, f"if (Test-Path '{ERR}') {{ Get-Content '{ERR}' }}").strip()
        kaydet('olum_err.txt', err)
        print(err or '(bos)')
        print('== mwh_log.txt SON 12 ==')
        print(log_tail(k, 12))
        print('== WER Application Error kayitlari (son 3 gun, MobWareHost) ==')
        wer = ps(k, "Get-WinEvent -FilterHashtable @{LogName='Application'; Id=1000; StartTime=(Get-Date).AddDays(-3)} -MaxEvents 30 -ErrorAction SilentlyContinue | Where-Object {$_.Message -match 'MobWareHost'} | Select-Object -First 3 -ExpandProperty Message")
        kaydet('olum_wer.txt', wer)
        print((wer or '(WER kaydi yok)')[:1500])
        print('== mwh492 klasör ==')
        print(sh(k, f'dir /b "{MWH}"'))
    finally:
        k.kapat()

def log_tail(k, n=12):
    return ps(k, f"if (Test-Path '{LOG}') {{ Get-Content '{LOG}' | Select-Object -Last {n} }}")

if __name__ == '__main__':
    ana()
