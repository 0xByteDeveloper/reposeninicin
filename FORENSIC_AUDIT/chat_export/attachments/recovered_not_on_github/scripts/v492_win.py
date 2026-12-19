#!/usr/bin/env python3
import sys, os, json, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, KANIT

def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        r = k.cagri('win.list', {'filter': 'Metin2'}, timeout=45)
        print(json.dumps(r, ensure_ascii=False, indent=1, default=str)[:2000])
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
