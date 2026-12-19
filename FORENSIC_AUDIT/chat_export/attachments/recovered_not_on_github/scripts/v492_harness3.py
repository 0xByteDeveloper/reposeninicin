#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, kaydet, PC

def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        kok = PC + r'\Desktop\x\MOB_RENDER_HARNESS'
        out = sh(k, f'type "{kok}\\REHBER\\MOB_RENDER_HARNESS_REHBERI.md"', bekle=40)
        # T3 bolumunden itibaren yazdir (4. KATMAN T3)
        i = out.find('4. KATMAN T3')
        if i < 0:
            i = out.find('## 4')
        kaydet('harness_REHBER_T3.md', out[i:i+6000])
        print(out[i:i+6000])
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
