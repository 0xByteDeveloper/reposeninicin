#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-3: İÇERİK-FARKI TESTİ — süpürme-öncesi bellek ↔ dosya.
v401a_imgfull_500000.bin (süpürme #583,264'ten önce) ↔ beklenen imaj:
PE-başlık/.retard1/.reloc/.rsrc = PAKETLİ dosya baytları · .retard0 = UNPACKED
enjeksiyonu · .text/.rdata/.data = sıfır. Farklı baytlar = süpürmenin CRC'lediği
bölgedeyseler ZEHİR ADAYI (IAT shim doldurmaları dahil)."""
import struct, sys

DUMP = sys.argv[1] if len(sys.argv) > 1 else '/home/z/my-project/work/v378/v401a_imgfull_500000.bin'
ETIKET = sys.argv[2] if len(sys.argv) > 2 else 'süpürme-öncesi'
mem = open(DUMP, 'rb').read()
PK = open('/home/z/my-project/work/binaries/metin2-mobware-v3.dll', 'rb').read()
UP = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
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

SP = secs(PK)
beklenen = bytearray(0xC03000)
# PE başlık: paketli ilk 0x400
beklenen[0:0x400] = PK[:0x400]
bolum_kaynak = {}
for nm, va, vsz, rsz, ra in SP:
    lo, hi = va, min(va + max(vsz, rsz), 0xC03000)
    if rsz > 0:
        beklenen[lo:hi] = PK[ra:ra+(hi-lo)]
        bolum_kaynak[(lo, hi)] = (nm, 'packed')
    else:
        bolum_kaynak[(lo, hi)] = (nm, 'sıfır-sanal')
# .retard0: UNPACKED enjeksiyonu (uza0_enjekte — V372h)
for nm, va, vsz, rsz, ra in secs(UP):
    if nm == '.retard0':
        lo, hi = va, min(va + vsz, 0xC03000)
        beklenen[lo:hi] = UP[ra:ra+(hi-lo)][:hi-lo]
        bolum_kaynak[(lo, hi)] = (nm, 'unpacked-enjeksiyon')

print(f"döküm: {DUMP} ({ETIKET}) · {len(mem):,} bayt")
print(f"beklenen imaj kuruldu (PE+retard1+reloc+rsrc=paketli · retard0=unpacked-enjeksiyon)\n")

# segment listesi (V377 — süpürmenin CRC'lediği aralıklar)
import json
seg_list = json.load(open('/tmp/v401_repo/mob_segment_listesi.json'))
crc_aralik = set()
for r in seg_list:
    st, ln = int(r[2], 16), int(r[5], 16)
    for i in range(ln):
        crc_aralik.add(st + i - BASE)
print(f"CRC kapsamı: {len(crc_aralik):,} bayt (197 segment)")

# TÜM farklar
farklar = [i for i in range(0xC03000) if mem[i] != beklenen[i]]
print(f"toplam farklı bayt: {len(farklar):,}")

# bölgelere ayır
kumeler = []
for i in farklar:
    if kumeler and i <= kumeler[-1][1] + 1:
        kumeler[-1][1] = i
    else:
        kumeler.append([i, i])
print(f"fark kümesi sayısı: {len(kumeler)}")
crc_fark = 0
crc_kumeler = []
for lo, hi in kumeler:
    ic = sum(1 for i in range(lo, hi+1) if i in crc_aralik)
    if ic:
        crc_fark += ic
        crc_kumeler.append((lo, hi, ic))
print(f"\n*** CRC KAPSAMINDA FARKLI BAYT: {crc_fark} ***")
for lo, hi, ic in crc_kumeler[:30]:
    va = BASE + lo
    print(f"  [0x{va:08x}-0x{BASE+hi:08x}] {hi-lo+1} bayt ({ic} CRC'de)")
    print(f"    bellek: {mem[lo:lo+16].hex()}")
    print(f"    dosya : {bytes(beklenen[lo:lo+16]).hex()}")

# bölüm sınıflandırması (CRC dışı farklar)
print(f"\nCRC-DIŞI farkların bölüm dağılımı:")
from collections import Counter
bol = Counter()
dis = 0
for lo, hi in kumeler:
    for i in range(lo, hi+1):
        if i not in crc_aralik:
            dis += 1
            va = i
            for (blo, bhi), (nm, kaynak) in bolum_kaynak.items():
                if blo <= va < bhi:
                    bol[nm] += 1
                    break
            else:
                bol['(imaj-sonu-pad)'] += 1
print(f"  CRC-dışı toplam: {dis:,} · {dict(bol)}")
