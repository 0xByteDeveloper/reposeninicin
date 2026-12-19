#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qemu-i386 guest CPU env yamalayıcı: SIDT/SGDT görünümünü gerçek Windows'a benzet.
/proc/<pid>/mem'de [idt.base=0x40802000 ... gdt.base=0x40803000] desenini bulur,
idt.base → 0x8003f400, gdt.base → 0x8003f000 yazar.
Kullanım: python3 env_idt_yamala.py <pid> [eski_idt] [yeni_idt] [yeni_gdt]
"""
import sys, struct

pid = int(sys.argv[1]) if len(sys.argv) > 1 else None
ESKI_IDT = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x40802000
YENI_IDT = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x8003F400
YENI_GDT = int(sys.argv[4], 0) if len(sys.argv) > 4 else 0x8003F000

maps = open(f'/proc/{pid}/maps').read().splitlines()
mem = open(f'/proc/{pid}/mem', 'rb', buffering=0)
eski = struct.pack('<I', ESKI_IDT)
bulunan = 0
for line in maps:
    parts = line.split()
    if 'w' not in parts[1]:
        continue
    start, end = [int(x, 16) for x in parts[0].split('-')]
    if end - start > 64 * 1024 * 1024:
        continue  # çok büyük bölgeler (fb vs.) atla
    try:
        mem.seek(start)
        data = mem.read(end - start)
    except Exception:
        continue
    pos = 0
    while True:
        i = data.find(eski, pos)
        if i < 0:
            break
        # yakınlıkta 0x40803000 (gdt) var mı? (±64)
        lo = max(0, i - 64); hi = min(len(data), i + 64)
        for j in range(lo, hi - 4, 1):
            if struct.unpack_from('<I', data, j)[0] == ESKI_IDT + 0x1000:
                # İKİSİ de bulundu → env deseni! idt'yi yamala
                mem.seek(start + i)
                mem.write(struct.pack('<I', YENI_IDT))
                mem.seek(start + j)
                mem.write(struct.pack('<I', YENI_GDT))
                print(f'env bulundu @0x{start+i:x}: idt 0x{ESKI_IDT:x}→0x{YENI_IDT:x}, gdt 0x{ESKI_IDT+0x1000:x}→0x{YENI_GDT:x}')
                bulunan += 1
                break
        pos = i + 4
print(f'{bulunan} konum yamalandı')
