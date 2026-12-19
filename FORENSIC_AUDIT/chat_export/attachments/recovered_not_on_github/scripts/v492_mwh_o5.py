#!/usr/bin/env python3
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps, kaydet, PC

def ana():
    k = Kopru(bekle=45)
    k.ac()
    try:
        time.sleep(3)
        out = sh(k, f'type "{PC}\\Desktop\\logs\\kalkan_3924.log"', bekle=45)
        kaydet('b4_kalkan_tam.txt', out)
        print(out)
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
