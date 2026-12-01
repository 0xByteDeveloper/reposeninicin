#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-22: SINGULARITY statik OEP avı — UNPACKED .text CRT zinciri."""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import pefile

DLL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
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
print(f"SING .text: VA=0x{tva:08x} boyut=0x{len(text):x}")

# TLS indeksi
tls = pe.DIRECTORY_ENTRY_TLS.struct if hasattr(pe, 'DIRECTORY_ENTRY_TLS') else None
TLS_IDX = BASE + tls.AddressOfIndex if tls else None
print(f"TLS indeks VA: 0x{TLS_IDX:08x}" if TLS_IDX else "TLS yok")

# TLS referansları
tls_ref = []
if TLS_IDX:
    for i in range(len(text) - 4):
        if struct.unpack_from('<I', text, i)[0] == TLS_IDX:
            tls_ref.append(tva + i)
print(f"TLS referansları: {len(tls_ref)} — ilk 5: {[hex(a) for a in tls_ref[:5]]}")

# ret 0xc (DllMain imzası) taraması: C2 0C 00
print("\nret 0xc (DllMain imzası) siteleri:")
retc = []
for i in range(len(text) - 3):
    if text[i] == 0xC2 and text[i+1] == 0x0C and text[i+2] == 0x00:
        retc.append(tva + i)
print(f"toplam {len(retc)} — ilk 10: {[hex(a) for a in retc[:10]]}")

# çağıran tırmanma altyapısı
def cagiranlar(hedef):
    out = []
    for i in range(len(text) - 5):
        if text[i] in (0xE8, 0xE9):
            rel = struct.unpack_from('<i', text, i + 1)[0]
            if tva + i + 5 + rel == hedef:
                out.append((tva + i, 'call' if text[i] == 0xE8 else 'jmp'))
    return out

def fonk_basi(va):
    i = va - tva
    while i > 0:
        if text[i] == 0xCC and text[i-1] == 0xCC:
            j = i
            while j < len(text) and text[j] == 0xCC: j += 1
            return tva + j
        i -= 1
    return tva

# TLS init fonksiyonundan yukarı tırman
if tls_ref:
    # TLS ref'in bulunduğu fonksiyon
    fb = fonk_basi(tls_ref[0])
    print(f"\nTLS-ref fonksiyonu: 0x{fb:08x}")
    seviye = [fb]
    for adim in range(6):
        yeni = []
        for va in seviye:
            for site, tip in cagiranlar(va):
                f = fonk_basi(site)
                yeni.append((f, site, tip))
        if not yeni:
            print(f"  Seviye {adim+1}: çağıran YOK → OEP adayı 0x{seviye[0]:08x}")
            # disassemble
            off = seviye[0] - tva
            n = 0
            print(f"  --- 0x{seviye[0]:08x} disasm ---")
            for i in md.disasm(text[off:off+250], seviye[0]):
                print(f"    0x{i.address:08x}: {i.mnemonic} {i.op_str}")
                n += 1
                if n >= 30: break
            break
        gorulen = sorted(set(f for f, _, _ in yeni))
        print(f"  Seviye {adim+1}: {len(yeni)} çağrı → fonksiyonlar {[hex(f) for f in gorulen[:6]]}")
        seviye = gorulen[:4]
