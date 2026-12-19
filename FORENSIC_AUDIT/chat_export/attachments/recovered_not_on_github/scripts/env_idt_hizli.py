#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hızlı env IDT yamalayıcı — idt.base (0x40802000) değerini gerçek-Windows 0x8003f400 yapar."""
import sys, struct

pid = int(sys.argv[1])
eski = int(sys.argv[2], 0)
yeni = int(sys.argv[3], 0)

mem = open(f'/proc/{pid}/mem', 'rb', buffering=0)
found = None
for line in open(f'/proc/{pid}/maps').read().splitlines():
    parts = line.split()
    if 'w' not in parts[1]:
        continue
    st, en = [int(x, 16) for x in parts[0].split('-')]
    if en - st > 64 * 1024 * 1024:
        continue
    try:
        mem.seek(st)
        d = mem.read(en - st)
    except Exception:
        continue
    j = d.find(struct.pack('<I', eski))
    if j >= 0:
        found = st + j
        break

if not found:
    print('idt.base bulunamadı — yama yapılamadı')
    sys.exit(1)

print(f'idt.base @0x{found:x}: 0x{eski:x} → 0x{yeni:x}')
mw = open(f'/proc/{pid}/mem', 'r+b', buffering=0)
mw.seek(found)
mw.write(struct.pack('<I', yeni))
mw.flush()
print('ENV IDT YAMASI TAMAM')
