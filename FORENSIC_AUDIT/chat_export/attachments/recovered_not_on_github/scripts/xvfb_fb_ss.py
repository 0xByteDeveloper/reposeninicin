#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Xvfb framebuffer doğrudan okuyucu: /proc/<pid>/mem üzerinden.
Ekran boyutu: 1280x800x24 (Xvfb başlatma parametresi) → VMA 1280*800*4=4096000 bayt.
Kullanım: python3 xvfb_fb_ss.py <çıkış.png> [pid] [genişlik] [yükseklik]
"""
import sys, os
from PIL import Image

W, H = 1280, 800
out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/fb_ss.png'
pid = int(sys.argv[2]) if len(sys.argv) > 2 else None

if pid is None:
    # Xvfb :99 sürecini bul
    import subprocess
    r = subprocess.run(['pgrep', '-f', 'Xvfb :99'], capture_output=True, text=True)
    pids = [int(x) for x in r.stdout.split()]
    assert pids, 'Xvfb bulunamadı'
    pid = pids[0]
print(f'Xvfb pid={pid}')

need = W * H * 4  # 32bpp framebuffer

maps = open(f'/proc/{pid}/maps').read().splitlines()
cands = []
for line in maps:
    if 'rw' not in line or 'anon' in line.lower():
        pass
    parts = line.split()
    rng = parts[0]
    perms = parts[1]
    if 'r' not in perms or 'w' not in perms:
        continue
    if len(parts) == 5:  # anonim (dosya adı yok)
        start, end = [int(x, 16) for x in rng.split('-')]
        sz = end - start
        if sz >= need:
            cands.append((start, sz))
print(f'{len(cands)} aday VMA (≥{need})')
if not cands:
    # hafif küçük VMAları da kabul et (padded olabilir)
    for line in maps:
        parts = line.split()
        if len(parts) == 5 and 'rw' in parts[1]:
            start, end = [int(x, 16) for x in parts[0].split('-')]
            if (end - start) >= W * H * 4 * 0.99:
                cands.append((start, end - start))
    print(f'gevşek aday: {len(cands)}')

mem = open(f'/proc/{pid}/mem', 'rb', buffering=0)
best = None
for start, sz in cands:
    try:
        mem.seek(start)
        data = mem.read(need)
    except Exception:
        continue
    if not data or len(data) < need:
        continue
    # boş (sıfır) tamponları ele; ortalama varyansa bak
    import statistics
    sample = data[::997]
    mean = sum(sample) / len(sample)
    var = statistics.pvariance(sample)
    print(f'  VMA 0x{start:x} ({sz}) ortalama={mean:.1f} varyans={var:.0f}')
    best = (start, data)
    break

assert best, 'geçerli framebuffer bulunamadı'
start, data = best
print(f'framebuffer: 0x{start:x}, {len(data)} bayt')
# Xvfb 32bpp: pixel düzeni host-endian genelde BGRX
img = Image.frombytes('RGBX', (W, H), data, 'raw', 'BGRX').convert('RGB')
img.save(out)
print(f'YAZILDI: {out}')
