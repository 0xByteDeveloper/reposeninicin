#!/usr/bin/env python3
"""V501 — loader .rdata string havuzunun tam dökümü (dosyadan, lokal).
UNPACKED loader'ın .rdata bölümündeki tüm ASCII+UTF16 stringleri offsetleriyle listeler."""
import struct, sys

YOL = '/home/z/my-project/download/metin2-mobware-v3-loader.UNPACKED.exe'
ham = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', ham, 0x3C)[0]
assert ham[pe:pe+4] == b'PE\0\0'
makine = struct.unpack_from('<H', ham, pe+4)[0]
nsec = struct.unpack_from('<H', ham, pe+6)[0]
opt = pe + 24
magic = struct.unpack_from('<H', ham, opt)[0]
soh = struct.unpack_from('<H', ham, pe + 20)[0]
sec_tab = pe + 24 + soh
bolumler = []
for i in range(nsec):
    off = sec_tab + 40 * i
    ad = ham[off:off+8].rstrip(b'\0').decode('latin-1')
    vsize, vaddr, rsize, roff = struct.unpack_from('<IIII', ham, off+8)
    bolumler.append((ad, vaddr, vsize, roff, rsize))
    print(f'bolum {ad:10} VA={vaddr:08x} boy={vsize:#x} dosya={roff:#x}+{rsize:#x}')

def dize(ham, baz, boy, kod, minum):
    out = []
    i = 0
    while i < boy:
        j = i
        while j < boy:
            b = ham[baz+j]
            if b == 0 or b < 32 or b >= 127:
                break
            j += 1
        if j - i >= minum:
            out.append((i, ham[baz+i:baz+j].decode('ascii', 'replace')))
        i = j + 1
    return out

hedef = None
for ad, va, vs, ro, rs in bolumler:
    if ad == '.rdata':
        hedef = (va, vs, ro, rs)
        break
va, vs, ro, rs = hedef
print(f'\n=== .rdata VA={va:08x} boy={vs:#x} — ASCII dize sayisi ===')
# ASCII
a = dize(ham, ro, rs, 'a', 5)
# UTF16
u = []
i = 0
while i < rs - 4:
    j = i; ok = True; n = 0
    while j + 1 < rs:
        c = ham[ro+j] | (ham[ro+j+1] << 8)
        if c == 0:
            break
        if c < 32 or c > 126:
            ok = False; break
        j += 2; n += 1
    if ok and n >= 5:
        u.append((i, ham[ro+i:ro+j].decode('utf-16-le')))
    i += 2 if j <= i else 2
birlesik = [(off, s, 'A') for off, s in a] + [(off, s, 'U') for off, s in u]
birlesik.sort()
print(f'ASCII={len(a)} UTF16={len(u)} TOPLAM={len(birlesik)}\n')
for off, s, k in birlesik:
    print(f'{k} .rdata+{off:#06x} VA={va+off:08x} | {s[:180]}')
