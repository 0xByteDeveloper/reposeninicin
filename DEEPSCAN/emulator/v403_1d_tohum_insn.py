#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1d: tohum yazıcı talimatlarının çözümlenmesi.
0x10bb2276 (seg#79 tohum: EBX←0x10615fe0, ESI=0x10615fe0) — mov ebx,esi mi
yoksa mov ebx,[esi] mi? Kritik ayrım:
  mov ebx,esi  → tohum = ADRES (dosya-bağımsız)
  mov ebx,[esi]→ tohum = İÇERİK (4 akış baytı daha — dosya-bağımlı!)
RVA→dosya-ofset dönüşümü PACKED dll üzerinden; retard bölgesi runtime ==
PACKED dosya (V401 süpürme kanıtı)."""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

PACKED = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
UNPACKED = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000

def pe_bolumler(yol):
    d = open(yol, 'rb').read()
    e_lfanew = struct.unpack('<I', d[0x3c:0x40])[0]
    nsec = struct.unpack('<H', d[e_lfanew+6:e_lfanew+8])[0]
    optsz = struct.unpack('<H', d[e_lfanew+20:e_lfanew+22])[0]
    secs = []
    off = e_lfanew + 24 + optsz
    for i in range(nsec):
        h = d[off+i*40:off+(i+1)*40]
        ad = h[:8].rstrip(b'\0').decode('latin1')
        vsz, va, rsz, ro = struct.unpack('<IIII', h[8:24])
        secs.append((ad, va, vsz, ro, rsz))
    return d, secs

def rva2ofs(d, secs, rva):
    for ad, va, vsz, ro, rsz in secs:
        if va <= rva < va + max(vsz, rsz):
            o = ro + (rva - va)
            if o < len(d):
                return o
    return None

pd, psecs = pe_bolumler(PACKED)
ud, usecs = pe_bolumler(UNPACKED)
print("PACKED bölümler:")
for ad, va, vsz, ro, rsz in psecs:
    print(f"  {ad:10s} VA=0x{va:08x} VSZ=0x{vsz:08x} RAW=0x{ro:08x} RSZ=0x{rsz:08x}")
print("UNPACKED bölümler:")
for ad, va, vsz, ro, rsz in usecs:
    print(f"  {ad:10s} VA=0x{va:08x} VSZ=0x{vsz:08x} RAW=0x{ro:08x} RSZ=0x{rsz:08x}")

md = Cs(CS_ARCH_X86, CS_MODE_32)

def coz(yol, d, secs, va, n=12, geri=6):
    rva = va - BASE
    # geriye doğru hizalama dene: 1..geri bayt geriye
    for g in range(geri, 0, -1):
        o = rva2ofs(d, secs, rva - g)
        if o is None:
            continue
        kod = d[o:o+80]
        ins_list = list(md.disasm(kod, va - g))
        # va'ya tam ulaşan dizilimi bul
        for i, ins in enumerate(ins_list):
            if ins.address <= va < ins.address + ins.size:
                print(f"\n--- {yol} @0x{va:08x} (hiza -{va - ins.address}) ---")
                for j in range(i, min(i + n, len(ins_list))):
                    ii = ins_list[j]
                    isaret = ' <<<' if ii.address <= va < ii.address + ii.size else ''
                    print(f"  0x{ii.address:08x}: {ii.mnemonic:10s} {ii.op_str}{isaret}")
                return
    print(f"{yol} @0x{va:08x}: hizalanamadı")

# tohum yazıcıları
coz('PACKED', pd, psecs, 0x10bb2276)
coz('UNPACKED', ud, usecs, 0x10bb2276)
coz('PACKED', pd, psecs, 0x1061a300)   # seg#76 tohum yazıcı (EBX←0x10b88107 = ESI)
coz('PACKED', pd, psecs, 0x106b67a4)   # zincir yürüyüş-handler içi (A1 girişi)
coz('PACKED', pd, psecs, 0x106abd42)   # A1 başlangıç yazıcısı

# akış başı içeriği: [0x10615fe0] ne?
for yol, d, secs in (('PACKED', pd, psecs), ('UNPACKED', ud, usecs)):
    o = rva2ofs(d, secs, 0x10615fe0 - BASE)
    if o:
        b = d[o:o+16]
        print(f"\n{yol} [0x10615fe0] = {b.hex()}  (dword0=0x{struct.unpack('<I', b[:4])[0]:08x})")
