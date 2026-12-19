#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V436-2d: SHLD OLAYLARI — bant-bazlı (w, r) çiftleri + B zinciri kapanışı.
shld edx, eax, cl @0x1061be48: PRE-state satırında EDX = w (kaynak),
ECX&0x1F = r (sayı). Sonraki satırda EDX = u (sonuç).
Zincir: u = ROL(w, r) · s = Y_k ⊕ w · B_{k+1} = u ⊕ s = Y_k ⊕ w ⊕ ROL(w,r)
Çıktı: v436_2d_shld_olaylari.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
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


TABLO_B120 = 0x1074848f
B_MAP = {
    142: 0x69642f6a, 143: 0xede3f1f5, 144: 0xc80e3ab2, 145: 0x6d860189,
    146: 0x4e05bd96, 147: 0x050e3a87, 148: 0x69dbb4e0,
    149: 0x824022c1, 150: 0x410f992b, 151: 0xf21122d3, 152: 0x22cae305,
    121: 0xf9a70015, 122: 0x66805c16,
}


def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & M32


def chart(blok):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    return a, x, y


# ---- shld olayları: her iki izden ----
olaylar = []
for et, kaynak in (('v433u1', 'gz'), ('v435u1', 'txt'), ('v436u1', 'txt')):
    yol = (f'{W}/{et}_tamiz.txt.gz' if kaynak == 'gz'
           else f'{W}/{et}_tamiz.txt')
    opener = gzip.open if kaynak == 'gz' else open
    onceki_satir = None
    with opener(yol, 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            eip = int(p[1], 16)
            if eip == 0x1061be48 and onceki_satir is not None:
                n = int(p[0])
                w = int(p[5], 16)          # EDX PRE = kaynak
                cl = int(p[4], 16) & 0xFF  # ECX PRE = sayı (cl)
                olaylar.append({'et': et, 'insn': n, 'w': w, 'cl': cl})
            onceki_satir = p
print(f'{len(olaylar)} shld olayı (0x1061be48)')

# ---- u'yu da çek (sonraki satır EDX) — pencere taraması ----
# (verimli: olay insn'lerinden ±2 satır — izleri tekrar tara)
detay = []
for et in ('v433u1', 'v435u1', 'v436u1'):
    hedefler = sorted(o['insn'] for o in olaylar if o['et'] == et)
    if not hedefler:
        continue
    yol = (f'{W}/{et}_tamiz.txt.gz' if et == 'v433u1' else f'{W}/{et}_tamiz.txt')
    opener = gzip.open if et == 'v433u1' else open
    hedef_kume = set(hedefler)
    sonraki = hedef_kume | {h + 1 for h in hedefler}
    with opener(yol, 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > max(sonraki):
                break
            if n in sonraki:
                detay.append((et, n, int(p[5], 16)))

# birleştir: (w, cl, u)
kayitlar = []
for o in olaylar:
    u = None
    for et, n, edx in detay:
        if et == o['et'] and n == o['insn'] + 1:
            u = edx
            break
    if u is not None:
        o['u'] = u
        o['r'] = o['cl'] & 0x1F
        o['rol_dogrulama'] = rol(o['w'], o['r']) == u
        kayitlar.append(o)

tam_rol = sum(1 for k in kayitlar if k['rol_dogrulama'])
print(f'u = ROL(w, r) doğrulaması: {tam_rol}/{len(kayitlar)}')

# ---- B zinciri kapanışı: B_{k+1} = Y_k ⊕ w ⊕ ROL(w, r) ----
# shld olayı hangi banda ait? B-üretim (0x1055ec91) olaylarından ileriye
# en yakın shld → o bandın u-su. Bant eşleşmesi: u değeri B_{k+1} ⊕ s
# bağıntısıyla sınanır: her (blok k, B_{k+1}) için tüm shld olaylarında
# Y_k ⊕ w ⊕ u == B_{k+1} olan var mı?
print('\nB-zinciri kapanışı (B_{k+1} = Y_k ⊕ w ⊕ ROL(w,r)):')
kapanan = 0
denenen = 0
for k in (120, 121, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150):
    if k + 1 not in B_MAP:
        continue
    A, X, Y = chart(k)
    B = B_MAP[k + 1]
    denenen += 1
    aday = None
    for kay in kayitlar:
        if 'u' not in kay:
            continue
        if (Y ^ kay['w'] ^ kay['u']) & M32 == B:
            aday = kay
            break
    if aday:
        kapanan += 1
        print(f"  b{k} → B_b{k+1}: w={aday['w']:#010x} r={aday['r']} "
              f"@{aday['insn']:,} ({aday['et']}) ✓")
    else:
        print(f'  b{k} → B_b{k+1}: shld adayı YOK ✗')
print(f'kapanan: {kapanan}/{denenen}')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'shld_olay_sayisi': len(olaylar),
    'rol_dogrulama': f'{tam_rol}/{len(kayitlar)}',
    'b_zinciri_kapanisi': f'{kapanan}/{denenen}',
    'olaylar': [{'et': k['et'], 'insn': k['insn'], 'w': hex(k['w']),
                 'cl': k['cl'], 'r': k.get('r'), 'u': hex(k['u']) if 'u' in k else None,
                 'rol_ok': k.get('rol_dogrulama')} for k in kayitlar],
}, open(f'{W}/v436_2d_shld_olaylari.json', 'w'), indent=1)
print(f'→ v436_2d_shld_olaylari.json ({time.time()-t0:.0f} sn)')
