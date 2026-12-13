#!/usr/bin/env python3
"""V489 öncesi zbx köprüsü canlılık testi: ping + ps d3dx_host + tools dizin kontrolü."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

k = Kopru(bekle=40)
k.ac()
r = k.cagri('ping', {})
ret = r.get('ret') or {}
print('PING:', json.dumps(ret, ensure_ascii=False)[:400])
alive = bool(ret)
o, _ = (None, None)
if alive:
    r2 = k.cagri('sh', {"cmd": "tasklist | findstr /i \"d3dx_host dump_host2\" & dir /b C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools\\bin | findstr /i \"kalkan d3dx_host zbx_inject\""}, 30)
    o = (r2.get('ret') or {}).get('out', '')
    print('DURUM:', o)
k.kapat()
print('AJAN:', 'CANLI' if alive else 'KAPALI')
