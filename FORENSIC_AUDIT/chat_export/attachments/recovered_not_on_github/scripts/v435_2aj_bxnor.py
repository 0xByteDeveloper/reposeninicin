#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/J: B = ~(u ⊕ v) — İMGE-OKUMALI KAPALI FORM (nihai seviye).
Keşif zinciri: B = ~(P&Q) · P = u|v · Q = ~(u&v) → B = ~(u⊕v) = XNOR.
u = img32[EBP], v = img32[EBP+4] — EBP, VM'nin imge üzerindeki gezgin
işaretçisi (SING iniş modeliyle aynı yapı!).
Bu betik:
  1) TÜM B-üretim olaylarında (0x1055ec91 or eax,ecx) EBP'yi izden çeker;
  2) u/v'yi statik imgeden okur; B_iz == ~(u^v) doğrular;
  3) p_k (EBP) dizisini çıkarır — bloklarla ilişkisi (ileri-öngörülebilirlik).
Çıktı: v435_2aj_b_xnor.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


def img32(a):
    return struct.unpack('<I', oku(a, 4))[0]


# ---- 1) tüm B-üretim olayları: EBP + sonuç B ----
olaylar = []
for et in ('v433u1', 'v434u1'):
    with gzip.open(f'{W}/{et}_tamiz.txt.gz', 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            if int(p[1], 16) != 0x1055ec91:
                continue
            n = int(p[0])
            eax, ecx, ebp = int(p[2], 16), int(p[4], 16), int(p[9], 16)
            olaylar.append({'et': et, 'insn': n, 'eax_pre': eax, 'ecx_pre': ecx,
                            'ebp': ebp})
print(f'{len(olaylar)} B-üretim olayı (or eax,ecx @0x1055ec91)')

# not/not sonrası: or eax,ecx PRE-state → EAX=~P_asli, ECX=~Q_asli
# B = EAX|ECX; P_asli = [ebp] (u), Q_asli = [ebp+4] (v)
# B = ~u | ~v = ~(u&v)... beklenen: B = ~(u^v)?? — hayır:
# P = u|v, Q = ~(u&v) derlemesi 2. seviye; EN ÜST: B = ~(P&Q) = ~(u^v).
# or eax,ecx satırında EAX = ~P = ~(u|v), ECX = ~Q = u&v
#   → B = EAX|ECX = ~(u|v) | (u&v) = XNOR(u,v) = ~(u^v)
kayitlar = []
for o in olaylar:
    p_adr = o['ebp']
    u = img32(p_adr)
    v = img32(p_adr + 4)
    b_iz = (o['eax_pre'] | o['ecx_pre']) & 0xFFFFFFFF
    b_formul = (~(u ^ v)) & 0xFFFFFFFF
    kayitlar.append({'et': o['et'], 'insn': o['insn'], 'p': hex(p_adr),
                     'u': hex(u), 'v': hex(v), 'B_iz': hex(b_iz),
                     'B_formul': hex(b_formul), 'uyum': b_iz == b_formul})

# ---- 2) doğrulama + p dizisi ----
tam = sum(1 for k in kayitlar if k['uyum'])
print(f'statik-imge XNOR formülü: {tam}/{len(kayitlar)} uyumlu')
print(f'\np_k (EBP) dizisi — ilk 44:')
onceki_p = None
for k in kayitlar[:44]:
    p_val = int(k['p'], 16)
    fark = f'{p_val - onceki_p:+d}' if onceki_p else ''
    print(f"  {k['et']} @{k['insn']:,}: p={k['p']} · u={k['u']} v={k['v']} → "
          f"B={k['B_iz']} {'✓' if k['uyum'] else '✗ formül:' + k['B_formul']} {fark}")
    onceki_p = p_val

# ---- 3) gerçek-bant B'leriyle eşleşme ----
bilinen = {int(r['B'], 16): r['blok'] for r in
           json.load(open(f'{W}/v435_2a_bpay_formul.json'))['bantlar']}
eslesen = 0
for k in kayitlar:
    b = int(k['B_iz'], 16)
    if b in bilinen:
        k['blok'] = bilinen[b]
        eslesen += 1
print(f'\nbilinen bantlarla eşleşen: {eslesen}')

json.dump({'formul': 'B = ~(img32[p] ^ img32[p+4]) — p = EBP @ or eax,ecx (0x1055ec91)',
           'olaylar': kayitlar},
          open(f'{W}/v435_2aj_b_xnor.json', 'w'), indent=1)
print(f'→ v435_2aj_b_xnor.json ({time.time()-t0:.0f} sn)')
