#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V390-1 keşif 2: (a) iniş → sonraki load ilişkisi, (b) 6 EBP-yeniden-yazım
istisnası, (c) #191 uyumsuzluğu, (d) 0x105cd000 tablosuna YAZMA logları."""
import json, re
from collections import Counter

WORK = '/home/z/my-project/work'
KAYIT = re.compile(r'^#(\d+) 0x([0-9a-f]+): (.*)$')

satir = []
for line in open(f'{WORK}/v378/v378m_olay_ring.txt'):
    m = KAYIT.match(line.strip())
    if m:
        satir.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
idx = {s[0]: i for i, s in enumerate(satir)}
akis = json.load(open(f'{WORK}/v380/v389_failpath_akis.json'))

# (a) iniş → sonraki load farkı
inis = json.load(open(f'{WORK}/v380/v390_0b_inis.json'))['inis']
fark = Counter()
for n, inis_hex, ebp_hex, gercek_hex, load_hex, site in inis:
    if inis_hex == ebp_hex:
        fark[int(load_hex, 16) - int(inis_hex, 16)] += 1
print('(a) sonraki_load − iniş farkı (yalnız iniş==ebp):', fark.most_common(12))

# (b) EBP yeniden-yazım istisnaları: olaylar arası yolda lea/mov ebp bul
EBP_LEA_MOV = re.compile(r'^(lea|mov) ebp, ')
istisna = []
for n in range(len(akis) - 1):
    A, B = akis[n], akis[n + 1]
    i0, i1 = idx.get(A['insn']), idx.get(B['insn'])
    if i0 is None or i1 is None or i1 <= i0:
        continue
    for j in range(i0, i1 + 1):
        if EBP_LEA_MOV.match(satir[j][2]):
            istisna.append((n, j - i0, satir[j][1], satir[j][2],
                            A['site'], B['site']))
print('\n(b) lea/mov ebp istisnaları:', len(istisna))
for e in istisna:
    print(f'   olay#{e[0]} +{e[1]} insn @0x{e[2]:08x}: {e[3]}   ({e[4]} -> {e[5]})')

# (c) #191 uyumsuzluğu: tam yolu bas
print('\n(c) olay#191 yolu:')
A, B = akis[191], akis[192]
i0, i1 = idx.get(A['insn']), idx.get(B['insn'])
for j in range(i0, min(i1 + 1, i0 + 40)):
    print(f'   {satir[j][0]} 0x{satir[j][1]:08x}: {satir[j][2]}')

# (d) 0x105cd000 tablosu yazma logları (hangi kanalda var?)
import os
print('\n(d) sayfa_yazma kanalları:')
for d in ('v376/mkdf1', 'v376/skdf1', 'v377/v377a', 'v377/v377c', 'v378/v378a',
          'v378/v378c', 'v378/v378g', 'v378/v378k', 'v378/v378m',
          'v379/v379a', 'v380/v385_1_a', 'v380/v385_1_c'):
    p = f'{WORK}/{d}_sayfa_yazma.json'
    if not os.path.exists(p):
        continue
    try:
        w = json.load(open(p))
    except Exception as e:
        print(f'   {d}: OKUNAMADI {e}')
        continue
    T0, T1 = 0x105cd000, 0x105cd0a4
    hits = []
    if isinstance(w, list):
        for rec in w:
            # kayıt biçimi çeşitli: (insn, eip, addr, boy, deger?) sözlük?
            if isinstance(rec, dict):
                a = int(rec.get('adr', rec.get('addr', '0x0')), 16)
                if T0 <= a < T1:
                    hits.append(rec)
            elif isinstance(rec, (list, tuple)) and len(rec) >= 3:
                try:
                    a = int(rec[1], 16) if isinstance(rec[1], str) else rec[1]
                except Exception:
                    continue
                if T0 <= a < T1:
                    hits.append(rec)
    print(f'   {d}: {len(w)} kayıt · 0x105cd000 yazması: {len(hits)}')
    for h in hits[:3]:
        print('      ', str(h)[:180])
