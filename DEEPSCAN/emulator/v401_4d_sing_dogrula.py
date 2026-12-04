#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-4d: SING 202 SEGMENT CRC DOĞRULAMASI (düzeltilmiş eşleştirme).
Mağaza ↔ koşu: koşunun SON-oku insn'i mağazadan önce olan EN YAKIN koşu."""
import numpy as np, json, struct, bisect

z = np.load('/home/z/my-project/work/v379/v401b_img_okuma.npz')
n, a = z['n'], z['a']
devam = (a[1:] == a[:-1] + 1)
kir = np.where(~devam)[0]
bi = np.concatenate(([0], kir + 1)); si = np.concatenate((kir, [len(a)-1]))
runs = [(int(n[b]), int(n[e]), int(a[b]), int(a[e]), int(e-b+1)) for b, e in zip(bi, si)]
buyuk = [r for r in runs if r[4] >= 16]   # (baş_insn, son_insn, baş_adr, son_adr, uzunluk)
buyuk.sort(key=lambda r: r[1])
sonlar = [r[1] for r in buyuk]

eips = json.load(open('/home/z/my-project/work/v379/v401b_eips_log.json'))
magaza = sorted([r for r in eips if r[1] == 0x10b79f4d and r[7] == 0x2f78f0], key=lambda r: r[0])
print(f"mağaza (hücre 0x2f78f0): {len(magaza)} · büyük koşu: {len(buyuk)}")

SP = open('/home/z/my-project/work/binaries/Singularity_final.dll', 'rb').read()
BASE = 0x10000000
def secs(f):
    pe = struct.unpack_from('<I', f, 0x3C)[0]
    ns = struct.unpack_from('<H', f, pe + 6)[0]
    opt = struct.unpack_from('<H', f, pe + 20)[0]
    st0 = pe + 24 + opt
    out = []
    for k in range(ns):
        nm = f[st0+40*k:st0+40*k+8].decode(errors='replace').rstrip('\x00')
        vsz, va, rsz, ra = struct.unpack_from('<IIII', f, st0 + 40*k + 8)
        out.append((nm, va, vsz, rsz, ra))
    return out
SS = secs(SP)
def baytlar(va, uz):
    rva = va - BASE
    if 0 <= rva < 0x400:
        return SP[rva:rva+uz]
    for nm, sva, vsz, rsz, ra in SS:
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

es, fz = 0, 0
farklar = []
sonuc = []
kullanilan = set()
for i, m in enumerate(magaza):
    j = bisect.bisect_right(sonlar, m[0]) - 1
    if j < 0:
        farklar.append((i, m[0], None, 'koşu yok')); continue
    b_ins, s_ins, st, fi, ln = buyuk[j]
    if j in kullanilan:
        # aynı koşu iki mağazaya denk geldi — ikinci mağaza sonraki koşuya ait olabilir
        pass
    kullanilan.add(j)
    crc_m, crc_s = m[2], crc(baytlar(st, ln))
    ok = crc_m == crc_s
    es += ok; fz += (not ok)
    if not ok:
        farklar.append((i, m[0], (st, ln), f'makine=0x{crc_m:08x} statik=0x{crc_s:08x}'))
    sonuc.append((i, m[0], st, ln, crc_m, crc_s, ok))
print(f"SING makine-CRC ↔ statik (paketli dosya): {es}/{es+fz} EŞLEŞME")
for f in farklar[:20]:
    print("  FARKLI:", f)
print("\nilk 3 + son 3:")
for i, mi, st, ln, cm, cs, ok in sonuc[:3] + sonuc[-3:]:
    print(f"  seg{i}: 0x{st:08x} ({ln:>7,}B) makine=0x{cm:08x} statik=0x{cs:08x} {'✓' if ok else '✗'}")
json.dump([(i, mi, hex(st), ln, hex(cm)) for i, mi, st, ln, cm, cs, ok in sonuc],
          open('/home/z/my-project/work/v380/v401_sing_segment_crc202.json', 'w'))
print("→ v401_sing_segment_crc202.json")
