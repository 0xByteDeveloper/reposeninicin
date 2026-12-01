#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-21: Çağıran zinciri yukarı tırmanma — OEP = _DllMainCRTStartup avı.
MSVC zinciri: OEP(_DllMainCRTStartup) → __CRT_INIT(_CRT_INIT) → TLS init (0x10007c90) ...
Her seviyede çağıranı bul (E8 rel32 / E9 rel32 taraması) ve fonksiyon başlarını doğrula.
"""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def secva(name):
    for s in pe.sections:
        if s.Name.decode().rstrip(chr(0)) == name:
            return BASE + s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData
    return None

tva, tro, trs = secva('.text')
text = data[tro:tro + trs]

def cagiranlar(hedef):
    """text içinde hedefi çağıran E8/E9 rel32 sitelerini bul."""
    out = []
    for i in range(len(text) - 5):
        if text[i] in (0xE8, 0xE9):
            rel = struct.unpack_from('<i', text, i + 1)[0]
            if tva + i + 5 + rel == hedef:
                out.append((tva + i, 'call' if text[i] == 0xE8 else 'jmp'))
    return out

def fonk_basi(va):
    """va'dan geriye int3 (CC) dolgusu veya RET sonrası ara → fonksiyon başı."""
    off = va - tva
    i = off
    while i > 0:
        # int3 bloğu (en az 2 CC) veya önceki talimat RET ise baş
        if text[i] == 0xCC and text[i-1] == 0xCC:
            # ileri git CC'leri atla
            j = i
            while j < len(text) and text[j] == 0xCC:
                j += 1
            return tva + j
        i -= 1
    return tva

print("=== ÇAĞIRAN ZİNCİRİ TIRMANMASI ===")
seviye = [(0x10007c90, 'TLS-init (fs:[0x2c] + TLS idx)')]
gorulen = set()
derinlik = 0
while seviye and derinlik < 8:
    yeni = []
    for va, etiket in seviye:
        if va in gorulen:
            continue
        gorulen.add(va)
        cs_ = cagiranlar(va)
        for site, tip in cs_:
            fb = fonk_basi(site)
            yeni.append((fb, f'{etiket} ← 0x{site:08x} ({tip}) @fonk 0x{fb:08x}'))
    if not yeni:
        break
    derinlik += 1
    print(f"\n--- Seviye {derinlik} ---")
    for va, etiket in yeni[:12]:
        print(f"  0x{va:08x}: {etiket}")
    seviye = [(va, etiket.split(' ← ')[0]) for va, etiket in yeni[:12]]

# OEP adayının disasm'i: zincirin en üstü
print("\n=== EN ÜST FONKSİYON (OEP adayı) disasm ===")
if yeni:
    oep = yeni[0][0]
    off = oep - tva
    n = 0
    for i in md.disasm(text[off:off + 300], oep):
        print(f"  0x{i.address:08x}: {i.mnemonic} {i.op_str}")
        n += 1
        if n >= 40:
            break
