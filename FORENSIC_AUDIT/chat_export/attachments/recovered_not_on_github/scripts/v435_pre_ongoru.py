#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-PRE: ÖNCÜL ÖNGÖRÜ DOSYASI — v435u1 izi analiz edilmeden ÖNCE (Y398).
Bu dosya v435u1 koşusu tamamlanmadan, izin hiçbir satırı okunmadan yazılır.
Öngörüler:
  1) b141 komit @#106.154.648 (denklem: 105.648.659 + 16×31.624 + 5) —
     gövde 31.624 biliniyor (V434-1D zincir 27/27);
  2) b141 YASA: komit crc == crc(statik imge [0x106f6d8e, +31.624));
  3) b142 yürüyüş-başı = b141 komiti + 39.494 (zincir) → #106.194.142;
  4) b142 A-çizelge ÖNCÜL: A = 0x691453f8 (girdi 0x10748597);
     b143 A = 0xed97ccd1 · b144 A = 0xc87ab239 · b145 A = 0x6d3d0c7d;
  5) B-üretim kapalı formu (V435-2a keşfi, koşu-öncesi): B = ~(P&Q)
     (0x1055ec77-91: mov eax,[ebp]/mov ecx,[ebp+4]/not/not/or/mov [ebp+4],eax)
     — yeni bantların B'leri de bu formülle üretilecek (mekanizma öngörüsü);
  6) b142+ çizelge tüketim sırası: Y(+8) → X(+4) → A(+0) — üç hane de
     okunacak (V435-2a/H keşfi);
  7) DOKUZUNCU tam-band çapası: v435u1 izi [101.0M, 106.12M) bandında
     v434u1 izinin TAMAMI (5.120.000 satır) birebir örtüşecek.
Zaman damgası: bu dosyanın mtime'ı kanıttır.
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


# b141 statik crc (gövde biliniyor — YASA öngörüsü)
B141_TABAN, B141_BOYUT = 0x106f6d8e, 31_624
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


b141_crc = crc_aile(oku(B141_TABAN, B141_BOYUT))
print(f'b141 statik crc öngörüsü: {b141_crc:#010x}')

TABLO_B120 = 0x1074848f
cizelge_ileri = {}
for blok in range(142, 149):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    cizelge_ileri[blok] = {'adres': hex(ad), 'A': f'0x{a:08x}',
                           'X': f'0x{x:08x}', 'Y': f'0x{y:08x}'}
    print(f"b{blok}: A={cizelge_ileri[blok]['A']} X={cizelge_ileri[blok]['X']} "
          f"Y={cizelge_ileri[blok]['Y']}")

SONUC = {
    'yazim_zamani': time.strftime('%Y-%m-%d %H:%M:%S'),
    'epok': time.time(),
    'disiplin': 'Y398 — v435u1 izi OKUNMADAN yazıldı (zaman damgası kanıt)',
    'ongoruler': {
        'b141_komit_insn': 106_154_648,
        'b141_komit_denklem': 'yürüyüş 105.648.659 + 16×31.624 + 5',
        'b141_yasa_crc': f'0x{b141_crc:08x}',
        'b141_yasa_not': 'komit crc == bu değer (statik imge; b138-alan sınırı dışı)',
        'b142_yuruyus_basi': 106_154_648 + 39_494,
        'b142_A': '0x691453f8',
        'b142_A_girdi': '0x10748597',
        'cizelge_ileri_b142_b148': cizelge_ileri,
        'b_kapali_form': 'B = ~(P & Q) · P=[EBP] Q=[EBP+4] @0x1055ec77-91',
        'b_kapali_kok': 'özyinelemeli OR-birleştirme ağacı — Q = ~(u&v) @0x1073ed7c-83; '
                        'yapraklar: boru çıktıları (VM-veri 0x106f10xx fetch) + '
                        'çizelge X/Y (tüketim sırası Y(+8)→X(+4)→A(+0))',
        'dokuzuncu_capa': 'v435u1 [101.0M,106.12M) ⊇ v434u1 tamamı — 5.120.000 satır birebir',
    },
    'kaynak_sha_dll': hashlib.sha256(D).hexdigest(),
}
json.dump(SONUC, open(f'{W}/v435_pre_ongoru.json', 'w'), indent=1)
print('→ v435_pre_ongoru.json (Y398 — koşu-öncesi, zaman damgalı)')
