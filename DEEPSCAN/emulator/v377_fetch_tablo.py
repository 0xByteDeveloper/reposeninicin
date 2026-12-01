#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2h: X-fetch tablosu (0x1071a6xx) kimliği + hash2 bölgesi + verdict modeli.

1) UNPACKED imajdan 0x1071a600-0x1071aa00 dökümü ↔ kontrol_tablosu 197 segment hash'i
2) mtam6 hash2-setup kayıtları: EAX(len), ECX(ptr) → hash2 bölgesi
3) hash2-final EDX(raw) → imajdan bağımsız hesapla (zlib crc32) → çatlak etkisi
4) verdict-cmp ECX ↔ transform(w,k) modeli
"""
import json, struct, zlib
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
M = 0xFFFFFFFF

pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off is not None and off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None
def img_dwords(va, n):
    off = rva2off(va - BASE)
    return list(struct.unpack_from(f'<{n}I', data, off))

kt = json.load(open('/home/z/my-project/work/v375/kontrol_tablosu.json'))
segs = kt['segments']

# 1) X-fetch tablosu dökümü — 0x1071a600'den 0x1071ac00'e
print("=== 0x1071a600-0x1071a9c0 tablosu (ilk 96 dword) ===")
tab = img_dwords(0x1071a600, 160)
for i in range(0, 96, 8):
    print('  ' + ' '.join(f'{tab[i+j]:08x}' for j in range(8)))

# segment hash sözlükleri
raw2seg = {int(s['raw'], 16): i for i, s in enumerate(segs)}
fin2seg = {int(s['final'], 16): i for i, s in enumerate(segs)}
# tabloda segment hash araması (raw, final, ~, bswap)
def bswap(x): return struct.unpack('<I', struct.pack('>I', x))[0]
hits_raw = [(i, hex(0x1071a600+4*i), raw2seg[v]) for i, v in enumerate(tab) if v in raw2seg]
hits_fin = [(i, hex(0x1071a600+4*i), fin2seg[v]) for i, v in enumerate(tab) if v in fin2seg]
print(f"\ntablo değerlerinden raw-hash eşleşen: {len(hits_raw)} (ilk 10: {hits_raw[:10]})")
print(f"tablo değerlerinden final-hash eşleşen: {len(hits_fin)} (ilk 10: {hits_fin[:10]})")

# fetch okunan ADRESLER ↔ tablo indeksleri (v377a eips)
recs = json.load(open('/home/z/my-project/work/v377/v377a_eips_log.json'))
FETCH = {0x10be1192: 'X1', 0x105b8810: 'X2', 0x107352e4: 'X3', 0x10741c42: 'X4', 0x10b66d03: 'X5'}
print("\n=== X-FETCH EBP KAYNAKLARI (v377a, zaman sırası) ===")
for r in sorted(recs, key=lambda r: r[0]):
    if r[1] in FETCH:
        ebp = r[8]
        idx = (ebp - 0x1071a600) // 4 if 0x1071a600 <= ebp < 0x1071ac00 else None
        val = tab[idx] if idx is not None and idx < len(tab) else None
        print(f"  {FETCH[r[1]]} #{r[0]:,}: EBP=0x{ebp:08x} idx={idx} değer={val and hex(val)} "
              f"EBX(k)=0x{r[2]:08x}" if False else
              f"  {FETCH[r[1]]} #{r[0]:,}: EBP=0x{ebp:08x} idx={idx} EBX(k)=0x{r[3]:08x}")

# 2) mtam6 hash2 + verdict kayıtları
print("\n=== mtam6: HASH2 + VERDICT ===")
recs6 = json.load(open('/home/z/my-project/work/v375/mtam6_eips_log.json'))
for r in recs6:
    insn, eip, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
    if eip == 0x105fddf4:
        print(f"  hash2-setup #{insn:,}: EAX(len)={EAX:#x} ({EAX})  ECX(ptr)=0x{ECX:08x}  EBX=0x{EBX:08x}")
    elif eip == 0x10bca98a:
        print(f"  hash2-lenld #{insn:,}: EAX={EAX:#x} ECX=0x{ECX:08x}")
    elif eip == 0x1060b356:
        print(f"  hash2-FİNAL #{insn:,}: EDX(raw)=0x{EDX:08x}  final=~raw=0x{EDX^M:08x}  EBX=0x{EBX:08x}  ECX=0x{ECX:08x}")
    elif eip == 0x1077055c:
        print(f"  VERDICT-cmp #{insn:,}: ECX=0x{ECX:08x} (0x5c454bb9 ile eşit: {ECX==0x5c454bb9})  EBX=0x{EBX:08x}  EAX=0x{EAX:08x}  EDX=0x{EDX:08x}")
    elif eip == 0x1076bc3e:
        print(f"  tsc-depo1   #{insn:,}: EDX=0x{EDX:08x} EAX=0x{EAX:08x} EBX=0x{EBX:08x}")

# 3) hash2 bölgesinin statik CRC'si (setup EAX/ECX bilinince)
print("\n=== HASH2 BÖLGESİ STATİK CRC DENEMESİ ===")
# setup kaydından sonra doldurulacak
