#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-0: MOB SEGMENT CRC32 TABLOSU (statik — koşu öncesi hazırlık).
Kaynak: mob_segment_listesi.json (V377 arşivi, 197 segment, EIPS 0x10b51143:
eax=start, edx=len). İçerik: UNPACKED dosya baytları (V400: 49/49 birebir kanıt).
Makine: düz CRC32 — s'=(s>>8)^TAB[(b^s)&0xFF], init=0, çıkışta ~.
DOĞRULAMA: son segment → 0x4a7237e9 (V400 ground-truth), 0x10601d94 → 0x341b2028.
"""
import json, struct

MOB = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
BASE = 0x10000000

# PE bölüm tablosu (VA→dosya çözümü)
pe = struct.unpack_from('<I', MOB, 0x3C)[0]
nsec = struct.unpack_from('<H', MOB, pe + 6)[0]
opt = struct.unpack_from('<H', MOB, pe + 20)[0]
st0 = pe + 24 + opt
SECS = []
for k in range(nsec):
    nm = MOB[st0+40*k:st0+40*k+8].decode(errors='replace').rstrip('\x00')
    vsz, va, rsz, ra = struct.unpack_from('<IIII', MOB, st0 + 40*k + 8)
    SECS.append((nm, va, vsz, rsz, ra))
    print(f"  {nm:10s} VA=0x{va:06x} VSZ=0x{vsz:06x} RSZ=0x{rsz:06x} RA=0x{ra:06x}")

def bayt(va):
    """imaj baytı — bellek düzeni (RSZ=0 sanal bölümler UNPACKED'ta dolu)."""
    rva = va - BASE
    for nm, sva, vsz, rsz, ra in SECS:
        if sva <= rva < sva + max(vsz, rsz):
            if rva - sva < rsz:
                return MOB[ra + (rva - sva)]
            return 0  # sanal kuyruk (rsz dışı) — sıfır
    if 0 <= rva < 0x400:
        return MOB[rva]
    return 0

def crc32_seg(start, n):
    s = 0
    for i in range(n):
        b = bayt(start + i)
        s = (s >> 8) ^ TAB[(b ^ s) & 0xFF]
    return (~s) & 0xFFFFFFFF

TAB = [0]*256
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    TAB[i] = c

d = json.load(open('/tmp/v401_repo/mob_segment_listesi.json'))
segs = [(r[0], int(r[2],16), int(r[5],16)) for r in d]  # (insn, start, edx)
print(f"\n{len(segs)} segment · edx-toplam={sum(s[2] for s in segs):,}")

# uzunluk belirsizliği: edx mi edx+1 mi? İki bilinen değerle test
for insn, start, edx in [(120489074, 0x106c42cc, 0x32), (120186839, 0x10601d94, 0x4025)]:
    c1 = crc32_seg(start, edx)      # len = edx
    c2 = crc32_seg(start, edx + 1)  # len = edx+1
    print(f"\nsegment 0x{start:08x} (edx=0x{edx:x}):")
    print(f"  len=edx   → CRC=0x{c1:08x}")
    print(f"  len=edx+1 → CRC=0x{c2:08x}")
