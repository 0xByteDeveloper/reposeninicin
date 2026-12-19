#!/usr/bin/env python3
"""V483-0: VM durum sondasi — ajan canli mi, __dz kac parca, tools agaci ne durumda."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
TOOLS = f'{KOK}\\tools'
DZ = f'{TOOLS}\\__dz'

k = Kopru(bekle=30)
k.ac()
r = k.cagri('sys.info', {}, 25)
print('[sys.info]', json.dumps(r.get('ret', r), ensure_ascii=False)[:300])

r = k.cagri('fs.ls', {'path': DZ}, 20)
ent = r.get('ret', {}).get('entries') or []
parcalar = sorted(e['name'] for e in ent if e['name'].endswith('.bin'))
toplam = sum(e.get('size', 0) for e in ent)
print(f'[__dz] {len(parcalar)} dosya, {toplam:,} bayt')
if parcalar:
    print('  ilk:', parcalar[0], ' son:', parcalar[-1])
    # yarim parca var mi (a/b sonekleri)
    yarim = [p for p in parcalar if p[-5] in 'ab' and p[-6].isdigit()]
    print('  yarim-parca:', yarim if yarim else 'yok')

r = k.cagri('fs.ls', {'path': TOOLS}, 20)
ent = r.get('ret', {}).get('entries') or []
print('[tools]', [(e.get('name'), e.get('kind')) for e in ent])
for alt in ('bin', 'dlls', 'bat', 'logs'):
    r = k.cagri('fs.ls', {'path': f'{TOOLS}\\{alt}'}, 15)
    e2 = r.get('ret', {}).get('entries') or []
    print(f'[tools\\{alt}]', [(e.get('name'), e.get('size')) for e in e2])
k.kapat()
print('=== SONDA TAMAM ===')
