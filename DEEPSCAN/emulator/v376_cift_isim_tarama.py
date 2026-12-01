#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V376-F: İki DLL'nin isim envanteri + thunk-slot yapısı (import mekânizması).

KDF: dec[i] = ((rol32(SEED, i mod 32) & 0xFF) + i) ^ enc[i], NUL-sonlandırmalı
  MOB  SEED = 0x37A93A62 (döngü @0x10b7fe35)
  SING SEED = 0x343C3DC2 (döngü @0x10b920ea)
Ek: .text FF15 dolaylı-çağrı hedefleri → thunk tablosu slot envanteri
"""
import struct, json, re
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

M32 = 0xFFFFFFFF
def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x

def tarama(yol, seed, etiket):
    KEY = bytes(((rol32(seed, i) & 0xFF) + i) & 0xFF for i in range(264))
    def coz(data, off):
        out = bytearray()
        for i in range(260):
            d = KEY[i] ^ data[off + i]
            if d == 0:
                return (bytes(out), i + 1) if len(out) >= 3 else None
            if not (0x20 < d < 0x7f):
                return None
            out.append(d)
        return None
    KELIME = re.compile(r'^[A-Za-z][A-Za-z0-9_@.$#-]{3,63}$')
    pe = pefile.PE(yol); data = open(yol, 'rb').read()
    bulunan = []
    for s in pe.sections:
        if s.SizeOfRawData == 0:
            continue
        nm = s.Name.decode(errors='replace').rstrip('\x00')
        lo, hi = s.PointerToRawData, s.PointerToRawData + s.SizeOfRawData
        for off in range(lo, hi - 8):
            r = coz(data, off)
            if r:
                isim = r[0].decode('latin-1')
                if KELIME.match(isim):
                    va = 0x10000000 + s.VirtualAddress + (off - lo)
                    bulunan.append((va, nm, isim, r[1]))
    # temiz: aynı isim ardışık konumlarda birden fazla bulunabilir — hepsi kayıt
    json.dump([(hex(va), sec, isim, uz) for va, sec, isim, uz in bulunan],
              open(f'/home/z/my-project/work/v376/{etiket}_isim_envanteri.json', 'w'), indent=1)
    moduller = sorted([b for b in bulunan if b[2].lower().endswith(('.dll', '.drv', '.sys'))
                       or b[2].lower().startswith('api-ms-')])
    print(f"\n===== {etiket}: {len(bulunan)} isim, {len(set(b[2] for b in bulunan))} benzersiz, "
          f"{len(moduller)} modül =====")
    print("MODÜLLER:")
    for va, sec, i, u in moduller:
        print(f"  0x{va:08x} {i}")
    return bulunan, moduller

def thunk_slotlari(yol, etiket, iat_va):
    """UNPACKED .text içinde FF15 (call [imm32]) hedefleri → thunk tablosu."""
    UNP = yol.replace('.dll', '.UNPACKED.dll')
    pe = pefile.PE(UNP); data = open(UNP, 'rb').read()
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    text = None
    for s in pe.sections:
        if s.Name.decode(errors='replace').rstrip('\x00') == '.text':
            text = (s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData)
    rva, roff, rsz = text
    hedefler = Counter()
    kod = data[roff:roff + rsz]
    va_base = 0x10000000 + rva
    for insn in md.disasm(kod, va_base):
        if insn.mnemonic == 'call' and insn.op_str.startswith('dword ptr ['):
            try:
                hedef = int(insn.op_str.split('[')[1].rstrip(']'), 16)
                hedefler[hedef] += 1
            except Exception:
                pass
    print(f"\n----- {etiket} FF15 dolaylı çağrı hedefleri (top 25) -----")
    for h, c in hedefler.most_common(25):
        print(f"  0x{h:08x}: {c} çağrı")
    return hedefler

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SING = '/home/z/my-project/work/binaries/Singularity_final.dll'

mob_isim, mob_mod = tarama(MOB, 0x37A93A62, 'mob')
sing_isim, sing_mod = tarama(SING, 0x343C3DC2, 'sing')

mob_hedef = thunk_slotlari(MOB, 'MOB', 0x105cd000)
sing_hedef = thunk_slotlari(SING, 'SING', 0x10505000)
