#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1a: GİZEMLİ FAZ (#120.55M-#127.48M, iki GMFN arası) VM dialekt analizi.
Kaynak: v411k3 olay_ring.txt (son 120k talimat disasm, #121.37M-#122.7M — faz İÇİ).
Çıktı: EIP dağılımı, mnemonic karışımı, döngü yapısı, benzersiz EIP sayısı."""
from collections import Counter

eip_sayfa = Counter()
eip_tam = Counter()
mnemo = Counter()
satirlar = []
with open('/home/z/my-project/work/v393/v411k3_olay_ring.txt') as f:
    for line in f:
        if not line.startswith('#'):
            continue
        if ' OLAY' in line or ' regs' in line:
            continue
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        insn_s, eip_s, dis = parts
        try:
            eip = int(eip_s.rstrip(':'), 16)
        except ValueError:
            continue
        eip_sayfa[(eip >> 12) << 12] += 1
        eip_tam[eip] += 1
        m = dis.split()
        mnemo[m[0] if m else '?'] += 1
        satirlar.append((insn_s, eip, dis.strip()))

print('toplam talimat:', len(satirlar))
print('ilk:', satirlar[0][0], 'son:', satirlar[-1][0])
print()
print('--- EIP sayfa dağılımı (top 12) ---')
for a, c in eip_sayfa.most_common(12):
    print(f'  0x{a:08x}: {c:,}')
print()
print('--- mnemonik dağılımı (top 18) ---')
for m, c in mnemo.most_common(18):
    print(f'  {m}: {c:,}')
print()
print('benzersiz EIP:', len(eip_tam))
print('en sıcak 10 EIP:')
for e, c in eip_tam.most_common(10):
    print(f'  0x{e:08x}: {c:,}')

# ilk 60 talimatı yazdır — fazın ham dokusu
print()
print('--- İLK 40 TALİMAT ---')
for s in satirlar[:40]:
    print(f'  {s[0]} {s[1]:#010x}: {s[2]}')
