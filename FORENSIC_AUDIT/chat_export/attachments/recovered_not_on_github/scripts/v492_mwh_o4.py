#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps, kaydet, PC

def ana():
    k = Kopru(bekle=45)
    k.ac()
    try:
        boy = ps(k, f"(Get-Item '{PC}\\Desktop\\logs\\kalkan_3924.log').Length").strip()
        print('log boyut:', boy)
        for aralik in ('1,80',):
            out = ps(k, f"$c=Get-Content '{PC}\\Desktop\\logs\\kalkan_3924.log'; $c[{aralik}] -join [char]13")
            kaydet(f'b4_kalkan_ilk.txt', out)
            print(out[:2500])
        son = ps(k, f"Get-Content '{PC}\\Desktop\\logs\\kalkan_3924.log' | Select-Object -Last 60")
        kaydet('b4_kalkan_son.txt', son)
        print('--- SON 60 ---')
        print(son)
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
