#!/usr/bin/env python3
"""v528_gdb_debug — canlı loader'ın gdbstub'ından konuk-bellek keşfi.
Nerede ntdll? 'BA imm FF D2' (mov edx,imm; call edx) nerede? KUSD var mı?"""
import sys, time, struct, importlib.util
spec = importlib.util.spec_from_file_location('gk', '/home/z/my-project/scripts/v528_gdb_kanca.py')
gk = importlib.util.module_from_spec(spec); spec.loader.exec_module(gk)

gdb = gk.Gdb()
gdb.komut(b'qSupported:multiprocess+')
gdb.durdur()

print('== 1) ntdll taban probe ==')
for ad in (0x7BC00000, 0x7BC01000, 0x7BC10000, 0x7BCF8000, 0x7BD00000):
    d = gdb.oku(ad, 16)
    print(f'  0x{ad:08x}: {"YOK" if d is None else d.hex()}')

print('== 2) 64KB blok okunabilirlik [0x7BC00000, 0x7C000000) ==')
ok = 0
yok = 0
for a in range(0x7BC00000, 0x7C000000, 0x10000):
    if gdb.oku(a, 4) is not None:
        ok += 1
    else:
        yok += 1
print(f'  okunabilir blok: {ok}, hatalı: {yok}')

print('== 3) geniş B8/BA-FF-D2 taraması [0x70000000, 0x7C000000) ==')
buller = []
for a in range(0x70000000, 0x7C000000, 0x10000):
    veri = gdb.oku(a, 0x10000)
    if not veri:
        continue
    i = 0
    while True:
        i = veri.find(b'\xFF\xD2', i)
        if i < 0:
            break
        if i >= 5 and veri[i-5] == 0xBA:
            imm = struct.unpack_from('<I', veri, i-4)[0]
            buller.append((a + i - 5, imm))
        i += 1
print(f'  BA..FF D2 sayısı: {len(buller)}')
for ad, imm in buller[:12]:
    print(f'    0x{ad:08x}: mov edx, 0x{imm:08x}')

print('== 4) KUSD 0x7FFE0300 ==')
d = gdb.oku(0x7FFE0300, 16)
print(f'  0x7FFE0300: {"YOK" if d is None else d.hex()}')

print('== 5) gerçek stop paketi test ==')
gdb.s.sendall(b'\x03')
time.sleep(0.5)
try:
    r = gdb.komut(b'?', 3)
    print(f'  ? yanıtı: {r[:40]}')
except Exception as e:
    print(f'  ? hatası: {e}')

gdb.ayri()
print('AYRILDI')
