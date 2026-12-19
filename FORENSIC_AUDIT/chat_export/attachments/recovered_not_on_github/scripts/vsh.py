#!/usr/bin/env python3
"""Köprü sh yardımcısı: python3 vsh.py "<cmd>" [bekle_sn] [--kayit dosya]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

cmd = sys.argv[1]
bekle = 30.0
kayit = None
for a in sys.argv[2:]:
    if a == '--kayit':
        kayit = True   # sonraki arg dosya
    elif kayit is True:
        kayit = a
    else:
        bekle = float(a)
k = Kopru(bekle=bekle)
k.ac()
r = k.cagri('sh', {'cmd': cmd}, bekle)
ret = r.get('ret', {})
out = ret.get('out', '')
print(out)
sys.stderr.write(f"[exit={ret.get('exit')}]\n")
if isinstance(kayit, str):
    open(kayit, 'w', encoding='utf-8', errors='replace').write(out)
k.kapat()
