#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-0b: SING VERDICT SİTELERİNİN STATİK AVI.
MOB verdict zinciri (Y74/V400): mov ecx,[esi] (w=statik) → xor ecx,ebx →
sub ecx,0x4b994f98 → rol ecx,1 → not ecx → cmp ecx,0x5c454bb9.
SING muadilleri: (a) aile-sabitleri (0x4b994f98 / 0x5c454bb9) direkt aranır;
(b) bulunamazsa komut-deseni (81 e9 imm32 ... d1 c1 ... f7 d1 ... 81 f9 imm32)
x86 bayt-kalıbıyla taranır; (c) w-slotu: [esi]=statik dword.
İçerik: SING .UzA2 (packed raw == unpacked? önce doğrula)."""
import struct

SP = open('/home/z/my-project/work/binaries/Singularity_final.dll', 'rb').read()
SU = open('/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll', 'rb').read()

def secs(f):
    pe = struct.unpack_from('<I', f, 0x3C)[0]
    nsec = struct.unpack_from('<H', f, pe + 6)[0]
    opt = struct.unpack_from('<H', f, pe + 20)[0]
    st0 = pe + 24 + opt
    out = []
    for k in range(nsec):
        nm = f[st0+40*k:st0+40*k+8].decode(errors='replace').rstrip('\x00')
        vsz, va, rsz, ra = struct.unpack_from('<IIII', f, st0 + 40*k + 8)
        out.append((nm, va, vsz, rsz, ra))
    return out

SS = secs(SP)
print("SING packed bölümleri:")
uz_a2 = None
for nm, va, vsz, rsz, ra in SS:
    print(f"  {nm:8s} VA=0x{va:06x} VSZ=0x{vsz:06x} RSZ=0x{rsz:06x} RA=0x{ra:06x}")
    if nm == '.UzA2':
        uz_a2 = (va, vsz, rsz, ra)
va, vsz, rsz, ra = uz_a2
print(f"\n.UzA2 packed==unpacked raw: {SP[ra:ra+min(rsz,len(SP)-ra)] == SU[ra:ra+min(rsz,len(SU)-ra)]}")

BASE = 0x10000000
blob = SP[ra:ra+rsz]
uz2_lo, uz2_hi = BASE + va, BASE + va + vsz

# (a) aile-sabitleri
for sabit, ad in ((0x4b994f98, 'sub-imm (MOB)'), (0x5c454bb9, 'cmp-imm (MOB)')):
    b = struct.pack('<I', sabit)
    konum = []
    i = blob.find(b)
    while i >= 0 and len(konum) < 20:
        konum.append(BASE + va + i)
        i = blob.find(b, i + 1)
    print(f"\n(a) {ad} 0x{sabit:08x}: {len(konum)} konum: {[hex(k) for k in konum[:10]]}")

# (b) komut-deseni: sub r32,imm32 (81 /5 ib) + yakın rol+not+cmp
# kalıp: 81 e9|e8|f1|f0 xx xx xx xx (sub imm32) — sonra ±64 baytta d1 c1 (rol ecx,1)
#        ve f7 d1 (not ecx) ve 81 f9 xx xx xx xx (cmp ecx,imm32)
print("\n(b) sub imm32 + rol/not/cmp desen taraması:")
aday = []
for i in range(len(blob) - 80):
    if blob[i] == 0x81 and blob[i+1] in (0xe8, 0xe9, 0xf0, 0xf1, 0xf8, 0xf9, 0xc8, 0xc9, 0xd0, 0xd1):
        penc = blob[i:i+72]
        if b'\xd1\xc1' in penc[:48] and b'\xf7\xd1' in penc[:56]:
            j = penc.find(b'\x81\xf9')
            if j >= 0:
                aday.append((BASE + va + i, struct.unpack_from('<I', penc, i - i + j + 2)[0],
                             struct.unpack_from('<I', penc, 2)[0]))
for a, cmp_v, sub_v in aday[:15]:
    print(f"  0x{a:08x}: sub 0x{sub_v:08x} · cmp 0x{cmp_v:08x}")
print(f"  toplam aday: {len(aday)}")

# (c) MOB w-değeri 0xe4af1223 SING'de var mı?
for ad, blob2, nm in ((0xe4af1223, SP, 'SING-packed'), (0xe4af1223, SU, 'SING-unpacked')):
    b = struct.pack('<I', ad)
    i = blob2.find(b)
    ks = []
    while i >= 0 and len(ks) < 8:
        ks.append(i); i = blob2.find(b, i + 1)
    print(f"\n(c) w-değeri 0x{ad:08x} {nm}: {len(ks)} konum (dosya-ofset): {[hex(k) for k in ks[:6]]}")
