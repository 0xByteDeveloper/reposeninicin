#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V390 keşif 3: (a) #191 tam yolu — ebp'ye dokunan HER talimat; (b) tüm yazma
kanallarında 0x105cd000-0x105cd0a4 aralığı taraması (format-agnostik)."""
import json, re, glob, os

WORK = '/home/z/my-project/work'
KAYIT = re.compile(r'^#(\d+) 0x([0-9a-f]+): (.*)$')

satir = []
for line in open(f'{WORK}/v378/v378m_olay_ring.txt'):
    m = KAYIT.match(line.strip())
    if m:
        satir.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
idx = {s[0]: i for i, s in enumerate(satir)}
akis = json.load(open(f'{WORK}/v380/v389_failpath_akis.json'))

A, B = akis[191], akis[192]
i0, i1 = idx.get(A['insn']), idx.get(B['insn'])
print(f'(a) olay#191→#192 dilimi: {i1-i0} insn · EBP\'ye dokunanlar:')
for j in range(i0, i1 + 1):
    t = satir[j][2]
    if 'ebp' in t or 'bp,' in t or t.startswith('pop') or t.startswith('leave'):
        print(f'   +{j-i0:4d} 0x{satir[j][1]:08x}: {t}')
print('   (son 12 insn):')
for j in range(max(i0, i1 - 12), i1 + 1):
    print(f'   +{j-i0:4d} 0x{satir[j][1]:08x}: {satir[j][2]}')

# (b) tüm yazma kanallarında 0x105cd000 taraması — format-agnostik
print('\n(b) 0x105cd000-0x105cd0a4 yazma taraması:')
T0, T1 = 0x105cd000, 0x105cd0a4
ADRH = re.compile(r'0x([0-9a-f]{8})')


def tara(obj, yol, hits):
    """JSON'u dolaş; 0x105cd0xx geçen her değer/satırı topla."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            tara(v, f'{yol}.{k}', hits)
    elif isinstance(obj, list):
        for n, v in enumerate(obj):
            tara(v, f'{yol}[{n}]', hits)
    elif isinstance(obj, str):
        for m in ADRH.finditer(obj):
            a = int(m.group(1), 16)
            if T0 <= a < T1:
                hits.append(yol)
                break
    elif isinstance(obj, int):
        if T0 <= obj < T1:
            hits.append(yol)


for p in sorted(glob.glob(f'{WORK}/v3*/*yazma*.json') +
                glob.glob(f'{WORK}/v3*/*shim*.json') +
                glob.glob(f'{WORK}/v3*/*retard*.json')):
    boyut = os.path.getsize(p)
    if boyut > 60_000_000:
        print(f'   {p}: ATLANDI (büyük)')
        continue
    try:
        d = json.load(open(p))
    except Exception:
        continue
    hits = []
    tara(d, '', hits)
    if hits:
        print(f'   {p}: {len(hits)} ISABET')
        for h in hits[:5]:
            print('      ', h[:150])
