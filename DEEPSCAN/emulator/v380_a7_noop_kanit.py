#!/usr/bin/env python3
"""V380 Analiz A7: NO-OP BAYT ADIMI KANITI.
Hipotez: W_b'siz görünen ziyaretlerde bayt adımı ÇALIŞIYOR ama boru çıkışı cl=0
(zehir baytı c0 = bl ^ 0xFE) → bl ^= 0 → EBX değişmez → keylog kaydetmez.
Kanıt: kayıt anındaki görüntü baytını ve önceki EBX'in bl'sini karşılaştır.
Ayrıca: 1-yazarlı handler'ların (dword-only şekiller) ring kodunu doğrula.
"""
import re, json, struct
from collections import Counter

WORK = '/home/z/my-project/work'
BASE = 0x10000000

img = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
e = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e+6:e+8])[0]; opts = struct.unpack('<H', img[e+20:e+22])[0]
so = e + 24 + opts
bol = []
for i in range(nsec):
    s = img[so+40*i:so+40*i+40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24]); bol.append((va, vs, ra, rs))
def byte_oku(adres):
    rva = adres - BASE
    for va, vs, ra, rs in bol:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if d < rs: return img[ra+d]
    return None
def dword_oku(adres):
    rva = adres - BASE
    for va, vs, ra, rs in bol:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if d + 4 <= rs: return struct.unpack('<I', img[ra+d:ra+d+4])[0]
    return None

kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))

# 0x107800ac'nin W_b'siz ziyareti: W_d @ #128,057,326, ESI=0x10615f6c (dword-sonrası)
# Önceki EBX (W_b anında) = önceki keylog kaydının yeniEBX değeri
idx = next(i for i, r in enumerate(kl) if r[0] == 128057326)
onceki = kl[idx-1]
print(f"önceki kayıt: #{onceki[0]:,} yazar={onceki[1]:#x} yeniEBX={onceki[2]:#x}")
ebx_wb_aninda = onceki[2]   # W_b anında EBX (önceki W_d'den beri değişmedi... doğrulanacak)
bl = ebx_wb_anindi = ebx_wb_aninda & 0xFF

# bayt adımı: ESI önce 0x10615f71 → sub esi,1 → 0x10615f70, movzx ecx,[esi]
esi_byte = 0x10615f6c + 4 + 1   # dword-öncesi + 1 (bayt adımı geriye doğru)
c0 = byte_oku(esi_byte)
beklenen = bl ^ 0xFE
print(f"\nbayt okunan adres: {esi_byte:#x}, görüntü baytı c0 = {c0:#04x}")
print(f"bl (W_b anında) = {bl:#04x}, bl ^ 0xFE = {beklenen:#04x}")
print(f"EŞLEŞME: {c0 == beklenen}  ← no-op kanıtı (cl=0 → bl değişmez)")

# karşılaştırma: W_b'li ziyaret #128,056,391 (ESI_wb=0x10615fd1 → bayt [0x10615fd1])
idx2 = next(i for i, r in enumerate(kl) if r[0] == 128056391)
onceki2 = kl[idx2-1]
bl2 = onceki2[2] & 0xFF
c0b = byte_oku(0x10615fd1)
print(f"\nW_b'Lİ ziyaret kontrol: bayt[0x10615fd1]={c0b:#04x}, bl={bl2:#04x}, bl^0xFE={bl2^0xFE:#04x}, eşleşme={c0b == (bl2^0xFE)} (False olmalı — no-op DEĞİL)")

# ---- genelleme: TÜM W_b kayıplarını sistematik doğrula ----
# ziyaretleri kur, 2-yazarlı handler'ların 1-yazarlı ziyaretlerindeki no-op'ları kontrol et
def faz(r):
    n, eip, ebx, esi, ebp = r
    if 128_056_200 <= n <= 128_067_000 and 0x10615b00 <= esi <= 0x10616000:
        return 'slot'
    if n > 128_067_000: return 'son'
    return 'bytecode'

ziyaretler = []
for r in kl:
    n, eip, ebx, esi, ebp = r
    if ziyaretler and ziyaretler[-1][0] == ebp and n - ziyaretler[-1][2][-1][2] < 200:
        ziyaretler[-1][2].append((eip, esi, n, ebx))
    else:
        ziyaretler.append((ebp, faz(r), [(eip, esi, n, ebx)]))

# çift-yazarlı handler'ları bul (W_b sitesi + W_d sitesi çifti)
h_cift = {}
for ebp, f, wr in ziyaretler:
    if len(wr) == 2:
        h_cift[ebp] = (wr[0][0], wr[1][0])  # (W_b site, W_d site)

noop_kontrol = []
for ebp, f, wr in ziyaretler:
    if ebp in h_cift and len(wr) == 1:
        # bu ziyaret W_b'yi kaybetti — no-op olmalı
        esi_wd = wr[0][1]
        # slot fazı: bayt adımı ESI_wd+4+1'de okundu (pre-dec -1 sonra -4)
        # bytecode fazı: post-inc: bayt ESI_wd-4-1'de okundu (+1 sonra +4)
        if f == 'slot':
            esi_byte = esi_wd + 5
        else:
            esi_byte = esi_wd - 5
        c0 = byte_oku(esi_byte)
        ebx_onceki = wr[0][3]  # W_d kaydındaki yeniEBX — W_b anındaki EBX değil ama...
        noop_kontrol.append((ebp, f, esi_byte, c0, esi_wd))

print(f"\nçift-yazarlı handler: {len(h_cift)}, kayıp-W_b'li ziyaret: {len(noop_kontrol)}")
# c0 değerlerini bl^0xFE ile karşılaştırmak için W_b anındaki bl gerekli —
# W_b anındaki EBX = bu ziyaretten önceki SON keylog yeniEBX (no-op olduğu için aynı)
sonuc = []
for k, (ebp, f, esi_byte, c0, esi_wd) in enumerate(noop_kontrol):
    # ziyaretin keylog içindeki konumunu bul
    pass
# daha doğrusu: her kayıp-W_b ziyaretinde, önceki kaydın yeniEBX'i = W_b anındaki EBX
idx_by_insn = {r[0]: i for i, r in enumerate(kl)}
noop_ok, noop_toplam = 0, 0
for ebp, f, wr in ziyaretler:
    if ebp in h_cift and len(wr) == 1:
        i = idx_by_insn[wr[0][2]]
        onceki = kl[i-1]
        bl = onceki[2] & 0xFF
        esi_wd = wr[0][1]
        esi_byte = esi_wd + 5 if f == 'slot' else esi_wd - 5
        c0 = byte_oku(esi_byte)
        noop_toplam += 1
        if c0 is not None and c0 == (bl ^ 0xFE):
            noop_ok += 1
        else:
            print(f"  UYUŞMAZLIK: handler {ebp:#x} faz={f} #{wr[0][2]:,} c0={c0 if c0 is None else hex(c0)} bl={bl:#04x} beklenen={(bl^0xFE):#04x} esi_byte={esi_byte:#x}")
print(f"no-op doğrulama: {noop_ok}/{noop_toplam} (zehir baytı == bl^0xFE)")
