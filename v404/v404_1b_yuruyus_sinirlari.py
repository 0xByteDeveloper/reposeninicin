#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V404-1b: byte-yürüyüşünün SINIRLARI — digest bölgesi nerede başlar/biter?
ESI'nin 0x10b88xxx yürüyüşünün ilk ve son adımları + yürüyüş öncesi bağlam.
Ayrıca: 0x10b880aa bölgesi hangi yapı? (retard1 içinde konumu, civar baytlar)
"""
import json

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

kl = json.load(open(f'{WORK}/v378/v403a_keylog.json'))
img2 = json.load(open(f'{WORK}/v378/v403a_img2_okuma.json'))
IMG2 = {}
for r in img2:
    IMG2.setdefault(r[0], []).append((int(r[1], 16), r[2]))

# 1) ESI 0x10b88xxx bölgesinde NE ZAMAN ilk kez görünüyor? (geriye doğru tarama)
print("=== 1) 0x10b88xxx ESI yürüyüşünün başlangıcı ===")
ilk_idx = None
for i, r in enumerate(kl):
    if r[0] > 128_055_040:
        break
    if 0x10b88000 <= r[3] < 0x10b89000:
        if ilk_idx is None:
            ilk_idx = i
# geriye doğru bölge DIŞINA çıkan ilk kaydı bul (yürüyüşün gerçek başı)
bas = ilk_idx
while bas > 0 and 0x10b88000 <= kl[bas - 1][3] < 0x10b89000:
    bas -= 1
print(f"bölge yürüyüşü keylog kayıt #{bas} (insn #{kl[bas][0]:,})")
for r in kl[max(0, bas - 8):bas + 6]:
    n, yazar, ebx, esi, ebp = r
    print(f"  #{n:>11,}  EBX←0x{ebx:08x}  yazar 0x{yazar:08x}  ESI=0x{esi:08x}  EBP=0x{ebp:08x}")

# 2) ESI'nin bölge içindeki İLK ve SON değeri + tam adres listesi
bolge = [r for r in kl if 0x10b88000 <= r[3] < 0x10b89000 and r[0] <= 128_055_040]
print(f"\n=== 2) bölge kayıtları: {len(bolge)} — ESI aralığı "
      f"[0x{min(r[3] for r in bolge):08x}, 0x{max(r[3] for r in bolge):08x}] ===")
# yürüyüşün adres SIRASI (artan mı?)
adlar = [r[3] for r in bolge]
artan = all(adlar[i] < adlar[i+1] for i in range(len(adlar)-1))
print(f"  adres sırası monoton-artan: {artan}")
print(f"  ilk 5 ESI: {[hex(a) for a in adlar[:5]]}")
print(f"  son 5 ESI: {[hex(a) for a in adlar[-5:]]}")
# adım dağılımı
from collections import Counter
adimlar = Counter(adlar[i+1] - adlar[i] for i in range(len(adlar)-1))
print(f"  adım dağılımı: {dict(adimlar)}")

# 3) digest bölgesi boyutu ve içerik (dosyadan)
import struct
PACKED = open(f'{WORK}/binaries/metin2-mobware-v3.dll', 'rb').read()
BASE = 0x10000000
def rva2off(rva):
    if 0x550000 <= rva < 0x550000 + 0x6b0400:
        return 0x400 + (rva - 0x550000)
    return None
lo_va, hi_va = min(adlar), max(adlar) + 1
off_lo, off_hi = rva2off(lo_va - BASE), rva2off(hi_va - BASE)
print(f"\n=== 3) DİGEST BÖLGESİ [0x{lo_va:08x}, 0x{hi_va:08x}) — {hi_va-lo_va} bayt ===")
print('  ', PACKED[off_lo:off_hi].hex())

# 4) yürüyüşten ÖNCEKI ESI (digest'ten önce ne okunuyordu?)
print(f"\n=== 4) digest öncesi son 12 keylog kaydı ===")
for r in kl[max(0, bas - 12):bas]:
    n, yazar, ebx, esi, ebp = r
    print(f"  #{n:>11,}  EBX←0x{ebx:08x}  yazar 0x{yazar:08x}  ESI=0x{esi:08x}  EBP=0x{ebp:08x}")

# 5) digest sonrası: akümülatör → tohum zinciri (özet)
print(f"\n=== 5) tohum zinciri özeti ===")
for r in kl:
    if 128_055_021 <= r[0] <= 128_056_250:
        n, yazar, ebx, esi, ebp = r
        if n in (128_055_021, 128_055_032, 128_055_044) or r[2] in (0xc69fde07, 0x10615fe0):
            print(f"  #{n:>11,}  EBX←0x{ebx:08x}  yazar 0x{yazar:08x}  ESI=0x{esi:08x}")

# 6) EBP yürüyüşü de 0x10b88xxx'te mi? (ikinci imleç)
ebp_bolge = [r for r in kl if 0x10b88000 <= r[4] < 0x10b89000 and r[0] <= 128_055_040]
print(f"\n=== 6) EBP 0x10b88xxx bölgesinde: {len(ebp_bolge)} kayıt ===")

# 7) 0x10b880aa'dan önceki imaj okumaları (digest girdi evreninin tam sınırı)
print(f"\n=== 7) digest bölgesi CIVARINDAKİ erken okumalar ===")
# bölgeden önceki 3K talimatta hangi imaj adresleri okundu?
pencere = [r for r in img2 if kl[bas][0] - 3000 <= r[0] < kl[bas][0]]
from collections import Counter as C2
sayfa = C2(int(r[1], 16) >> 12 for r in pencere)
print(f"  digest-başı öncesi 3K talimat: {len(pencere)} okuma, sayfalar: "
      f"{ {hex(k): v for k, v in sorted(sayfa.items())[:8]} }")
