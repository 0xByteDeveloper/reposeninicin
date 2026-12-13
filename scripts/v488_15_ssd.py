#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 15 — SSD MODEL ÇIPALARI: .data segmentlerinde desen ara.
Önce SKHYNIXP31M2'yi doğrula (SKHYNIX markası başka yerde de var mı),
sonra tüm SSD modelleri + markaları desen-eşleştir, S'i kur."""
import struct, json, re
from collections import defaultdict

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll','rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
dd = data[DATA_RAW:DATA_RAW+0x800000]
N = len(dd)

# tüm segmentler
segler = []
cur = None
for r in range(N):
    va = DATA_VA + r
    sv = dd[r] ^ CYCLE[va % 8]
    if sv != 0:
        if cur is None: cur = r
    else:
        if cur is not None:
            if r - cur >= 3:
                segler.append((DATA_VA + cur, [dd[k] ^ CYCLE[(DATA_VA+k)%8] for k in range(cur, r)]))
            cur = None
print(f"segment: {len(segler)}")

def desen(seq):
    g, out = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        out.append(g[x])
    return tuple(out)

# SSD marka + model listesi (.rdata'dan)
MARKALAR = ['KINGSTON','SAMSUNG','WESTERNDIGITAL','SEAGATE','CRUCIAL','INTEL','SANDISK',
            'ADATA','TOSHIBA','PNY','TRANSCEND','CORSAIR','MICRON','HITACHI','WD_BLACK',
            'TEAMGROUP','LEXAR','SKHYNIX']
MODELLER = ['SV300S37A120G','850EVO120G','BX500240G','ST2000DM008','MX500500G','660P512G',
            '870QVO1TB','NV1M2NVMe500GB','SU800512GB','SN7501TB','XPGSX8200PRO512G',
            'P1NVMe500GB','CS900120GB','X400256GB','EX9201TB','Blue3D500GB','Rocket1TB',
            'EX2Ultra2TB','SN5701TB','IronWolf6TB','SKHYNIXP31M2','RedNAS8TB','XLR88TB',
            'T5Portable1TB','970EVOPlus1TB','CT500P5SSD8','HITACHI3TB','Black2TB','GX2SSD1TB']

# S: tohum + SKHYNIXP31M2
S, Sr = {}, {}
for ch, s in [('%',0x16),('s',0x34),(',',0x32),(' ',0x33),('.',0x10),('0',0x0b),('f',0x37),('p',0x24),('x',0x03)]:
    S[ord(ch)] = s; Sr[s] = ord(ch)
sv_skh = [0x4b,0x3d,0x19,0x2c,0x53,0x27,0x8a,0x82,0x86,0x56,0xea,0xca]
for ch, s in zip('SKHYNIXP31M2', sv_skh):
    S[ord(ch)] = s; Sr[s] = ord(ch)

# 1) SKHYNIX markası (7-sval öneki) başka segmentte var mı?
on_ek = sv_skh[:7]
print("\n=== 'SKHYNIX' öneki taraması ===")
for va, seg in segler:
    for i in range(len(seg) - 6):
        if seg[i:i+7] == on_ek:
            print(f"  {hex(va)}+{i}: SKHYNIX...  (segment: {[hex(x) for x in seg[:20]]})")

# 2) tüm marka/model crib'leri: desen eşleşen tüm segmentler
print("\n=== MARKA/MODEL DESEN EŞLEŞMELERİ (S tutarlılık kontrolüyle) ===")
def tutarli(w, seg):
    for c, s in zip(w, seg):
        if ord(c) in S and S[ord(c)] != s: return False
        if s in Sr and Sr[s] != ord(c): return False
    return True
CRIB = [(w, 'model') for w in MODELLER] + [(w, 'marka') for w in MARKALAR]
bulunanlar = defaultdict(list)
for va, seg in segler:
    if len(seg) > 40: continue
    for w, tur in CRIB:
        if len(w) != len(seg): continue
        if desen(w) != desen(seg): continue
        ok = tutarli(w, seg)
        yeni = sum(1 for c in w if ord(c) not in S)
        bulunanlar[w].append((va, seg, ok, yeni))
for w in sorted(bulunanlar):
    for va, seg, ok, yeni in bulunanlar[w]:
        print(f"  {w!r} @ {hex(va)} S-tutarli={ok} yeni-cift={yeni} sv={[hex(x) for x in seg]}")

json.dump({'segment_say': len(segler)}, open('/home/z/my-project/scripts/v488_15_ozet.json','w'))
print("\nbitti")
