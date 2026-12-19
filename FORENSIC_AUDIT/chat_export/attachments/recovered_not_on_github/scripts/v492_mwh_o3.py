#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tur-B otopsis 3: Desktop\logs'ta kalkan logu var mı?"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps, kaydet, PC

def ana():
    k = Kopru(bekle=30); k.ac()
    try:
        print('== Desktop\\logs ==')
        print(sh(k, f'if exist "{PC}\\Desktop\\logs" dir /b /o-d "{PC}\\Desktop\\logs"'))
        print('== son kalkan logu (BANNER + park + son 40) ==')
        out = ps(k, f"$f=Get-ChildItem '{PC}\\Desktop\\logs\\kalkan_*.log' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName; '--- BANNER/PARK ---'; Get-Content $f.FullName | Select-String 'BANNER|PARK|A10|A17|A18|cfg|OLUM|CRASH|EIP' | Select-Object -First 30; '--- SON 30 ---'; Get-Content $f.FullName | Select-Object -Last 30 }}")
        kaydet('b3_kalkan_log.txt', out)
        print(out or '(log yok)')
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
