#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V410-1f — TAM PROGRAMLA ETKİ MATRİSİ v2 + şablon testleri
(genal gramer çıktısı: 1.475 adım — V409'un 1.103'ünün eksiksiz hali)"""
import json
from collections import Counter, defaultdict

OUT = '/home/z/my-project/work/v392'
prog = json.load(open(f'{OUT}/v410_1e_tam_program.json'))
adimlar = prog['adimlar']
har = json.load(open('/home/z/my-project/download/v409_akis_haritasi.json'))

def parz(s):
    s = s.replace('#', '').replace(',', '')
    if '(' in s: s = s.split('(')[0]
    lo, hi = s.split('-')
    return int(lo), int(hi)

segs = {}
for m in har['mob_segmentler']:
    lo, hi = parz(m['insn'])
    segs[m['ad']] = (lo, hi)

def seg_ad(insn):
    for ad, (lo, hi) in segs.items():
        if lo <= insn <= hi:
            return ad
    return None

def sinif(v):
    v &= 0xFFFFFFFF
    if v in (0x200800a, 0x3008016, 0x6008030): return 'PROTOKOL'
    if 0x2f7000 <= v <= 0x2f9000: return 'YIĞIN'
    if 0x10550000 <= v <= 0x10c01000: return 'İMAJ'
    if v in (0x1db0, 0x1db1): return '1DB0'
    if v <= 0xff: return 'SABİT'
    return 'DEĞER'

# değer kaynağı: SLOT olayındaki 'kaynak' yazmacın DEĞERİ o insn'de —
# iz kayıtlarından al (K tablosu lazım; iz yükle)
iz = json.load(open('/home/z/my-project/work/v390/v409k1_izp_iz.json'))
K = {}
for r in iz:
    insn = int(r[0])
    K[insn] = [int(x, 16) for x in r[2:]]  # eax..esp
REGIDX = {'eax': 0, 'ebx': 1, 'ecx': 2, 'edx': 3, 'esi': 4, 'edi': 5, 'ebp': 6, 'esp': 7}

def deger_al(insn, kaynak):
    # slot yazım talimatındaki kaynak yazmacın değeri = SONRAKİ iz kaydında
    # (talimat yürütüldükten sonra) — iz 'talimat-öncesi' kaydeder
    for d in (0, 1):
        k = K.get(insn + d)
        if k:
            v = k[REGIDX[kaynak]]
            if d == 0 and kaynak in ('edx', 'eax', 'ecx', 'esi', 'edi', 'ebx'):
                return v  # yazmaç-öncesi: mov [esp+x],REG → REG değeri zaten mevcut
    return None

matris = {}
for ad, (lo, hi) in sorted(segs.items(), key=lambda x: x[1][0]):
    A = [a for a in adimlar if lo <= a['insn_bayt'] <= hi]
    yazi = []
    for a in A:
        for indeks, kaynak, eip in a.get('slot_yaz', []):
            if indeks % 4 == 0 and indeks < 64:
                deger = deger_al(a['insn_bayt'], kaynak)
                yazi.append((a['insn_bayt'], indeks // 4, deger, sinif(deger) if deger is not None else '?'))
    slot_map = defaultdict(list)
    for insn, slot, deger, s in yazi:
        if deger is not None:
            slot_map[slot].append(deger)
    matris[ad] = dict(
        adim=len(A), yazim=len(yazi),
        slotlar=sorted(slot_map),
        sinif=Counter(s for *_, s in yazi),
        slot_map={str(k): [hex(v) for v in vs] for k, vs in sorted(slot_map.items())},
        dizi=[[i, s, hex(d) if d is not None else None, c] for i, s, d, c in yazi],
    )

print('=== TAM ETKİ MATRİSİ (1.475 adım, 22 segment) ===')
for ad, m in matris.items():
    print(f"{ad:5s} adım={m['adim']:>3} yazım={m['yazim']:>3} sinif={dict(m['sinif'])}")

# şablon testleri (tam veriyle)
print('\n=== ŞABLON TESTLERİ (tam program) ===')
def dizisi(ad):
    return matris[ad]['dizi']
for a, b in [('S2','S4'), ('S2b','S4b'), ('S2b','S13b'), ('S1a','S1b'),
             ('S6a','S6b'), ('S12a','S12b'), ('S0','S5'), ('S3','S14')]:
    da, db = dizisi(a), dizisi(b)
    va = [x[2] for x in da]; vb = [x[2] for x in db]
    sa = [x[1] for x in da]; sb = [x[1] for x in db]
    print(f"{a} vs {b}: slot-dizisi={'EŞİT' if sa==sb else 'farklı'} değer-dizisi={'EŞİT' if va==vb else 'farklı'} ({len(va)} vs {len(vb)})")

# S2'nin 2 ekstra adımı (V409 61 → genel 63): hangileri?
eski = json.load(open('/home/z/my-project/download/v409_mob_svm_programi.json'))['adimlar']
lo, hi = segs['S2']
eski_insn = {a['insn_bayt'] for a in eski if lo <= a['insn_bayt'] <= hi}
yeni_insn = [a['insn_bayt'] for a in adimlar if lo <= a['insn_bayt'] <= hi]
fark = [i for i in yeni_insn if i not in eski_insn]
print(f"\nS2'nin V409'da eksik 2 adımı: insn={fark}")

json.dump({'matris': matris}, open(f'{OUT}/v410_1f_etki_matrisi_tam.json', 'w'), indent=1)
print(f'\n→ {OUT}/v410_1f_etki_matrisi_tam.json')
