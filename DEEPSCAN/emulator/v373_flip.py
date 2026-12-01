#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V373 — pertürbe dosya üretici: flip <dll> <rva> <xor_degeri> <çıktı>
RVA'daki baytı XOR'la değiştirir (dosya hizası ≠ RVA — bölüm tablosundan çözülür)."""
import sys, pefile

def rva2off(pe, rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None

def main():
    src, rva, xor_s, out = sys.argv[1], int(sys.argv[2], 0), int(sys.argv[3], 0), sys.argv[4]
    pe = pefile.PE(src)
    off = rva2off(pe, rva)
    if off is None:
        print(f'HATA: RVA 0x{rva:x} ham veri içinde değil (RSZ dışı?)'); sys.exit(1)
    data = bytearray(open(src, 'rb').read())
    old = data[off]
    data[off] ^= xor_s
    open(out, 'wb').write(bytes(data))
    print(f'OK: {out} — dosya ofseti 0x{off:x} RVA 0x{rva:x}: 0x{old:02x} ^ 0x{xor_s:02x} = 0x{data[off]:02x}')

if __name__ == '__main__':
    main()
