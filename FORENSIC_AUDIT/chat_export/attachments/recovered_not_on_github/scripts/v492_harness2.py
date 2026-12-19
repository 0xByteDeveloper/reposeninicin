#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, kaydet, PC

def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        kok = PC + r'\Desktop\x\MOB_RENDER_HARNESS'
        for f in (r'REHBER\MOB_RENDER_HARNESS_REHBERI.md',):
            out = sh(k, f'type "{kok}\\{f}"', bekle=40)
            kaydet('harness_REHBER.md', out)
            print(out[:4200])
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
