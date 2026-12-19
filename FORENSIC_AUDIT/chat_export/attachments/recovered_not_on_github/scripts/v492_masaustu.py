#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, PC

def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        for d in ('MobWareHost_v1.0.0', 'setups', 'x', 'dx', 'VMDetection'):
            print(f'== Desktop\\{d} ==')
            print(sh(k, f'dir /b /s "C:\\Users\\Admib\\Desktop\\{d}" 2>nul', bekle=40)[:1200])
            print()
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
