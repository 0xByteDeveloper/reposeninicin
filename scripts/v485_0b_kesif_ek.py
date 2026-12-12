#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V485 · kesif-ek — (A) PE bölüm tablosu; (B) havuz-dışı CYCLE bölgelerinin kimliği;
(C) LEXAR çapası sayfa 0x1017fe38'de hangi l2'yi veriyor — DESKTOP-S ile karşılaştır.
"""
import struct, re, json

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])

# --- (A) bölüm tablosu ---
e_lfanew = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, e_lfanew+6)[0]
optsz = struct.unpack_from('<H', data, e_lfanew+20)[0]
imagebase = struct.unpack_from('<I', data, e_lfanew+24+28)[0]
print(f"ImageBase={hex(imagebase)} bölümler={nsec}")
secs = []
for k in range(nsec):
    off = e_lfanew + 24 + optsz + 40*k
    ad = data[off:off+8].rstrip(b'\x00').decode(errors='replace')
    vsz, va, rsz, raw = struct.unpack_from('<IIII', off and data and (e_lfanew+24+optsz+40*k)+8 or 0, data[off:off+40]) if False else struct.unpack_from('<IIII', data, off+8)
    secs.append((ad, va, vsz, raw, rsz))
    print(f"  {ad:10s} VA={hex(imagebase+va)} vsize={hex(vsz)} raw={hex(raw)} rsz={hex(rsz)}")

def hangi_bolum(off):
    for ad, va, vsz, raw, rsz in secs:
        if raw <= off < raw+rsz: return ad
    return '?'

# --- (B) havuz-dışı CYCLE bölgeleri ---
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
DVA, DRAW = 0x1017a000, 0xaade00
pool_aralik = []
for s in sf['sayfalar']:
    pva = s['pool_va']
    pool_aralik.append((pva - DVA + DRAW, pva - DVA + DRAW + len(bytes.fromhex(s['pool']))))
def havuzda_mi(o):
    return any(a <= o < b for a, b in pool_aralik)

yerler = [m.start() for m in re.finditer(re.escape(CYCLE), data)]
dis = [o for o in yerler if not havuzda_mi(o)]
print(f"\n(B) havuz-dışı CYCLE: {len(dis)} adet")
kimlik = {}
for o in dis:
    b = hangi_bolum(o)
    kimlik.setdefault(b, []).append(o)
for b, lst in kimlik.items():
    print(f"  {b}: {len(lst)} adet — ilk {hex(lst[0])} son {hex(lst[-1])}")

# .rdata'daki bölge yapısı: ilk 3'ünün çevresini hex-dump
for o in dis[:3]:
    b = hangi_bolum(o)
    print(f"\n  --- çevre {hex(o)} ({b}) ---")
    chunk = data[o-48:o+48]
    for r in range(0, len(chunk), 16):
        satir = chunk[r:r+16]
        print(f"   {hex(o-48+r)}: {satir.hex(' ')}  {''.join(chr(c) if 32<=c<127 else '.' for c in satir)}")

# --- (C) LEXAR sayfası 0x1017fe38, faz=5 l2 segmentleri; iki S ile karşılaştır ---
sayfalar = {s['va']: s for s in sf['sayfalar']}
def l2faz(poolhex, f):
    pool = bytes.fromhex(poolhex)
    return bytes(b ^ CYCLE[(p+f)%8] for p, b in enumerate(pool))

S_v481 = {'-':0x75,'D':0x25,'E':0x24,'K':0x2d,'M':0x09,'N':0x26,'O':0x4e,'P':0x41,
          'S':0x30,'T':0x22,'a':0x10,'b':0x13,'d':0x23,'e':0x07,'l':0x20,'m':0x3f,
          'n':0x19,'o':0x37,'s':0x03,'t':0x33}
S_lexar = {'N':0x26,'a':0x10,'m':0x3f,'e':0x07,'M':0x09,'o':0x37,'b':0x13,'s':0x03,
           'A':0x2f,'E':0x06,'L':0x15,'R':0x17,'X':0x20}
for va in (0x1017fe38, 0x1017ef64, 0x1018283c, 0x1017f3e4, 0x10181664, 0x101817b8):
    s = sayfalar.get(va)
    if not s: print(f"{hex(va)}: yok"); continue
    print(f"\n(C) sayfa {hex(va)} xx={hex(s['xx'])} pool_len={len(bytes.fromhex(s['pool']))}")
    for f in (0, 1, 5):
        l2 = l2faz(s['pool'], f)
        segs = [x for x in re.split(b'\x00+', l2) if len(x) >= 3]
        print(f"  faz={f}: {len(segs)} segment")
        for seg in segs[:8]:
            c481 = ''.join(next((k for k,v in S_v481.items() if v==b), '·') if b in S_v481.values() else '□' for b in seg)
            clex = ''.join(next((k for k,v in S_lexar.items() if v==b), '·') if b in S_lexar.values() else '□' for b in seg)
            print(f"    {seg.hex(' ')} | V481-S: {c481!r} | LEXAR-S: {clex!r}")
