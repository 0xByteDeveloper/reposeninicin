#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V436-2b: Y-HANESİ KÖPRÜSÜ — Y_k = w_k ⊕ s_k keşfinin tam doğrulaması.
Keşif: b121 örneğinde w ⊕ ~v (= w ⊕ s) == Y_b120 (çizelge Y hanesi) —
u/v kökleri çizelgeye BAĞLI!

Türetme zinciri:
  Y_k    = w_k ⊕ s_k                    (keşfedilen köprü)
  u_k    = ROL(w_k, 22)                 (shld @0x1061be48)
  B_{k+1} = u_k ⊕ s_k                   (çünkü B = ~(u⊕v), v = ~s)
         = Y_k ⊕ (w_k ⊕ ROL(w_k,22))    = Y_k ⊕ D_k
  D_k    = w_k ⊕ ROL(w_k,22)            (rotasyon-farkı — yapısal alt uzay)
  RVA_{k+1} = A_{k+1} ⊕ B_{k+1}

Bu betik:
  1) b141-b150 bantlarında B_{k+1} (izden) ⊕ Y_k (çizelgeden) = D_k çıkarır;
  2) her D_k'nın geçerli rotasyon-farkı olduğunu GF(2) lineer cebirle sınar
     (w ⊕ rol22(w) = D çözülebilir mi?);
  3) b121 klasik örneğiyle çapraz doğrulama.
