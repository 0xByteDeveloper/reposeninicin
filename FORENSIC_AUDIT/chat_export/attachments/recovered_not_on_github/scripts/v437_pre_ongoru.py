#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V437-PRE: ÖNCÜL ÖNGÖRÜ DOSYASI — v437u1 izi analiz edilmeden ÖNCE (Y398).
V436'dan devralınan kanıtlanmış yapı:
  - b151 yürüyüş @108.657.265 · taban 0x10718f48 · gövde 9.669 · zincir +0
  - b152 B'si ÜRETTİ (v436u1 @108.656.157): 0x22cae305
  - Y-köprüsü: B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)) — r=7 sabit
ÖNGÖRÜLER (v437u1 izi okunmadan):
  1) b151 komit @#108.811.944 (denklem: 108.657.265 + 16×9.669 + 5);
  2) b151 YASA: komit crc == crc(statik [0x10718f48, +9.669)) — şimdi
     hesaplanıyor;
  3) b152 yürüyüş-başı = #108.851.438 (zincir);
  4) b152 TABAN = 0x10000000 | (A_b152 ⊕ B_b152) = 0x2271c188 ⊕
     0x22cae305 → İKİNCİ koşu-öncesi taban öngörüsü;
  5) b152 A = 0x2271c188 · b153 A = 0x4c81c280 · b154 A = 0x403bed7b;
  6) w-b152 (Y-köprüsü kökü): w_b152 = B_b152 ⊕ Y_b151 ⊕ (w_b151 ⊕
     ROL(w_b151,7))... — hayır: w_b152 izden kanıtlanacak; öngörü
     b152 B-bileşeni üzerinden;
  7) ON BİRİNCİ tam-band çapası: v437u1 ⊇ v436u1 tamamı (7.750.000 satır).
"""
import hashlib
import json
import struct
import time

W = '/home/z/my-project/work/v393'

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


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def crc_aile(data):
    s = 0
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF


# ---- b151 YASA crc öngörüsü ----
B151_TABAN, B151_BOYUT = 0x10718f48, 9_669
b151_crc = crc_aile(oku(B151_TABAN, B151_BOYUT))
print(f'b151 statik crc öngörüsü: {b151_crc:#010x}')

# ---- b152 TABAN öngörüsü ----
A_B152 = 0x2271c188            # çizelge girdisi 0x10748617
B_B152 = 0x22cae305            # v436u1 izinden @108.656.157 (üretildi)
RVA_B152 = A_B152 ^ B_B152
TABAN_B152 = 0x10000000 | RVA_B152
print(f'b152 TABAN öngörüsü: A={A_B152:#010x} ⊕ B={B_B152:#010x} → '
      f'RVA={RVA_B152:#010x} → TABAN={TABAN_B152:#010x}')

TABLO_B120 = 0x1074848f
cizelge_ileri = {}
for blok in range(152, 160):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    cizelge_ileri[blok] = {'adres': hex(ad), 'A': f'0x{a:08x}',
                           'X': f'0x{x:08x}', 'Y': f'0x{y:08x}'}
    print(f"b{blok}: A={cizelge_ileri[blok]['A']} X={cizelge_ileri[blok]['X']} "
          f"Y={cizelge_ileri[blok]['Y']}")

SONUC = {
    'yazim_zamani': time.strftime('%Y-%m-%d %H:%M:%S'),
    'epok': time.time(),
    'disiplin': 'Y398 — v437u1 izi OKUNMADAN yazıldı',
    'ongoruler': {
        'b151_komit_insn': 108_657_265 + 16 * 9_669 + 5,
        'b151_yasa_crc': f'0x{b151_crc:08x}',
        'b151_taban': '0x10718f48', 'b151_boyut': 9_669,
        'b152_yuruyus_basi': 108_657_265 + 16 * 9_669 + 5 + 39_494,
        'b152_taban_ongoru': f'0x{TABAN_B152:08x}',
        'b152_taban_hesap': f'A(çizelge)={A_B152:#010x} ⊕ B(izden)={B_B152:#010x}',
        'b152_A': '0x2271c188',
        'b152_B_kaynak': 'v436u1 @108.656.157 (b151 yürüyüşü − 1.108)',
        'cizelge_ileri_b152_b159': cizelge_ileri,
        'y_kopru': 'B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)) — V436-2c/d kanıtı',
        'on_birinci_capa': 'v437u1 [101.0M,108.75M) ⊇ v436u1 tamamı — 7.750.000 satır',
        'butce_v437': 109_860_000,
        'butce_gerekce': 'Y385/Y395: b151 komiti 108.811.944 + zincir 39.494 + '
                         'b152 komiti en kötü (rekor 59.653): 109.805.891 + pay',
    },
    'kaynak_sha_dll': hashlib.sha256(D).hexdigest(),
}
json.dump(SONUC, open(f'{W}/v437_pre_ongoru.json', 'w'), indent=1)
print('→ v437_pre_ongoru.json (Y398 — koşu-öncesi, zaman damgalı)')
