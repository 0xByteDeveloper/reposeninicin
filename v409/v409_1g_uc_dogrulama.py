#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-1g: ÜÇ DOĞRULAMA.
(1) S13 akışı ile 2.364-B CRC geçidi iç içe mi? (CRC-opcode hipotezi)
(2) akış baytları statik dosyada mı? (OKP değerleri vs dosya baytları)
(3) [0x106f10dc+) CRC tanımlayıcı tablosu — statik çözüm + 161 yazımla eşleşme.
"""
import json
import struct

UP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
data = open(UP, 'rb').read()
pe_off = struct.unpack('<I', data[0x3c:0x40])[0]
nsec = struct.unpack('<H', data[pe_off+6:pe_off+8])[0]
opt_size = struct.unpack('<H', data[pe_off+0x14:pe_off+0x16])[0]
sec0 = pe_off + 0x18 + opt_size
secs = []
for i in range(nsec):
    o = sec0 + i*40
    vsz, va, rsz, ro = struct.unpack('<IIII', data[o+8:o+24])
    secs.append((va, vsz, ro, rsz))

def va2off(va):
    rva = va - BASE
    for sva, vsz, ro, rsz in secs:
        if sva <= rva < sva + max(vsz, rsz):
            return ro + (rva - sva)
    return None

def dosya_bayt(va, n):
    off = va2off(va)
    return data[off:off+n] if off is not None else b''

# --- (2) akış baytları statik mi? ---
op = json.load(open('/home/z/my-project/work/v390/v409k1_oku_pencere.json'))
def R(x):
    return int(x, 16) if isinstance(x, str) else x

print('=== (2) AKIŞ BAYTLARI: STATİK vs ÇALIŞMA-ANI ===')
for ad, bas in [('S1', 0x106ea6aa), ('S15', 0x106f0ae8), ('S4', 0x10b8bfd6)]:
    # OKP'den bu akışın okunan (addr,size,val) kayıtları
    kayit = [(R(x[1]), x[2], R(x[3])) for x in op
             if bas <= R(x[1]) < bas + 0x600 and x[0] < 600000]
    eslesme = 0
    toplam = 0
    for a, s, v in kayit[:120]:
        fb = dosya_bayt(a, s)
        if len(fb) < s:
            continue
        fv = int.from_bytes(fb, 'little')
        toplam += 1
        if fv == v:
            eslesme += 1
    print(f'  {ad} [0x{bas:08x}+): {eslesme}/{toplam} bayt statik dosyayla aynı')

# --- (1) S13 çift zamanlaması vs CRC geçidi ---
print('\n=== (1) S13 ÇİFT ZAMANLAMASI vs CRC GEÇİDİ (#474,234+) ===')
# S13 çiftleri: OKP'de (1B@a, 4B@a+1) desenli okumalar 0x10bc3152+
svm_oku = [x for x in op if x[4] != '0x10721d6d' and 473000 <= x[0] <= 522000]
cift_insn = []
i = 0
while i < len(svm_oku) - 1:
    a, b = svm_oku[i], svm_oku[i+1]
    if a[2] == 1 and b[2] == 4 and R(b[1]) == R(a[1]) + 1:
        cift_insn.append(a[0])
        i += 2
    else:
        i += 1
crc_oku = [x[0] for x in op if x[0] == x[0] and 470000 <= x[0] <= 525000
           and R(x[1]) >= 0x10747efb and R(x[1]) < 0x10748836]
print(f'  S13 çifti: {len(cift_insn)} · CRC-bölge okuması: {len(crc_oku)}')
if crc_oku:
    print(f'  CRC geçidi insn: #{min(crc_oku):,} - #{max(crc_oku):,}')
on = [c for c in cift_insn if c < min(crc_oku)]
ic = [c for c in cift_insn if min(crc_oku) <= c <= max(crc_oku)]
sonra = [c for c in cift_insn if c > max(crc_oku)]
print(f'  çiftler: CRC-öncesi {len(on)} · CRC-SIRASINDA {len(ic)} · CRC-sonrası {len(sonra)}')
if ic:
    print(f'  iç içe çift insn örnekleri: {[f"#{c:,}" for c in ic[:8]]}')

# --- (3) CRC tanımlayıcı tablosu [0x106f10dc+) ---
print('\n=== (3) [0x106f10dc+) STATİK TABLO ÇÖZÜMÜ ===')
tablo_va = 0x106f10dc
dwords = []
for k in range(40):
    b = dosya_bayt(tablo_va + k*4, 4)
    dwords.append(int.from_bytes(b, 'little'))
print('  ilk 40 dword:')
for k in range(0, 40, 4):
    print('   ', ' '.join(f'{dwords[j]:08x}' for j in range(k, min(k+4, 40))))
# dword'lar (başlangıç, uzunluk) çifti mi? imaj-adresleri tarama
adresler = [(k, d) for k, d in enumerate(dwords)
            if 0x10000000 <= d < 0x10c03000]
print(f'  imaj-adresi dword: {len(adresler)}/40')
print('  konumlar:', [(k, hex(d)) for k, d in adresler[:12]])

# v408k2 CRC yazımlarındaki kayıt durumuyla karşılaştır
cw = json.load(open('/home/z/my-project/work/v387/v408k2_crc_write.json'))
print(f'\n  v408k2 CRC yazımı: {len(cw)} · ilki: {cw[0][:5]}')
# ilk yazımın kayıtları (eax..ebp = index 5..12)
print('  ilk yazım yazmaçları:', cw[0][5:])
