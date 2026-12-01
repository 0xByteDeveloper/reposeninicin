#!/usr/bin/env python3
"""V378 Görev 1d: UNPACKED imaj eşleme doğrulaması.
SBOX @0x10572628 (MOB, K=0x6426319e) ve @0x1048c704 (SING, K=0x71847985)
üzerinden dosya↔bellek eşlemesini doğrula."""
import struct

WORK = '/home/z/my-project/work'

def crc32_tablo():
    tab = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ (0xEDB88320 if c & 1 else 0)
        tab.append(c)
    return tab

CRC = crc32_tablo()

def test_esleme(yol, base, sbox_rva, K, etiket):
    img = open(yol, 'rb').read()
    print(f"=== {etiket} ===")
    print(f"boyut: {len(img):,}")
    # 1) ham eşleme (off = rva - base)
    off = sbox_rva - base
    eslesen = 0
    for i in range(256):
        v = struct.unpack('<I', img[off + 4*i:off + 4*i + 4])[0]
        if v == (CRC[i] ^ K) & 0xFFFFFFFF:
            eslesen += 1
    print(f"ham eşleme (off=rva-base): {eslesen}/256 SBOX girdisi eşleşti")
    # 2) PE bölüm eşleme
    e_lfanew = struct.unpack('<I', img[0x3C:0x40])[0]
    nsec = struct.unpack('<H', img[e_lfanew+6:e_lfanew+8])[0]
    opt_size = struct.unpack('<H', img[e_lfanew+20:e_lfanew+22])[0]
    sec_off = e_lfanew + 24 + opt_size
    print(f"PE: e_lfanew=0x{e_lfanew:x}, {nsec} bölüm")
    bolumler = []
    for i in range(nsec):
        s = img[sec_off + 40*i:sec_off + 40*i + 40]
        ad = s[:8].rstrip(b'\0').decode(errors='replace')
        vsize, vaddr, rsize, raddr = struct.unpack('<IIII', s[8:24])
        bolumler.append((ad, vaddr, vsize, raddr, rsize))
        print(f"  {ad:10s} RVA=0x{vaddr:08x} VSize=0x{vsize:08x} RawOff=0x{raddr:08x} RawSz=0x{rsize:08x}")
    def rva2off(rva):
        for ad, vaddr, vsize, raddr, rsize in bolumler:
            if vaddr <= rva < vaddr + max(vsize, rsize):
                delta = rva - vaddr
                if delta < rsize:
                    return raddr + delta
        return None
    off2 = rva2off(sbox_rva)
    if off2 is not None:
        eslesen2 = 0
        for i in range(256):
            v = struct.unpack('<I', img[off2 + 4*i:off2 + 4*i + 4])[0]
            if v == (CRC[i] ^ K) & 0xFFFFFFFF:
                eslesen2 += 1
        print(f"PE bölüm eşlemesi: {eslesen2}/256 eşleşti (off=0x{off2:x})")
    else:
        print("PE bölüm eşlemesi: RVA bulunamadı")
    return bolumler

test_esleme(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 0x10000000, 0x10572628, 0x6426319e, 'MOB UNPACKED — SBOX 0x10572628, K=0x6426319e')
print()
test_esleme(f'{WORK}/binaries/Singularity_final.UNPACKED.dll', 0x10000000, 0x1048c704, 0x71847985, 'SING UNPACKED — SBOX 0x1048c704, K=0x71847985')
