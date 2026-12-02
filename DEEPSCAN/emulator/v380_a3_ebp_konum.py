#!/usr/bin/env python3
"""V380 Analiz A3: EBP değeri ring'de NEREDE görünüyor?
Geriye (mevcut handler girişi) vs ileriye (sonraki handler) arama + ham glue dump.
"""
import re, json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'

def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
ridx = {n: i for i, (n, a, t) in enumerate(ring)}
kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
pos = [(ridx[r[0]], r) for r in kl if r[0] in ridx]

# 1) EBP değerleri ring'de hiç EIP olarak var mı (herhangi bir yerde)?
eip_set = Counter(a for (_, a, _) in ring)
ebp_gorunum = Counter()
for i, r in pos:
    ebp_gorunum[eip_set.get(r[4], 0) > 0] += 1
print(f"EBP değeri ring'de EIP olarak görünüyor mu: {dict(ebp_gorunum)}")

# 2) konum analizi: EBP_i, yazar_i'ye göre nerede? (geriye/ileriye ilk görünum)
def pozisyon_bul(k):
    """EBP_k'nin yazar_k civarındaki konumunu bul: (rel_idx, nerede)"""
    i0, r0 = pos[k]
    ebp_val = r0[4]
    # geriye: yazar_{k-1} ile yazar_k arası
    geri = None
    if k >= 1:
        i_prev = pos[k-1][0]
        for j in range(i_prev, i0):
            if ring[j][1] == ebp_val:
                geri = j - i0  # negatif = yazardan kaç talimat önce
                break
    # ileriye: yazar_k ile yazar_{k+1} arası
    ileri = None
    if k + 1 < len(pos):
        i_next = pos[k+1][0]
        for j in range(i0 + 1, i_next):
            if ring[j][1] == ebp_val:
                ileri = j - i0
                break
    return geri, ileri

sonuc = Counter()
detay = []
for k in range(1, len(pos) - 1):
    geri, ileri = pozisyon_bul(k)
    if geri is not None: sonuc['geriye_bulundu'] += 1
    if ileri is not None: sonuc['ileriye_bulundu'] += 1
    if geri is None and ileri is None: sonuc['hiçbiri'] += 1
    if len(detay) < 12 and (geri is None) != (ileri is None):
        detay.append((k, geri, ileri, hex(pos[k][1][4])))
print(f"\nEBP konumu (yazar k, aralık k-1..k+1): {dict(sonuc)}")
print(f"tek-yönlü örnekler: {detay}")

# 3) HAM GLUE DUMP — ilk slot-faz yazar çiftinin tamamı
def faz(r):
    n, eip, ebx, esi, ebp = r
    if 128_056_200 <= n <= 128_067_000 and 0x10615b00 <= esi <= 0x10616000:
        return 'slot'
    return 'diğer'

slot_idx = [k for k, (i, r) in enumerate(pos) if faz(r) == 'slot']
print(f"\nslot fazı yazar sayısı: {len(slot_idx)}")
k0 = slot_idx[5]
i0, r0 = pos[k0]
i1, r1 = pos[k0 + 1]
print(f"=== GLUE DUMP: yazar #{r0[0]} {r0[1]:#x} → yazar #{r1[0]} {r1[1]:#x} ===")
print(f"    EBP@yazar_k = {r0[4]:#x}, EBP@yazar_k+1 = {r1[4]:#x}")
for j in range(i0 - 2, i1 + 2):
    n, a, t = ring[j]
    isaret = ''
    if j == i0: isaret = '  <<< YAZAR_k'
    if j == i1: isaret = '  <<< YAZAR_k+1'
    if a == r0[4]: isaret += '  <<< EBP_k EIP!'
    if a == r1[4]: isaret += '  <<< EBP_k+1 EIP!'
    print(f"  #{n} {a:#x}: {t}{isaret}")

# 4) bir sonraki çift de
k0 = slot_idx[6]
i0, r0 = pos[k0]
i1, r1 = pos[k0 + 1]
print(f"\n=== GLUE DUMP 2: yazar #{r0[0]} {r0[1]:#x} → yazar #{r1[0]} {r1[1]:#x} ===")
print(f"    EBP@yazar_k = {r0[4]:#x}, EBP@yazar_k+1 = {r1[4]:#x}")
for j in range(i0 - 2, i1 + 2):
    n, a, t = ring[j]
    isaret = ''
    if j == i0: isaret = '  <<< YAZAR_k'
    if j == i1: isaret = '  <<< YAZAR_k+1'
    if a == r0[4]: isaret += '  <<< EBP_k EIP!'
    if a == r1[4]: isaret += '  <<< EBP_k+1 EIP!'
    print(f"  #{n} {a:#x}: {t}{isaret}")
