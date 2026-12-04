#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-4e: SING SEGMENTLERİ — mağaza-aralığı kümelemesi (kesin yöntem).
İki ardışık mağaza arasındaki bayt-okumalar = bir segmentin baytları.
Sıralı-artan zincir çıkarılır; stray okumalar raporlanır.
ÇIKTI: 202 segment (başlangıç, uzunluk) + makine CRC + statik doğrulama."""
import numpy as np, json, struct

z = np.load('/home/z/my-project/work/v379/v401b_img_okuma.npz')
n, a = z['n'], z['a']
eips = json.load(open('/home/z/my-project/work/v379/v401b_eips_log.json'))
magaza = sorted([r for r in eips if r[1] == 0x10b79f4d and r[7] == 0x2f78f0], key=lambda r: r[0])
T = [m[0] for m in magaza]
print(f"mağaza: {len(T)} · okuma: {len(n):,}")

SP = open('/home/z/my-project/work/binaries/Singularity_final.dll', 'rb').read()
BASE = 0x10000000
def secs(f):
    pe = struct.unpack_from('<I', f, 0x3C)[0]
    ns = struct.unpack_from('<H', f, pe + 6)[0]
    opt = struct.unpack_from('<H', f, pe + 20)[0]
    st0 = pe + 24 + opt
    return [(f[st0+40*k:st0+40*k+8].decode(errors='replace').rstrip('\x00'),
             *struct.unpack_from('<IIII', f, st0 + 40*k + 8)) for k in range(ns)]
SS = secs(SP)
def baytlar(va, uz):
    rva = va - BASE
    if 0 <= rva < 0x400:
        return SP[rva:rva+uz]
    for nm, vsz, sva, rsz, ra in SS:
        if sva <= rva < sva + max(vsz, rsz):
            o = rva - sva
            var = SP[ra+o:ra+min(rsz, o+uz)] if o < rsz else b''
            return (var + b'\x00' * uz)[:uz]
    return b'\x00' * uz
TAB = [0]*256
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    TAB[i] = c
def crc(data):
    st = 0
    for b in data:
        st = (st >> 8) ^ TAB[(b ^ st) & 0xFF]
    return (~st) & 0xFFFFFFFF

sonuc, stray_top = [], 0
bas_siniri = 0  # ilk mağazadan önceki okumalar = ilk segment
for i, t in enumerate(T):
    lo = bas_siniri
    hi = np.searchsorted(n, t, side='right')
    adr = a[lo:hi]
    if len(adr) == 0:
        sonuc.append((i, t, None, 0, magaza[i][2], None, 'BOŞ')); bas_siniri = hi; continue
    # sıralı-artan zincir: ardışık adr[k+1] == adr[k]+1 olan en uzun koşu
    dev = (adr[1:] == adr[:-1] + 1)
    # zincir başlangıcı: en uzun ardışık blok
    best, cur_b, cur_l, cur_s = (0, 0, 1, 0), 0, 1, 0
    k = 0
    while k < len(dev):
        if dev[k]:
            if cur_l == 1: cur_b = k
            cur_l += 1
        else:
            if cur_l > best[2]: best = (cur_b, k, cur_l, cur_l)
            cur_l = 1
        k += 1
    if cur_l > best[2]: best = (cur_b, len(dev), cur_l, cur_l)
    b0, b1, uzun = best[0], best[1] + 1, best[2]
    st_adr = int(adr[b0])
    stray = len(adr) - uzun
    stray_top += stray
    data = baytlar(st_adr, uzun)
    cs = crc(data)
    cm = magaza[i][2]
    sonuc.append((i, t, st_adr, uzun, cm, cs, cm == cs))
    bas_siniri = hi

es = sum(1 for s in sonuc if s[6] is True)
fz = [s for s in sonuc if s[6] is not True]
print(f"stray okuma toplam: {stray_top:,}")
print(f"DOĞRULAMA: {es}/{len(sonuc)} ✓")
print(f"farklı: {len(fz)}")
for s in fz[:15]:
    print(f"  seg{s[0]}: 0x{s[2]:08x} ({s[3]}B) makine=0x{s[4]:08x} statik=0x{s[5]:08x}")
print("\nilk 3 + son 3:")
for s in sonuc[:3] + sonuc[-3:]:
    print(f"  seg{s[0]}: 0x{s[2]:08x} ({s[3]:>7,}B) makine=0x{s[4]:08x} statik=0x{s[5]:08x} {'✓' if s[6] else '✗'}")
json.dump([(s[0], s[1], hex(s[2]), s[3], hex(s[4])) for s in sonuc],
          open('/home/z/my-project/work/v380/v401_sing_segment_kesin.json', 'w'))
print("→ v401_sing_segment_kesin.json")
