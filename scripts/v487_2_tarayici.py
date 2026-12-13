#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V487 · 2 — imza tarayıcı 0x5cda0 çözümlemesi + .rdata imza listesi dökümü.

+0x75361 çökmesi: 'A1 ? ? ? ? 68...' gibi IDA imzeleriyle taranan fonksiyonun
sonuç zinciri NULL deref. Tarayıcının TARAMA ARALIĞI kaynağını bul:
sabit VA mi, modül tabanı mı? → panele sahte imza yerleştirme planı."""
import json
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DOSYA = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
pe = pefile.PE(DOSYA, fast_load=True)
veri = open(DOSYA, 'rb').read()
IB = pe.OPTIONAL_HEADER.ImageBase

def rva_dosyaya(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True

def coz(rva, uzunluk, baslik):
    print(f"\n=== {baslik} (RVA {rva:08X}, {uzunluk}B) ===")
    off = rva_dosyaya(rva)
    if off is None:
        print('  (bölüm dışı — .fyb* VMP bölgesi olabilir, ham bayt:)')
        off = rva_dosyaya(rva) or 0
        return
    for i in md.disasm(veri[off:off+uzunluk], rva):
        print(f"  {i.address:08X}  {i.bytes.hex():18s} {i.mnemonic:8s} {i.op_str}")
        if i.mnemonic in ('ret', 'int3') and i.address > rva + 24:
            break

# 1) tarayıcı gövdesi
coz(0x5cda0, 260, 'TARAYICI 0x5cda0 (çağrılan imza fonksiyonu)')

# 2) tarayıcıyı çağıran üst fonksiyon (prolog adayı 0x75200 civarı)
coz(0x75200, 120, 'ÜST FONKSİYON 0x75200 (çökme bloğunun sahibi aday)')

# 3) .rdata imza listesi — 0x10170C00..0x10171200 aralığındaki yazdırılabilir diziler
print('\n=== .rdata imza/benzeri dizileri (VA 0x10170C00..0x10171200) ===')
off0 = rva_dosyaya(0x170C00)
blok = veri[off0:off0+0x600]
i = 0
imzalar = []
while i < len(blok):
    if blok[i] == 0:
        i += 1; continue
    j = i
    while j < len(blok) and blok[j] != 0:
        j += 1
    parca = blok[i:j]
    if 6 <= len(parca) <= 200:
        try:
            metin = parca.decode('ascii')
            if all(c in '0123456789ABCDEFabcdef ?[]-xyz_' or c.isalpha() for c in metin):
                va = IB + 0x170C00 + i
                imzalar.append((va, metin))
                print(f'  {va:08X}: "{metin}"')
        except UnicodeDecodeError:
            pass
    i = j
json.dump([[hex(v), m] for v, m in imzalar], open('/home/z/my-project/scripts/v487_2_imzalar.json', 'w'), indent=1)
print(f'\n{len(imzalar)} dizi → scripts/v487_2_imzalar.json')
