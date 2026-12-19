#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V492 RE-4: 0xC18C'i DOGRU hizala (cagri komutunu bul) + .data dizge tablosu."""
import sys, struct
from capstone import *

DOSYA = '/home/z/my-project/download/TEK_PROJE/work/binaries/metin2-mobware-v3.UNPACKED.dll'
ham = open(DOSYA, 'rb').read()
e_lfanew = struct.unpack_from('<I', ham, 0x3C)[0]
nsec = struct.unpack_from('<H', ham, e_lfanew + 6)[0]
opt_size = struct.unpack_from('<H', ham, e_lfanew + 20)[0]
image_base = struct.unpack_from('<I', ham, e_lfanew + 24 + 28)[0]
sec_tab = e_lfanew + 24 + opt_size
bolumler = []
for i in range(nsec):
    off = sec_tab + i * 40
    ad = ham[off:off+8].rstrip(b'\x00').decode('ascii', 'replace')
    vsz, va, rsz, rpa = struct.unpack_from('<IIII', ham, off + 8)
    bolumler.append((ad, va, vsz, rpa, rsz))

def rva_to_off(rva):
    for ad, va, vsz, rpa, rsz in bolumler:
        if va <= rva < va + max(vsz, rsz):
            if rpa == 0:
                return rva
            return rpa + (rva - va)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)

print('===== 0xC18C hizalama taramasi: hangi basamak cagriyi veriyor =====')
HEDEF = 0xC18C
off_h = rva_to_off(HEDEF)
bulundu = False
for geri in range(1, 64):
    rva0 = HEDEF - geri
    off0 = rva_to_off(rva0)
    if off0 is None:
        continue
    try:
        insler = list(md.disasm(ham[off0:off_h + 4], rva0))
    except Exception:
        continue
    for ins in insler:
        if ins.address + ins.size == HEDEF and ins.mnemonic in ('call', 'jmp'):
            print(f'  BULUNDU (baslangic {rva0:08X}):')
            for j in insler:
                y = '  <<<' if j.address == ins.address else ''
                print(f'    {j.address:08X}: {j.bytes.hex():<16s} {j.mnemonic} {j.op_str}{y}')
                if j.address > ins.address + 16:
                    break
            bulundu = True
            break
    if bulundu:
        break
if not bulundu:
    print('  hizalama bulunamadi — ham baytlar:')
    o = rva_to_off(HEDEF - 16)
    print('  ', ham[o:o + 20].hex(' '))

print('\n===== 0xC18C civari (0xC160 tan ileri) =====')
for bas in (0xC170,):
    off0 = rva_to_off(bas)
    for ins in md.disasm(ham[off0:rva_to_off(HEDEF) + 20], bas):
        y = ' <<<' if ins.address == HEDEF else ''
        print(f'  {ins.address:08X}: {ins.bytes.hex():<16s} {ins.mnemonic} {ins.op_str}{y}')

print('\n===== .data dizge tablosu (0x122800..0x122C00) =====')
bas, son = 0x122800, 0x122C00
off = rva_to_off(bas)
blok = ham[off:off + (son - bas)]
# null-ayirici: dizgeleri yazdir
i = 0
say = 0
while i < len(blok):
    j = blok.find(b'\x00', i)
    if j < 0:
        break
    s = blok[i:j]
    if len(s) >= 3 and all(32 <= c < 127 for c in s):
        print(f'  RVA {bas + i:08X}: {s.decode()!r}')
        say += 1
    i = j + 1
print(f'  ({say} dizge)')
