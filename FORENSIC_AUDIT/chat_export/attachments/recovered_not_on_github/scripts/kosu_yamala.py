#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""doğru akış: loader başlat → gerçek qemu'yu (exe eşleşmesiyle) bul →
cpu logundan IDT keşfet → env belleğinde bul → yamala."""
import subprocess, time, os, re, struct

R = '/home/z/my-project/work/w32root'
QEMU = f'{R}/bin/qemu-i386-ztsc'
os.chdir(f'{R}/../w32prefix/drive_c/mobware')
env = dict(os.environ)
env.update({'WINEPREFIX': f'{R}/../w32prefix', 'WINEDLLOVERRIDES': 'mscoree,mshtml=',
            'LIBGL_ALWAYS_SOFTWARE': '1', 'GALLIUM_DRIVER': 'llvmpipe', 'DISPLAY': ':99',
            'WINEDEBUG': '+module'})
CPULOG = '/tmp/ldcpu4.log'
LDRLOG = '/tmp/ldrun4p.log'
for f in (CPULOG, LDRLOG):
    try: os.unlink(f)
    except: pass
p = subprocess.Popen([QEMU, '-cpu', 'qemu32,-hypervisor', '-R', '0xC0000000',
                      '-d', 'cpu', '-D', CPULOG, '-L', R,
                      f'{R}/usr/lib/wine/wine.exec', 'metin2-mobware-v3-loader.exe'],
                     stdout=open(LDRLOG, 'w'), stderr=subprocess.STDOUT, start_new_session=True)
print('qemu pid:', p.pid)
# IDT değerini bekle
idtv = gdtv = None
for i in range(120):
    time.sleep(0.5)
    try:
        s = open(CPULOG).read(4_000_000)
    except Exception:
        continue
    m = re.search(r'IDT=\s*([0-9a-f]+)', s)
    g = re.search(r'GDT=\s*([0-9a-f]+)', s)
    if m and g:
        idtv, gdtv = int(m.group(1), 16), int(g.group(1), 16)
        break
print(f'IDT=0x{idtv:x} GDT=0x{gdtv:x}')

def env_bul_yamala(pid, eski, yeni):
    val4 = struct.pack('<I', eski)
    mem = open(f'/proc/{pid}/mem', 'rb', buffering=0)
    for line in open(f'/proc/{pid}/maps').read().splitlines():
        parts = line.split()
        if 'w' not in parts[1]:
            continue
        st, en = [int(x, 16) for x in parts[0].split('-')]
        if en - st > 3 * 1024 * 1024 * 1024 or en - st < 0x1000:
            continue
        try:
            mem.seek(st); d = mem.read(en - st)
        except Exception:
            continue
        pos = 0
        mw = open(f'/proc/{pid}/mem', 'r+b', buffering=0)
        n = 0
        while True:
            j = d.find(val4, pos)
            if j < 0:
                break
            mw.seek(st + j)
            mw.write(struct.pack('<I', yeni))
            n += 1
            pos = j + 4
        if n:
            print(f'  0x{eski:x} → 0x{yeni:x}: {n} konum yamalandı (bölge 0x{st:x})')
            return n
    return 0

if idtv:
    n1 = env_bul_yamala(p.pid, idtv, 0x8003F400)
    n2 = env_bul_yamala(p.pid, gdtv, 0x8003F000)
    print('idt yama:', n1, 'gdt yama:', n2)
print('TAMAM — pid:', p.pid, 'log:', LDRLOG)
