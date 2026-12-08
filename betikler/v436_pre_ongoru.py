#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V436-PRE: ÖNCÜL ÖNGÖRÜ DOSYASI — v436u1 izi analiz edilmeden ÖNCE (Y398).
V435'ten devralınan kanıtlanmış yapı:
  - b147 yürüyüş @106,749,045 · taban 0x1070a63f · gövde 59.653 (YENİ REKOR)
    · zincir +0 · B=0x050e3a87 (üretildi @106,614,390)
  - b148 B'si ÜRETTİ @106,747,937 = 0x69dbb4e0 (b147 yürüyüşü − 1.108)
  - A-çizelge: b148 = 0x69b686bc · b149 = 0x82154d49 · b150 = 0x415247ca...
ÖNGÖRÜLER (v436u1 izi okunmadan):
  1) b147 komit @#107.703.498 (denklem: 106.749.045 + 16×59.653 + 5);
  2) b147 YASA: komit crc == crc(statik [0x1070a63f, +59.653)) — şimdi
     hesaplanıp yazılıyor;
  3) b148 yürüyüş-başı = 107.703.498 + 39.494 = #107.742.992 (zincir);
  4) b148 TABAN = 0x10000000 | (A_b148 ⊕ B_b148) = İLK KEZ KOŞU-ÖNCESİ
     TABAN ÖNGÖRÜSÜ: 0x69b686bc ⊕ 0x69dbb4e0 → RVA · B kaynağı izden
     (v435u1 @106,747,937 — koşu-öncesi biliniyor);
  5) b148 A = 0x69b686bc (çizelge) · b149 A = 0x82154d49 · b150 A = 0x415247ca;
  6) b148 gövde hızı ~16 talimat/bayt civarı (denklem komit doğrulaması);
  7) ONUNCU tam-band çapası: v436u1 ⊇ v435u1 tamamı (5.930.000 satır).
Zaman damgası bu dosyanın kanıtıdır.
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


# ---- b147 YASA crc öngörüsü ----
B147_TABAN, B147_BOYUT = 0x1070a63f, 59_653
b147_crc = crc_aile(oku(B147_TABAN, B147_BOYUT))
print(f'b147 statik crc öngörüsü: {b147_crc:#010x}')

# ---- b148 TABAN öngörüsü (A⊕B kapalı çevrim) ----
A_B148 = 0x69b686bc          # çizelge girdisi 0x107485df
B_B148 = 0x69dbb4e0          # v435u1 izinden @106,747,937 (üretildi!)
RVA_B148 = A_B148 ^ B_B148
TABAN_B148 = 0x10000000 | RVA_B148
print(f'b148 TABAN öngörüsü: A={A_B148:#010x} ⊕ B={B_B148:#010x} → '
      f'RVA={RVA_B148:#010x} → TABAN={TABAN_B148:#010x}')

TABLO_B120 = 0x1074848f
cizelge_ileri = {}
for blok in range(148, 156):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    cizelge_ileri[blok] = {'adres': hex(ad), 'A': f'0x{a:08x}',
                           'X': f'0x{x:08x}', 'Y': f'0x{y:08x}'}
    print(f"b{blok}: A={cizelge_ileri[blok]['A']} X={cizelge_ileri[blok]['X']} "
          f"Y={cizelge_ileri[blok]['Y']}")

SONUC = {
    'yazim_zamani': time.strftime('%Y-%m-%d %H:%M:%S'),
    'epok': time.time(),
    'disiplin': 'Y398 — v436u1 izi OKUNMADAN yazıldı (zaman damgası kanıt)',
    'ongoruler': {
        'b147_komit_insn': 106_749_045 + 16 * 59_653 + 5,
        'b147_yasa_crc': f'0x{b147_crc:08x}',
        'b147_taban': '0x1070a63f', 'b147_boyut': 59_653,
        'b148_yuruyus_basi': 106_749_045 + 16 * 59_653 + 5 + 39_494,
        'b148_taban_ongoru': f'0x{TABAN_B148:08x}',
        'b148_taban_hesap': f'A(çizelge)={A_B148:#010x} ⊕ B(izden-üretildi)={B_B148:#010x}',
        'b148_A': '0x69b686bc',
        'b148_B_kaynak': 'v435u1 @106,747,937 (b147 yürüyüşü − 1.108)',
        'cizelge_ileri_b148_b155': cizelge_ileri,
        'b_formul': 'B = ~(P&Q) = XNOR(u,v) — V435-2a; üst birleştirme %100',
        'onuncu_capa': 'v436u1 [101.0M,106.93M) ⊇ v435u1 tamamı — 5.930.000 satır',
        'butce_v436': 108_750_000,
        'butce_gerekce': 'Y385/Y395: b147 komiti 107.703.498 + zincir 39.494 + '
                         'b148 komiti en kötü (rekor 59.653): 108.697.445 + pay',
    },
    'kaynak_sha_dll': hashlib.sha256(D).hexdigest(),
}
json.dump(SONUC, open(f'{W}/v436_pre_ongoru.json', 'w'), indent=1)
print('→ v436_pre_ongoru.json (Y398 — koşu-öncesi, zaman damgalı)')
