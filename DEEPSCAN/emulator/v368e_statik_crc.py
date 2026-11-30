#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V368e — STATIK CRC ANAHTARI + VM TABLO ŞİFRE ÇÖZME:
  1) CRC32 tablosunu dosyadan çıkar (RVA 0x75D7E0, .retard1 içinde)
  2) Loader'ın CRC döngüsünü Python'da çoğalt (aralık: ilk/son kaynak adresleri)
  3) Elde edilen anahtarla .retard0 kuyruk tablosunu çözmeyi dene
     (XOR/rolling denemeleri → geçerli .retard0 işaretçileri aranır)
"""
import struct, sys

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
BASE = 0x10000000
data = open(DLL, 'rb').read()

def rva2off(rva):
    # .retard1: VA 0x550000 RA 0x400 RSZ 0x6b0400
    if 0x550000 <= rva < 0x550000 + 0x6b0400:
        return 0x400 + (rva - 0x550000)
    return None

# 1) CRC tablosu
CRC_TABLE_RVA = 0x75D7E0
off = rva2off(CRC_TABLE_RVA)
crc_table = struct.unpack('<256I', data[off:off+1024])
print(f"CRC tablosu @RVA 0x{CRC_TABLE_RVA:x}: ilk 4 = {[hex(x) for x in crc_table[:4]]}")

# standart CRC32 tablosuyla karşılaştır (polinom 0xEDB88320)
std = []
c = 0
for n in range(256):
    c = n
    for _ in range(8):
        c = (c >> 1) ^ (0xEDB88320 if c & 1 else 0)
    std.append(c)
print(f"Standart CRC32 tablosu mu? {'EVET' if list(crc_table) == std else 'HAYIR — özel tablo!'}")
if crc_table != tuple(std):
    # ters polinom dene
    std2 = []
    for n in range(256):
        c = n
        for _ in range(8):
            c = (c >> 1) ^ (0x82F63B78 if c & 1 else 0)  # CRC32C
        std2.append(c)
    print(f"CRC32C (Castagnoli) mi? {'EVET' if list(crc_table) == std2 else 'HAYIR'}")

# 2) CRC hesabı: izlenen döngü:
#    esi = byte[eax]; esi ^= ecx; esi &= 0xff; esi = table[esi]; ecx = (ecx>>8) ^ esi
def crc_range(start_rva, end_rva, init=0):
    ecx = init
    for rva in range(start_rva, end_rva):
        o = rva2off(rva)
        b = data[o]
        esi = (b ^ ecx) & 0xFF
        esi = crc_table[esi]
        ecx = ((ecx >> 8) ^ esi) & 0xFFFFFFFF
    return ecx

# izlenen aralık: ilk src 0x5D9984, son src 0xBBA123 (kapanış hariç)
START, END = 0x5D9984, 0xBBA124
print(f"\nCRC aralığı: RVA 0x{START:x} - 0x{END:x} ({END-START:,} bayt)")
# tam aralık uzun sürer (5.7MB Python'da ~30-60s) — hızlı numpy yok, saf python optimizasyonu
import time
t0 = time.time()
key = crc_range(START, END, 0)
print(f"Hesaplanan CRC/anahtar (init=0): 0x{key:08x} ({time.time()-t0:.0f}s)")
# init denemeleri: 0xFFFFFFFF (standart CRC init)
key2 = crc_range(START, END, 0xFFFFFFFF)
print(f"Hesaplanan CRC/anahtar (init=0xFFFFFFFF): 0x{key2:08x}")

# 3) VM tablo şifre çözme denemeleri
# .retard0 kuyruğu: RVA 0x154000-0x550000; şifreli tablo ~ son kısmı
# Singularity'deki gibi kuyruk bölgesi — mobware'de tam yerini bulalım:
# şifreli görünüm = işaretçi oranı düşük bölge
VM_START, VM_END = 0x154000, 0x550000
# .retard0 için rva2off farklı: RSZ=0 (sanal!) — dosyada YOK!
# → UNPACKED dll'den oku (statik çözülmüş .retard0)
unp = open('/home/z/my-project/download/metin2-mobware-v3.UNPACKED.dll','rb').read()
# UNPACKED'te .retard0: RA'yı bul (bölüm tablosundan)
e_lfanew = struct.unpack_from('<I', unp, 0x3c)[0]
nsec = struct.unpack_from('<H', unp, e_lfanew+6)[0]
opt_size = struct.unpack_from('<H', unp, e_lfanew+20)[0]
secs = {}
for i in range(nsec):
    so = e_lfanew+24+opt_size+i*40
    name = unp[so:so+8].rstrip(b'\0').decode('latin1')
    vsz, va, rsz, ra = struct.unpack_from('<IIII', unp, so+8)
    secs[name] = (va, vsz, rsz, ra)
print(f"\nUNPACKED bölümler: {[(n, hex(v[0]), hex(v[2])) for n, v in secs.items()]}")
r_va, r_vsz, r_rsz, r_ra = secs['.retard0']
def vm_off(rva):
    return r_ra + (rva - r_va) if r_va <= rva < r_va + max(r_vsz, r_rsz) else None

# kuyruk tablo bölgesi analizi: işaretçi yoğunluğu (4KB pencere)
print("\n.retard0 işaretçi yoğunluk haritası (son 1MB, 16KB pencereler):")
W = 16384
best = []
for w in range(r_va + r_vsz - 0x100000, r_va + r_vsz - W, -W if False else W):
    o = vm_off(w)
    if o is None: continue
    n_ptr = 0
    for i in range(W//4):
        v = struct.unpack_from('<I', unp, o+i*4)[0]
        if BASE + r_va <= v < BASE + r_va + r_vsz:
            n_ptr += 1
    best.append((w, n_ptr))
    if len(best) > 62: break
for w, n in best[-20:]:
    print(f"   RVA 0x{w:x}: {n} iç-işaretçi / {W//4}")

# şifre çözme denemeleri: kuyruğun şifreli bölgesi (işaretçisiz geniş alan)
# dönüşümler: T[i] ^ key, T[i] ^ (key+i), T[i] - key, T[i] + key, ror/xor...
def try_transform(name, fn, region_rva, region_len=0x1000):
    o = vm_off(region_rva)
    if o is None: return
    valid = 0
    total = region_len // 4
    for i in range(total):
        v = struct.unpack_from('<I', unp, o+i*4)[0]
        t = fn(v, i) & 0xFFFFFFFF
        if BASE + r_va <= t < BASE + r_va + r_vsz:
            valid += 1
    ratio = valid / total * 100
    if ratio > 5:
        print(f"   ✓✓ {name}: %{ratio:.0f} geçerli işaretçi!")
    return ratio

print(f"\nŞifre çözme denemeleri (anahtar 0x{key:08x} ve 0x{key2:08x}):")
# denenecek bölge: kuyruğun ortası (işaretçisiz şifreli alan)
test_rva = r_va + r_vsz - 0x80000  # son 512KB içinde
for kname, k in [('crc0', key), ('crcF', key2)]:
    for tname, fn in [
        ('XOR-key', lambda v, i: v ^ k),
        ('XOR-key+i', lambda v, i: v ^ ((k + i) & 0xFFFFFFFF)),
        ('XOR-key*4+i', lambda v, i: v ^ ((k + i*4) & 0xFFFFFFFF)),
        ('ADD-key', lambda v, i: v + k),
        ('SUB-key', lambda v, i: v - k),
        ('XOR-rol(key,i&31)', lambda v, i: v ^ ((k << (i & 31) | k >> (32 - (i & 31))) if i & 31 else k)),
    ]:
        r = try_transform(f"{tname}[{kname}]", fn, test_rva)
print("   (düşük oranlılar gösterilmiyor)")
