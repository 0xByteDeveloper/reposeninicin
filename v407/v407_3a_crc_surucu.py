#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-3a (Görev 3 statik): CRC SÜRÜCÜSÜ — 0x10721d6d döngüsüne kim giriyor?

Bilinen döngü (iz3, tablo 0x1075d7e0, anahtar ECX, imleç EAX):
  0x10721d6d: movzx esi,[eax]; xor esi,ecx; and esi,0xff; mov esi,[esi*4+TBL]
  → 0x105813c2: shr ecx,8; xor ecx,esi; inc eax; xor ecx,S0; dec edx
  → 0x106141d9: jne 0x10721d6d   [döngü]
    0x106141df: pop esi; not ecx; cmp eax,esi; mov [ebp],ecx;
                mov edx,[edi]; add edi,4; ...

Sürücü avı: döngü kafasına (0x10721d5b..0x10721d6d aralığına) atlayan tüm
E8/E9/rel8/rel32 talimatları bul + giriş chunk'ını çözümle:
  - bölge tanımlayıcısı (EDI tablosu) nerede?
  - sonuç slotu [EBP] nerede?
  - CRC sonucu neyle karşılaştırılıyor? (beklenen değer — dosyada mı?)
"""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
pe = pefile.PE(YOL)
BASE = pe.OPTIONAL_HEADER.ImageBase
SEC = [(BASE + s.VirtualAddress, s.Misc_VirtualSize,
        s.Name.decode(errors='replace').rstrip('\x00'),
        s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
VERI = pe.__data__


def va2off(va):
    for (b, vs, ad, ptr, rsz) in SEC:
        if b <= va < b + max(vs, rsz):
            o = ptr + (va - b)
            if o < ptr + rsz:
                return o, ad
    return None, None


def oku(va, n):
    o, _ = va2off(va)
    return VERI[o:o + n] if o is not None else None


def dis(va, n):
    d = oku(va, n)
    return list(md.disasm(d, va)) if d else []


HEDEF_LO, HEDEF_HI = 0x10721d5b, 0x10721d6e   # döngü kafası aralığı

# ---- 1) tüm rel32 jmp/call'lar (E9/E8) → hedef aralıkta mı? ----
bulunan = []
for (b, vs, ad, ptr, rsz) in SEC:
    if ad not in ('.retard0', '.retard1', '.text', '.rdata', '.data'):
        continue
    for i in range(ptr, ptr + rsz - 5):
        op = VERI[i]
        if op in (0xe9, 0xe8):
            rel = struct.unpack_from('<i', VERI, i + 1)[0]
            va_src = None
            for (b2, vs2, ad2, ptr2, rsz2) in SEC:
                if ptr2 <= i < ptr2 + rsz2:
                    va_src = b2 + (i - ptr2)
                    break
            hedef = va_src + 5 + rel
            if HEDEF_LO <= hedef <= HEDEF_HI:
                bulunan.append((va_src, ad, hedef, 'jmp' if op == 0xe9 else 'call'))
print(f"E9/E8 → döngü kafası [{HEDEF_LO:#x}..{HEDEF_HI:#x}]: {len(bulunan)}")
for (v, ad, h, t) in bulunan[:20]:
    print(f"  0x{v:08x} ({ad}) {t} → 0x{h:08x}")

# ---- 2) rel8 kısa atlamalar (EB, 7x) ----
kisa = []
for (b, vs, ad, ptr, rsz) in SEC:
    if ad not in ('.retard0', '.retard1', '.text'):
        continue
    for i in range(ptr, ptr + rsz - 2):
        op = VERI[i]
        if op == 0xeb or (0x70 <= op <= 0x7f):
            rel = struct.unpack_from('<b', VERI, i + 1)[0]
            va_src = None
            for (b2, vs2, ad2, ptr2, rsz2) in SEC:
                if ptr2 <= i < ptr2 + rsz2:
                    va_src = b2 + (i - ptr2)
                    break
            hedef = va_src + 2 + rel
            if HEDEF_LO <= hedef <= HEDEF_HI:
                kisa.append((va_src, ad, hedef))
print(f"kısa atlamalar → döngü kafası: {len(kisa)}")
for (v, ad, h) in kisa[:10]:
    print(f"  0x{v:08x} ({ad}) → 0x{h:08x}")

# ---- 3) bulunan her kaynağın bağlamı ----
gorulen = set()
for (v, ad, h, *rest) in [(a, b, c, d) for (a, b, c, d) in bulunan] + \
        [(a, b, c, '') for (a, b, c) in kisa]:
    if v in gorulen:
        continue
    gorulen.add(v)
    print(f"\n--- giriş kaynağı 0x{v:08x} ({ad}) → 0x{h:08x} ---")
    for ins in dis(v - 32, 64):
        isaret = ' <<<< ATLAYAN' if ins.address == v else ''
        print(f"  0x{ins.address:08x}: {ins.mnemonic:8s} {ins.op_str}{isaret}")
        if ins.address > v + 12:
            break
