#!/usr/bin/env python3
"""INSERT oncesi/sonrasi pencere goruntusu karsilastirmasi."""
import sys, os, json, time, base64
sys.path.insert(0, '/home/z/my-project/scripts')
from zbx import Kopru

K = None
def cagri(cmd, args, t=30):
    r = K.cagri(cmd, args, timeout=t)
    return r.get('ret', r)

def kaydet(ret, ad):
    b64 = ret.get('b64') or ret.get('png_b64')
    if not b64:
        print(f"[{ad}] b64 yok! ret={json.dumps(ret, default=str)[:200]}")
        return None
    p = f'/tmp/{ad}.png'
    open(p, 'wb').write(base64.b64decode(b64))
    print(f"[{ad}] {len(b64)} b64kr -> {p}")
    return p

K = Kopru(bekle=30)
K.ac()
try:
    # A: mevcut durum
    kaydet(cagri('shot', {"hwnd": "0x1C02E2"}), 'shot_A')
    # INSERT: menüyü degistir
    print("[insert]", cagri('input.keys', {"hwnd": "0x1C02E2", "keys": "{INSERT}"}))
    time.sleep(2)
    # B: INSERT sonrasi
    kaydet(cagri('shot', {"hwnd": "0x1C02E2"}), 'shot_B')
    # log kuyrugu
    r = cagri('fs.read', {"path": "C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools\\logs\\host_2396.log"}, 40)
    icerik = base64.b64decode(r['b64']).decode('utf-8', 'replace')
    open('/tmp/host_log3.txt', 'w').write(icerik)
    print('\n'.join(icerik.splitlines()[-6:]))
finally:
    K.kapat()
