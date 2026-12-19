#!/usr/bin/env python3
import sys, os, json, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru

def ana():
    k = Kopru(bekle=60); k.ac()
    try:
        r = k.cagri('win.list', {}, timeout=60)
        ws = r.get('ret', {}).get('windows', [])
        print('toplam pencere:', len(ws))
        for w in ws:
            s = json.dumps(w, ensure_ascii=False, default=str)
            if any(x in s.lower() for x in ('metin', 'mwh', 'zbx', 'kalkan', 'cmd', 'powershell')):
                print(s)
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
