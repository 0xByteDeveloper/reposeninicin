#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-1d: MOB 197 SEGMENT CRC — FİNAL TABLO (paketli dosya, makine doğrulamalı).
seg137 düzeltmesi: PE-başlık segmenti PAKETLİ baytlardan (emülatörün eşlediği)
hesaplanmalı — UNPACKED'in bölüm-tablosu RSZ/RA farkları (16 bayt) yanlış CRC
veriyordu. Çıktı: v401_mob_segment_crc197_final.json (süpürme sırası)."""
import json, struct

PK = open('/home/z/my-project/work/binaries/metin2-mobware-v3.dll', 'rb').read()
BASE = 0x10000000
pe = struct.unpack_from('<I', PK, 0x3C)[0]
ns = struct.unpack_from('<H', PK, pe + 6)[0]
opt = struct.unpack_from('<H', PK, pe + 20)[0]
st0 = pe + 24 + opt
SS = [(PK[st0+40*k:st0+40*k+8].decode(errors='replace').rstrip('\x00'),
       *struct.unpack_from('<IIII', PK, st0 + 40*k + 8)) for k in range(ns)]
def baytlar(va, uz):
    rva = va - BASE
    if 0 <= rva < 0x400: return PK[rva:rva+uz]
    for nm, vsz, sva, rsz, ra in SS:
        if sva <= rva < sva + max(vsz, rsz):
            o = rva - sva
            var = PK[ra+o:ra+min(rsz, o+uz)] if o < rsz else b''
            return (var + b'\x00' * uz)[:uz]
    return b'\x00' * uz
TAB = [0]*256
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    TAB[i] = c
def crc(data):
    s = 0
    for b in data:
        s = (s >> 8) ^ TAB[(b ^ s) & 0xFF]
    return (~s) & 0xFFFFFFFF

segler = json.load(open('/tmp/v401_repo/mob_segment_listesi.json'))
out, es = [], 0
mach = json.load(open('/home/z/my-project/work/v380/v401a_magaza_ebps.json'))
for i, r in enumerate(segler):
    st, ln = int(r[2], 16), int(r[5], 16)
    c = crc(baytlar(st, ln))
    m = mach[i][4]
    es += (c == m)
    out.append({'sira': i, 'insn': r[0], 'bas': hex(st), 'uz': ln, 'crc': hex(c),
                'makine': hex(m), 'eslesti': c == m})
print(f"MOB 197 segment CRC (paketli): {es}/197 makine ile EŞLEŞTİ")
json.dump(out, open('/home/z/my-project/work/v380/v401_mob_segment_crc197_final.json', 'w'), indent=1)
# istatistik
toplam = sum(o['uz'] for o in out)
print(f"toplam süpürülen: {toplam:,} bayt · segment uzunluk min/ort/maks: "
      f"{min(o['uz'] for o in out)}/{toplam//len(out)}/{max(o['uz'] for o in out)}")
print("→ v401_mob_segment_crc197_final.json")
