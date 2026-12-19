#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PC'de Metin2 istemcisi araniyor (gerçek oyun → gerçek menü kanıtı)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps

def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        print('== suruculer ==')
        print(sh(k, 'wmic logicaldisk get name,description,volumename 2>nul').strip()[:400])
        print('\n== calisan sureclerde oyun var mi ==')
        print(sh(k, 'tasklist /fo csv | findstr /i "metin game client exe" | findstr /v "svchost"', bekle=40)[:500])
        print('\n== klasik Metin2 kurulum yerleri ==')
        for d in (r'C:\Metin2', r'C:\Program Files (x86)\Metin2', r'C:\Program Files\Metin2',
                  r'C:\Games', r'D:\Metin2', r'D:\Games', r'C:\Users\Admib\Desktop\Metin2',
                  r'C:\Users\Admib\Desktop'):
            out = sh(k, f'if exist "{d}" (dir /b "{d}" 2>nul | findstr /i "metin bin" ) else (echo .)', bekle=30).strip()
            if out and out != '.':
                print(f'  {d}: {out[:200]}')
        print('\n== masaustu kisa yollari ==')
        out = sh(k, 'dir /b "C:\\Users\\Public\\Desktop" & dir /b "C:\\Users\\Admib\\Desktop"', bekle=30)
        print(out[:600])
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
