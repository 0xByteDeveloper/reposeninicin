# -*- coding: utf-8 -*-
# V493-c: Verdict formül sabitlerinin imaj içi parmak izi taraması
# SING borusu: D XOR k -> +0x3e393ae? dogru: +0x3e3939ae, ^0x1c005f1f, +0x69c66569, rol24
# MOB borusu: sub 0x4b994f98, rol1, not, cmp 0x5c454bb9, neg, add 0x68d63ccd, not, dec
import struct

def tara(yol, sabitler, ad):
    d = open(yol, "rb").read()
    print("\n=== %s (%d bayt) ===" % (ad, len(d)))
    for ad_, sabit in sabitler:
        pat = struct.pack("<I", sabit)
        hits = []
        s = 0
        while True:
            i = d.find(pat, s)
            if i < 0: break
            hits.append(i)
            s = i + 1
            if len(hits) > 40: break
        print("  0x%08x (%s): %d yerde:" % (sabit, ad_, len(hits)), [hex(h) for h in hits[:12]])

SING = "/home/z/my-project/work/binaries/Singularity.vmp.dll"
MOB  = "/home/z/my-project/work/binaries/metin2-mobware-v3.dll"
MOBU = "/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll"

tara(SING, [("SING add1", 0x3e3939ae), ("SING xor1", 0x1c005f1f), ("SING add2", 0x69c66569)], "Singularity.vmp.dll (PAKETLI)")
tara(MOB,  [("MOB sub1", 0x4b994f98), ("MOB cmp1", 0x5c454bb9), ("MOB add1", 0x68d63ccd)], "metin2-mobware-v3.dll (PAKETLI)")
tara(MOBU, [("MOB sub1", 0x4b994f98), ("MOB cmp1", 0x5c454bb9), ("MOB add1", 0x68d63ccd), ("MOB hash2tbl", 0x10572628)], "metin2-mobware-v3.UNPACKED.dll")

# yogunluk analizi: iki sabit ayni 256-bayt pencerede mi? (verdict boru bir arada)
def yakin(d, sabitler, pencere=256):
    pozlar = []
    for sabit in sabitler:
        pat = struct.pack("<I", sabit)
        s = 0
        while True:
            i = d.find(pat, s)
            if i < 0: break
            pozlar.append((i, sabit))
            s = i + 1
    pozlar.sort()
    # kumeleme
    for i, (p, s) in enumerate(pozlar):
        kume = [q for q, sq in pozlar if abs(q - p) <= pencere]
        if len(set(sq for _, sq in [(q, sq) for q, sq2 in [(x, y) for x, y in pozlar if abs(x-p)<=pencere] for sq2 in [sq2]]) ) >= 2:
            pass
    return pozlar

print("\n=== MOB PAKETLI: sub1+cmp1+add1 ayni bolgede mi? ===")
d = open(MOB, "rb").read()
A = [i for i in range(len(d)) if d[i:i+4] == struct.pack("<I", 0x4b994f98)]
B = [i for i in range(len(d)) if d[i:i+4] == struct.pack("<I", 0x5c454bb9)]
C = [i for i in range(len(d)) if d[i:i+4] == struct.pack("<I", 0x68d63ccd)]
print("sub:", [hex(x) for x in A[:10]], "cmp:", [hex(x) for x in B[:10]], "add:", [hex(x) for x in C[:10]])
# PE RVA'ya cevir (paketli MOB PE parse)
import struct as st
lf = st.unpack_from("<I", d, 0x3C)[0]
nsec = st.unpack_from("<H", d, lf+6)[0]
opt = st.unpack_from("<H", d, lf+20)[0]
imgbase = st.unpack_from("<I", d, lf+24+28)[0]
so = lf+24+opt
secs = []
for i in range(nsec):
    nm = d[so:so+8].rstrip(b"\0").decode("latin1"); vsz, va, rsz, ro = st.unpack_from("<IIII", d, so+8)
    secs.append((nm, va, vsz, ro, rsz)); so += 40
print("PAKETLI MOB bolumler:", [(n, hex(imgbase+v)) for n, v, _, _, _ in secs])
def off2rva(off):
    for nm, va, vsz, ro, rsz in secs:
        if ro <= off < ro+rsz: return va + (off-ro)
    return None
for liste, adt in [(A, "sub 0x4b994f98"), (B, "cmp 0x5c454bb9"), (C, "add 0x68d63ccd")]:
    print(adt, "->", [(hex(o), hex(off2rva(o) or 0)) for o in liste[:8]])

print("\n=== SING PAKETLI: uc sabit RVA ===")
d2 = open(SING, "rb").read()
lf2 = st.unpack_from("<I", d2, 0x3C)[0]
nsec2 = st.unpack_from("<H", d2, lf2+6)[0]
opt2 = st.unpack_from("<H", d2, lf2+20)[0]
imgbase2 = st.unpack_from("<I", d2, lf2+24+28)[0]
so2 = lf2+24+opt2
secs2 = []
for i in range(nsec2):
    nm = d2[so2:so2+8].rstrip(b"\0").decode("latin1"); vsz, va, rsz, ro = st.unpack_from("<IIII", d2, so2+8)
    secs2.append((nm, va, vsz, ro, rsz)); so2 += 40
print("PAKETLI SING bolumler:", [(n, hex(imgbase2+v)) for n, v, _, _, _ in secs2])
def off2rva2(off):
    for nm, va, vsz, ro, rsz in secs2:
        if ro <= off < ro+rsz: return va + (off-ro)
    return None
for sabit, adt in [(0x3e3939ae, "add1"), (0x1c005f1f, "xor1"), (0x69c66569, "add2")]:
    pat = st.pack("<I", sabit)
    hits = []
    s = 0
    while True:
        i = d2.find(pat, s)
        if i < 0: break
        hits.append(i); s = i+1
        if len(hits) > 20: break
    print("%s 0x%08x: %d yerde ->" % (adt, sabit, len(hits)), [(hex(o), hex(off2rva2(o) or 0)) for o in hits[:10]])
