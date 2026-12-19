#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tur-B otopsis 2: kalkan logu nerede/aktif mi + yeni WER kaydı."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps, kaydet, MWH, D491

def ana():
    k = Kopru(bekle=30); k.ac()
    try:
        print('== mwh492/logs ==')
        print(sh(k, f'if exist "{MWH}\\logs" dir /b "{MWH}\\logs"'))
        print('== deploy491/logs (yeni kalkan logu?) ==')
        print(sh(k, f'dir /b /o-d "{D491}\\logs" 2>nul'))
        print('== kalkan loglarının içi (son dosya, BANNER + A10 + son 30) ==')
        out = ps(k, f"$f=Get-ChildItem '{D491}\\logs\\kalkan_*.log' | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName; Get-Content $f.FullName | Select-String 'BANNER|PARK|A10|A17|A18|OLUM|CRASH|IPTAL|EIP|koruma' | Select-Object -First 25; '--- SON 25 ---'; Get-Content $f.FullName | Select-Object -Last 25 }}")
        kaydet('b2_kalkan_log.txt', out)
        print(out)
        print('== mwh492\\logs kalkan logu varsa ==')
        out2 = ps(k, f"$f=Get-ChildItem '{MWH}\\logs\\*.log' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName; Get-Content $f.FullName | Select-Object -Last 30 }}")
        kaydet('b2_mwh_kalkan_log.txt', out2)
        print(out2 or '(mwh492 log yok)')
        print('== yeni WER kaydı (MobWareHost_console, bugun) ==')
        wer = ps(k, "Get-WinEvent -FilterHashtable @{LogName='Application'; Id=1000; StartTime=(Get-Date).AddHours(-2)} -MaxEvents 10 -ErrorAction SilentlyContinue | Where-Object {$_.Message -match 'MobWareHost'} | Select-Object -First 2 -ExpandProperty Message")
        kaydet('b2_wer.txt', wer)
        print(wer[:900] if wer else '(kayit yok)')
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
