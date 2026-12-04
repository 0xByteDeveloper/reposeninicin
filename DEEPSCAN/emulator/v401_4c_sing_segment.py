#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-4c: SING KESİN SEGMENT TABLOSU + CRC DOĞRULAMASI.
img-ring (IMGSZ=1) → süpürme koşuları → segmentler; EIPS 203 mağaza CRC'si
(eax) ile eşleştir → PAKETLİ dosya baytlarıyla 203/203 doğrulama
(MOB'un 196/197+1 düzeltmesinin SING izdüşümü — init=0, ~final)."""
import numpy as np, json, struct

z = np.load('/home/z/my-project/work/v379/v401b_img_okuma.npz')
n, a, s = z['n'], z['a'], z['s']
print(f"img-ring: {len(n):,} kayıt · insn #{n.min():,} — #{n.max():,} · adres 0x{a.min():08x} — 0x{a.max():08x}")

devam = (a[1:] == a[:-1] + 1)
kir = np.where(~devam)[0]
bi = np.concatenate(([0], kir + 1)); si = np.concatenate((kir, [len(a)-1]))
runs = [(int(n[b]), int(a[b]), int(a[e]), int(e-b+1)) for b, e in zip(bi, si)]
buyuk = [r for r in runs if r[3] >= 16]
print(f"koşu: {len(runs)} · büyük (>=16B): {len(buyuk)} · süpürülen: {sum(r[3] for r in buyuk):,}")

# EIPS mağazalar (insn sıralı) — her mağaza ~segment sonuna denk gelir
eips = json.load(open('/home/z/my-project/work/v379/v401b_eips_log.json'))
magaza = sorted([r for r in eips if r[1] == 0x10b79f4d], key=lambda r: r[0])
print(f"mağaza: {len(magaza)}")

# eşleştirme: mağaza #insn, segmentin SON okuma insn'sine en yakın büyük koşu
son_okuma = {}
for insn, st, fi, ln in buyuk:
    son_okuma.setdefault(ln and fi, (st, ln))  # koşu-bitiş-adresi → (başlangıç, uzunluk)
# her mağaza için: mağaza insn'inden önceki son koşu-bitşi
bitisler = sorted((r[2], r) for r in buyuk)  # (bitiş_adresi, koşu) — adres değil insn karıştı!
# basitleştirilmiş: koşuları insn'e göre sırala; mağaza insn'i koşunun bitiş insn'sine yakın
runs_sorted = sorted(buyuk, key=lambda r: r[0])
import bisect
run_insns = [r[0] for r in runs_sorted]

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

# her mağaza → önceki büyük koşu (süpürme insn'i mağazadan önce biter)
es, fz, eslenmedi = 0, 0, []
sonuc = []
for i, m in enumerate(magaza):
    j = bisect.bisect_right(run_insns, m[0]) - 1
    if j < 0:
        eslenmedi.append((i, 'koşu yok')); continue
    insn, st, fi, ln = runs_sorted[j]
    crc_m = m[2]  # eax = SING durum/CRC
    crc_s = crc(baytlar(st, ln))
    ok = (crc_m == crc_s)
    es += ok; fz += (not ok)
    sonuc.append((i, m[0], st, ln, crc_m, crc_s, ok))
print(f"\nSING makine-CRC ↔ statik (paketli): {es}/{es+fz} eşleşme")
if fz:
    print("farklılar:")
    for i, mi, st, ln, cm, cs, ok in sonuc:
        if not ok:
            print(f"  seg{i}: 0x{st:08x} ({ln}B) makine=0x{cm:08x} statik=0x{cs:08x} Δ=0x{cm^cs:08x}")
# ilk/son
print("\nilk 3 + son 3:")
for i, mi, st, ln, cm, cs, ok in sonuc[:3] + sonuc[-3:]:
    print(f"  seg{i}: 0x{st:08x} ({ln:>7,}B) makine=0x{cm:08x} statik=0x{cs:08x} {'✓' if ok else '✗'}")
json.dump([(i, mi, hex(st), ln, hex(cm)) for i, mi, st, ln, cm, cs, ok in sonuc],
          open('/home/z/my-project/work/v380/v401_sing_segment_crc203.json', 'w'))
print("→ v401_sing_segment_crc203.json")