Çıktı: v436_2b_y_kopru.json
"""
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

# ---- B_{k+1} değerleri: izlerden (E-ekseni kayıtları) ----
# v436u1: b149 B=0x410f992b · b150 B=0xf21122d3 · b151 B=0x22cae305
# v435u1: b142 B=0x69642f6a · b143 0xede3f1f5 · b144 0xc80e3ab2 ·
#         b145 0x6d860189 · b146 0x4e05bd96 · b147 0x050e3a87 ·
#         b148 0x69dbb4e0
B_MAP = {
    142: 0x69642f6a, 143: 0xede3f1f5, 144: 0xc80e3ab2, 145: 0x6d860189,
    146: 0x4e05bd96, 147: 0x050e3a87, 148: 0x69dbb4e0,
    149: 0x824022c1, 150: 0x410f992b, 151: 0xf21122d3, 152: 0x22cae305,
    121: 0xf9a70015,   # klasik örnek (v433/v434 izlerinden)
}
# RVA_{k+1} gerçek tabanlar (izden doğrulanmış)
TABAN_MAP = {
    142: 0x10707c92, 143: 0x10743d24, 144: 0x1074888b, 145: 0x10bb0df4,
    146: 0x10bb6204, 147: 0x1070a63f, 148: 0x106d325c, 149: 0x10556f88,
    150: 0x105ddee1, 151: 0x10718f48, 121: 0x105c69c5,
}


def chart(blok):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    return a, x, y


# ---- GF(2) lineer cebir: w ⊕ rol22(w) = D çözülebilirlik ----
def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & M32


# rotasyon-fark haritasının görüntü uzayı: 2^32 tarama yapamayız —
# harita L(w) = w ⊕ rol22(w). Lineer: 32x32 GF(2) matrisi kur.
def mat_olustur(r):
    M = []
    for bit in range(32):
        w = 1 << bit
        col = w ^ rol(w, r)
        M.append(col)
    return M


def cozulebilir(D_hedef, r=22):
    """w ⊕ rol_r(w) = D çözülebilir mi? Yörünge-parite testi + kurucu çözüm.
    rot-r bit-yörüngeleri: her yörüngede döngü-paritesi 0 olmalı
    (her w-biti çift kez katkı verir)."""
    from math import gcd
    g = gcd(r, 32)
    gorunen = [False] * 32
    for b0 in range(32):
        if gorunen[b0]:
            continue
        # yörünge: b0, b0+r, b0+2r, ... (mod 32)
        orbit = []
        b = b0
        while True:
            orbit.append(b)
            gorunen[b] = True
            b = (b + r) % 32
            if b == b0:
                break
        parite = 0
        for bb in orbit:
            parite ^= (D_hedef >> bb) & 1
        if parite:
            return False, None
    # kurucu çözüm: her yörüngede ilk biti 0 seç, zincirle çöz
    w = 0
    gorunen2 = [False] * 32
    for b0 in range(32):
        if gorunen2[b0]:
            continue
        orbit = []
        b = b0
        while True:
            orbit.append(b)
            gorunen2[b] = True
            b = (b + r) % 32
            if b == b0:
                break
        # w_{b_{i+1}} = w_{b_i} ⊕ D_{b_i}
        wb = 0
        for i in range(len(orbit)):
            bi = orbit[i]
            bj = orbit[(i + 1) % len(orbit)]
            if (w >> bi) & 1:
                pass
            # D_bi = w_bi ⊕ w_bj → w_bj = w_bi ⊕ D_bi
            wbj = ((w >> bi) & 1) ^ ((D_hedef >> bi) & 1)
            if wbj:
                w |= 1 << bj
            # (son adım döngü kapanışı — parite 0 garantisiyle tutarlı)
    return ((w ^ rol(w, r)) & M32) == D_hedef, w


print('Y-KÖPRÜSÜ DOĞRULAMASI: B_{k+1} = Y_k ⊕ D_k · D_k = w⊕ROL(w,22)')
print(f"{'bant':>6s} {'B[k+1]':>10s} {'Y[k]':>10s} {'D[k]':>10s} "
      f"{'rol22-çözülebilir':>16s} {'RVA kontrol':>12s}")
sonuclar = []
for k in (120, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150):
    if k == 120:
        B = B_MAP[121]          # b121'in B'si ← b120'ın Y'si
        blok_B = 121
    else:
        if k + 1 not in B_MAP:
            continue
        B = B_MAP[k + 1]
        blok_B = k + 1
    A, X, Y = chart(k)
    Dk = B ^ Y
    coz, w = cozulebilir(Dk, 22)
    # RVA kapalı çevrim: A_{k+1} ⊕ B_{k+1} == TABAN_{k+1}
    A_next = chart(blok_B)[0]
    rva_uyum = (0x10000000 | (A_next ^ B)) == TABAN_MAP.get(blok_B, 0)
    sonuclar.append({'k': k, 'B_k+1': hex(B), 'Y_k': hex(Y), 'D_k': hex(Dk),
                     'rol22_cozulebilir': coz,
                     'w': hex(w) if coz else None,
                     'rva_cevrim_uyum': rva_uyum})
    print(f"b{k:>4d} {B:#010x} {Y:#010x} {Dk:#010x} "
          f"{'✓ w=' + hex(w) if coz else '✗ ÇÖZÜLEMEZ':>16s} "
          f"{'✓' if rva_uyum else '✗':>12s}")

tam = sum(1 for s in sonuclar if s['rol22_cozulebilir'])
rva_tam = sum(1 for s in sonuclar if s['rva_cevrim_uyum'])
print(f"\nrotasyon-farkı çözülebilirliği: {tam}/{len(sonuclar)} · "
      f"RVA çevrimi: {rva_tam}/{len(sonuclar)}")

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'kesif': 'Y_k = w_k ⊕ s_k (b121: w⊕~v == Y_b120) — çizelge Y hanesi '
             'B-köklerine bağlı',
    'formuller': [
        'Y_k = w_k ⊕ s_k',
        'u_k = ROL(w_k, 22)',
        'B_{k+1} = u_k ⊕ s_k = Y_k ⊕ D_k',
        'D_k = w_k ⊕ ROL(w_k, 22)  (rotasyon-farkı alt uzayı)',
        'RVA_{k+1} = A_{k+1} ⊕ B_{k+1} = (A_{k+1} ⊕ Y_k) ⊕ D_k',
    ],
    'dogrulama': sonuclar,
    'ozet': f'D_k geçerli rotasyon-farkı: {tam}/{len(sonuclar)} · '
            f'RVA çevrim: {rva_tam}/{len(sonuclar)}',
    'anlam': "B'nin 32-bit entropisi rotasyon-farkı alt uzayına daraldı; "
             'çizelge A⊕Y birleşimi + tek bilinmeyen D_k ile tüm zincir '
             'tabanları türetilebilir — D_k üretimi (w kökü) boru '
             'simülasyonuyla V437 hedefi',
}, open(f'{W}/v436_2b_y_kopru.json', 'w'), indent=1, ensure_ascii=False)
print(f'→ v436_2b_y_kopru.json ({time.time()-t0:.0f} sn)')
