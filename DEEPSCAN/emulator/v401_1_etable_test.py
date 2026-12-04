#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-1: 197 SEGMENT CRC32 ↔ E-TABLOSU EŞLEŞMESİ (Y70'un "hiçbiri eşleşmiyor"
bulgusunun düz-CRC32 ile yeniden-testi — V400'ün anahtar-iptal keşfinden sonra).
E-tablolar (Y70): MOB tablo-1 @RVA 0x6cf710 (K3=0xd3406c50) · tablo-2 @RVA 0x6d1ee0
(K2=0xf974f27c) · SING tablo @RVA 0x7284aa ("gerçek beklenen değerler").
Test: E girişleri (ham / ^K / ~) ↔ 197 gerçek segment CRC'sı.
"""
import json, struct

MOB = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
SING = open('/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll', 'rb').read()
BASE = 0x10000000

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

SMOB = secs(MOB); SSING = secs(SING)

def va2off(f, S, va):
    rva = va - BASE
    if 0 <= rva < 0x400:      # PE başlık — dosyanın başında
        return rva
    for nm, sva, vsz, rsz, ra in S:
        if sva <= rva < sva + max(vsz, rsz):
            if rva - sva < rsz:
                return ra + (rva - sva)
            return None        # sanal kuyruk (rsz dışı) — dosyada yok
    return None

def rd(f, S, va, n):
    o = va2off(f, S, va)
    return f[o:o+n] if o is not None else b''

TAB = [0]*256
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    TAB[i] = c

def crc_seg(f, S, start, n):
    o = va2off(f, S, start)
    data = f[o:o+n]
    s = 0
    for b in data:
        s = (s >> 8) ^ TAB[(b ^ s) & 0xFF]
    return (~s) & 0xFFFFFFFF

# ---- 197 segment CRC ----
d = json.load(open('/tmp/v401_repo/mob_segment_listesi.json'))
crcs = []
for r in d:
    st, ln = int(r[2],16), int(r[5],16)
    crcs.append((r[0], st, ln, crc_seg(MOB, SMOB, st, ln)))
print(f"197 segment CRC hesaplandı · örnekler:")
for insn, st, ln, c in crcs[:3] + crcs[-3:]:
    print(f"  0x{st:08x} ({ln:>7,} B) → 0x{c:08x}")
json.dump([(i, hex(s), l, hex(c)) for i, s, l, c in crcs],
          open('/home/z/my-project/work/v380/v401_segment_crc197.json', 'w'))

# ---- E-tablo ham dökümü ----
print("\n=== E-TABLO-1 @VA 0x106cf710 (ilk 64 dword) ===")
t1 = struct.unpack('<64I', rd(MOB, SMOB, 0x106cf710, 256))
for i in range(0, 64, 4):
    print('  ', ' '.join(f'{t1[j]:08x}' for j in range(i, i+4)))
print("\n=== E-TABLO-2 @VA 0x106d1ee0 (ilk 64 dword) ===")
t2 = struct.unpack('<64I', rd(MOB, SMOB, 0x106d1ee0, 256))
for i in range(0, 64, 4):
    print('  ', ' '.join(f'{t2[j]:08x}' for j in range(i, i+4)))

# ---- eşleşme testleri ----
K3, K2 = 0xd3406c50, 0xf974f27c
crc_set = {c for _, _, _, c in crcs}
crc_list = [c for _, _, _, c in crcs]

def match_test(vals, etiket):
    ham = k3 = k2 = inv = 0
    for v in vals:
        if v in crc_set: ham += 1
        if (v ^ K3) in crc_set: k3 += 1
        if (v ^ K2) in crc_set: k2 += 1
        if (~v) & 0xFFFFFFFF in crc_set: inv += 1
    print(f"  {etiket}: ham={ham} ^K3={k3} ^K2={k2} ~={inv} (toplam {len(vals)} giriş)")

print("\n=== EŞLEŞME TESTİ (197 gerçek CRC'ye karşı) ===")
match_test(t1, 'tablo-1 (64)')
match_test(t2, 'tablo-2 (64)')
# geniş tarama: tablo-1 bölgesinden 512 dword
t1x = struct.unpack('<512I', rd(MOB, SMOB, 0x106cf710, 2048))
match_test(t1x, 'tablo-1 (512)')
t2x = struct.unpack('<512I', rd(MOB, SMOB, 0x106d1ee0, 2048))
match_test(t2x, 'tablo-2 (512)')
# SING tablosu
ts = struct.unpack('<512I', rd(SING, SSING, 0x107284aa, 2048))
match_test(ts, 'SING tablo (512)')
print("\nSING tablo ilk 32 dword:")
for i in range(0, 32, 4):
    print('  ', ' '.join(f'{ts[j]:08x}' for j in range(i, i+4)))
