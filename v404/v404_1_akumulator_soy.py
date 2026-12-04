#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V404-1: TOHUM-SOYUNUN DERİN HOP-TAKİBİ — çatlak aday bayt evreni.

V403 bulgusu: tohum 0x10615fe0 = [0x106d4d51] + akümülatör(0xc69fde07).
Akümülatör = pipe([0x10b88142] ⊕ EBX_yürüyüş) — girdiler:
  (a) [0x106d4d51] = 0x49c181d9  (imaj, dosya-birebir)
  (b) [0x10b88142] = 0x16028663  (imaj, dosya-birebir)
  (c) EBX @#128,055,032 = 0xef49c3d6 (yürüyüş anahtarı — SOYUNU İZLE)

Bu script (c)'nin soyunu geriye doğru izler: her EBX değişiminin yazıcısını,
kaynağını (imaj okuması mı, dönüşüm mü) sınıflandırır → tohum-girdi bayt
evreni (çatlak adayları) tam listelenir.
"""
import json
import struct

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

kl = json.load(open(f'{WORK}/v378/v403a_keylog.json'))
rr = json.load(open(f'{WORK}/v378/v403a_regring.json'))
img2 = json.load(open(f'{WORK}/v378/v403a_img2_okuma.json'))
# img2: (insn, addr(hex), size, value, eip(hex)) — value kanalı boş (-1)
IMG2 = {}
for r in img2:
    IMG2.setdefault(r[0], []).append(int(r[1], 16))

# REGRING: (insn, eip(hex), mnemonic+ops, [EAX,ECX,EDX,EBX?,ESI?,EDI?...])
# format kontrol
print("REGRING kayıt örneği:", rr[0])
M = {r[0]: r for r in rr}
kl_idx = {r[0]: i for i, r in enumerate(kl)}

# ---- 1) EBX=0xef49c3d6'nın doğuşu: keylog'da geriye iz ----
HEDEF_EBX = 0xef49c3d6
BASLANGIC = 128_055_032
print(f"\n=== 1) EBX=0x{HEDEF_EBX:08x} soyu (#{BASLANGIC:,}'den geriye) ===")
# keylog kayıtları: (insn, yazar, EBX, ESI, EBP)
i0 = None
for i in range(len(kl) - 1, -1, -1):
    if kl[i][0] <= BASLANGIC:
        i0 = i
        break
# geriye doğru en fazla 60 EBX değişimi
soy = []
i = i0
while i >= 0 and len(soy) < 60:
    r = kl[i]
    soy.append(r)
    i -= 1
soy.reverse()
print(f"#{BASLANGIC:,}'den geriye {len(soy)} EBX değişimi:")
for r in soy:
    n, yazar, ebx, esi, ebp = r[0], r[1], r[2], r[3], r[4]
    # bu talimatta imaj okuması var mı?
    img_oku = IMG2.get(n, IMG2.get(n + 1, []))
    isaret = '  ← İMAJ OKUMASI' if img_oku else ''
    print(f"  #{n:>11,}  EBX←0x{ebx:08x}  yazar 0x{yazar:08x}  ESI=0x{esi:08x}"
          f"  EBP=0x{ebp:08x}{isaret}")

# ---- 2) soydaki İMAJ OKUMALARI (çatlak aday baytlar) ----
print(f"\n=== 2) SOY PENCERESİNDEKİ İMAJ OKUMALARI (çatlak adayları) ===")
lo, hi = soy[0][0], soy[-1][0]
adaylar = {}
for r in img2:
    if lo <= r[0] <= hi + 1:
        a = int(r[1], 16)
        adaylar.setdefault(a, []).append(r[0])
print(f"pencere #{lo:,}-#{hi:,}: {len(adaylar)} tekil imaj adresi")
for a, ns in sorted(adaylar.items()):
    print(f"  [0x{a:08x}]  {len(ns)} okuma  ilk #{ns[0]:,}")

# ---- 3) dosya-birebirlik kontrolü ----
print(f"\n=== 3) DOSYA-BİREBİRLİK (adayların statik değerleri) ===")
PACKED = open(f'{WORK}/binaries/metin2-mobware-v3.dll', 'rb').read()
BASE = 0x10000000


def rva2off(rva):
    if 0x550000 <= rva < 0x550000 + 0x6b0400:
        return 0x400 + (rva - 0x550000)
    return None


# bilinen iki girdi + soy adresleri
for va, ad in ((0x106d4d51, 'tohum-girdi'), (0x10b88142, 'akümülatör-girdi')):
    off = rva2off(va - BASE)
    v = struct.unpack_from('<I', PACKED, off)[0]
    print(f"  [0x{va:08x}] ({ad}): dosya=0x{v:08x}")

# ---- 4) tohum duyarlılık cetveli: [0x106d4d51] Δ → tohum Δ ----
print(f"\n=== 4) TOHUM KAYMA CETVELİ (PATCH [0x106d4d51]) ===")
ACC = 0xc69fde07
DOGAL = 0x49c181d9
for delta in (-0x10, -8, -4, 4, 8, 0x10):
    yeni = (DOGAL + delta) & M32
    tohum = (yeni + ACC) & M32
    print(f"  Δ={delta:+5d}: [0x106d4d51]=0x{yeni:08x} → tohum 0x{tohum:08x} "
          f"(ilk akış okuması [0x{(tohom - 4):08x}])" if False else
          f"  Δ={delta:+5d}: [0x106d4d51]=0x{yeni:08x} → tohum 0x{tohum:08x} "
          f"(ilk akış okuması [0x{(tohum - 4) & M32:08x}])")

# ---- 5) akümülatör girdisi yaması alternatifi ----
print(f"\n=== 5) AKÜMÜLATÖR-GİRDİ [0x10b88142] YAMA CETVELİ ===")
# acc = not(neg(rol1((w ⊕ EBX) + 0x50bc5051)) - 0x329031fc); EBX=0xef49c3d6
EBX_W = 0xef49c3d6


def acc_hesapla(w):
    x = (w ^ EBX_W)
    x = (x + 0x50bc5051) & M32
    x = ((x << 1) | (x >> 31)) & M32      # rol1
    x = (-x) & M32                         # neg
    x = (x - 0x329031fc) & M32             # sub
    return (~x) & M32                      # not


w_dogal = 0x16028663
print(f"  doğrulama: acc(0x{w_dogal:08x}) = 0x{acc_hesapla(w_dogal):08x} (beklenen 0x{ACC:08x})")
for delta in (-0x10, -8, -4, 4, 8, 0x10):
    w_yeni = (w_dogal + delta) & M32
    acc_yeni = acc_hesapla(w_yeni)
    tohum = (DOGAL + acc_yeni) & M32
    print(f"  Δ={delta:+5d}: [0x10b88142]=0x{w_yeni:08x} → acc=0x{acc_yeni:08x} "
          f"→ tohum 0x{tohum:08x} (ilk okuma [0x{(tohom if False else (tohum - 4)) & M32:08x}])")

# ---- 6) tohum-girdi adresleri hizasızlık analizi ----
print(f"\n=== 6) HİZASIZLIK ANALİZİ ===")
for va in (0x106d4d51, 0x10b88142):
    print(f"  0x{va:08x}: mod4={va & 3} — {'HİZASIZ' if va & 3 else 'hizalı'}")
