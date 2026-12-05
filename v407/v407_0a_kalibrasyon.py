#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-0a: hızlı kalibrasyon — bilinen 3 dispatch sitesinin bağlamı + tablo içeriği.

Bilinenlar (V406): 0x10780a9c/EDX (iz1), 0x10b46d28/ECX (iz2), 0x1075d7e0/ECX (iz3).
Soru: (a) dispatch chunk'ının tam biçimi (bayt kodlaması); (b) tablo dword'ları
adres mi (hizalı, imaj içinde) yoksa rastgele anahtar-değer mi; (c) lookup sonrası
ESI'nin akıbeti (jmp/call/mutasyon).
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
pe = pefile.PE(YOL)
BASE = pe.OPTIONAL_HEADER.ImageBase
print(f"ImageBase=0x{BASE:x}  SizeImage=0x{pe.OPTIONAL_HEADER.SizeOfImage:x}")
SEC = []
for s in pe.sections:
    SEC.append((BASE + s.VirtualAddress, s.Misc_VirtualSize,
                s.Name.decode(errors='replace').rstrip('\x00'),
                s.PointerToRawData, s.SizeOfRawData,
                bool(s.Characteristics & 0x60000000)))  # exec|read
    print(f"  {SEC[-1][2]:10s} VA 0x{SEC[-1][0]:08x} vsz 0x{SEC[-1][1]:x} "
          f"raw 0x{SEC[-1][3]:x}+0x{SEC[-1][4]:x} exec={SEC[-1][5]}")


def va2off(va):
    for (b, vs, ad, ptr, rsz, ex) in SEC:
        if b <= va < b + max(vs, rsz):
            o = ptr + (va - b)
            if o < ptr + rsz:
                return o
    return None


def oku(va, n):
    o = va2off(va)
    return pe.__data__[o:o + n] if o is not None else None


md = Cs(CS_ARCH_X86, CS_MODE_32)

# --- 3 bilinen tablonun içeriği ---
import struct
for tbl in (0x10780a9c, 0x10b46d28, 0x1075d7e0):
    d = oku(tbl, 1024)
    if d is None:
        print(f"0x{tbl:08x}: EŞLENMEDİ")
        continue
    vals = struct.unpack('<256I', d)
    uniq = len(set(vals))
    hizali = sum(1 for v in vals if v & 3 == 0)
    imajda = sum(1 for v in vals if 0x10001000 <= v < 0x10c03000)
    ex_bolge = sum(1 for v in vals
                   if any(b <= v < b + vs for (b, vs, ad, p, r, e) in SEC if e))
    print(f"\nTABLO 0x{tbl:08x}: uniq={uniq}/256  hizali(&3==0)={hizali}  "
          f"imajda={imajda}  exec-bölgede={ex_bolge}")
    print(f"  ilk 8: {[hex(v) for v in vals[:8]]}")
    print(f"  min=0x{min(vals):08x} max=0x{max(vals):08x}")

# --- dispatch chunk bağlamları: iz1/iz2/iz3'ün YERİ değil, KULLANAN chunk'lar ---
# iz3 kullanıcısı biliniyor: EIP 0x10721d6d. iz1/iz2 kullanıcılarını V405/V404
# kayıtlarından değil, desenden bulacağız (tam tarama Görev 1'de). Burada sadece
# bilinen yorumlayıcı fetch'ini göster: 0x10721d6d'den 32 bayt önce/sonra.
for eip in (0x10721d6d,):
    print(f"\n--- EIP 0x{eip:08x} bağlamı (48 önce / 32 sonra) ---")
    bas = eip - 48
    d = oku(bas, 80)
    for ins in md.disasm(d, bas):
        isaret = ' <<<<' if ins.address == eip else ''
        print(f"  0x{ins.address:08x}: {ins.mnemonic:8s} {ins.op_str}{isaret}")
        if ins.address > eip + 24:
            break
