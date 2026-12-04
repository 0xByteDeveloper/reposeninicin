#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-4c: iş-listesi işaretçilerinin çözümlenmesi — 0x106c4817, 0x106e4c96.
El-sıkışma anında iş-listesinde bekleyen bu iki imaj-içi adres v388'de HİÇ
test edilmedi. Bunlar 'devam' senaryolarının en doğal adayları:
host DLL'in programını sürdürüyorsa iş-listesi öğelerini tüketir."""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

PACKED = open('/home/z/my-project/work/binaries/metin2-mobware-v3.dll', 'rb').read()
BASE = 0x10000000
md = Cs(CS_ARCH_X86, CS_MODE_32)

def rva2off(rva):
    # .retard1: VA 0x550000, RAW 0x400; diğer bölümler PACKED'da boş (RSZ=0)
    if 0x550000 <= rva < 0x550000 + 0x6b0400:
        return 0x400 + (rva - 0x550000)
    return None

def coz(va, n=14, ad=''):
    off = rva2off(va - BASE)
    if off is None:
        print(f"  {ad} 0x{va:08x}: retard1 DIŞI")
        return
    kod = PACKED[off:off+90]
    print(f"  {ad} 0x{va:08x} (dosya-ofset 0x{off:x}):")
    for i, ins in enumerate(md.disasm(kod, va)):
        if i >= n:
            break
        print(f"    0x{ins.address:08x}: {ins.mnemonic:10s} {ins.op_str}")

print("=== İŞ-LİSTESİ İŞARETÇİLERİ ===")
coz(0x106c4817, ad='[EDI+4]')
coz(0x106e4c96, ad='[EDI+8]')

print("\n=== İÇERİK KARŞILAŞTIRMASI (dword dizileri) ===")
for va, ad in ((0x106c4817, '[EDI+4]'), (0x106e4c96, '[EDI+8]')):
    off = rva2off(va - BASE)
    d = PACKED[off:off+32]
    print(f"  {ad} 0x{va:08x}: {d.hex()}")

# bu adresler ring'de göründü mü? (v402c OK-yolu)
print("\n=== RING GÖRÜNÜMÜ (v402c OK-yolu 120K talimat) ===")
for va in (0x106c4817, 0x106e4c96):
    hits = 0
    for satir in open('/home/z/my-project/work/v378/v402c_olay_ring.txt'):
        if satir.startswith('#') and f'0x{va:08x}' in satir:
            hits += 1
    print(f"  0x{va:08x}: {hits} kez (EIP olarak)")

# v400b keylog'da bu adresler EBP/ESI olarak geçti mi?
import json
kl = json.load(open('/home/z/my-project/work/v378/v400b_keylog.json'))
for va in (0x106c4817, 0x106e4c96):
    esi_hits = [r for r in kl if r[3] == va]
    ebp_hits = [r for r in kl if r[4] == va]
    print(f"  0x{va:08x}: keylog ESI={len(esi_hits)} kez, EBP={len(ebp_hits)} kez")
    for r in esi_hits[:3]:
        print(f"     #{r[0]:,} EBX=0x{r[2]:08x} yazar 0x{r[1]:08x} ESI=0x{r[3]:08x} EBP=0x{r[4]:08x}")
    for r in ebp_hits[:3]:
        print(f"     #{r[0]:,} EBX=0x{r[2]:08x} yazar 0x{r[1]:08x} ESI=0x{r[3]:08x} EBP=0x{r[4]:08x}")
