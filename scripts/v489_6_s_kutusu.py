#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V489 · 6 — S-kutusu keşfi: RVA 0x14e1f8'deki tabloyu UNPACKED dll'den dök,
V488'in kanıtlanmış modeliyle (şifreli=S(metin)⊕CYCLE[VA%8]) doğrula,
bilinen çıpalarla ('%s, %.0fpx' @0x101be2c0/0x101be281) test et."""
import sys, struct
import pefile

UNP = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
PEB = 0x10000000
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]   # V488 kanıtı

pe = pefile.PE(UNP)
tablo = pe.get_data(0x14e1f8, 256)
print('S-TABLOSU @RVA 0x14e1f8 (256 bayt):')
for i in range(0, 256, 16):
    print(f'{i:02x}: ' + ' '.join(f'{b:02x}' for b in tablo[i:i+16]))

# bijektif mi?
if len(set(tablo)) == 256:
    print('\nBIYEKTİF ✓ (256 farklı değer — tam bir S-kutusu)')
else:
    print(f'\nDİKKAT: {256-len(set(tablo))} tekrarlı değer — farklı yorumlanmalı')

# S⁻¹ hesapla
ters = [0]*256
for i, v in enumerate(tablo):
    ters[v] = i

# çıpalar: V488'de kanıtlanmış '%s, %.0fpx' çifti + bilinen ImGui/karakter kanıtları
# VA 0x101be2c0 (faz 0) ve 0x101be281 (faz 1) — şifreli sonek:
#   22 26 35 34 36 3f 01 16 15 14  → düzmetin 's, %.0fpx'
girdi = pe.get_data(0x1be2c0 - 0x10000000, 0)  # (yalnız yapı için)
print('\n--- ÇIPA TESTİ 1: VA 0x101be2c0, şifreli=22 26 35 34 36 3f 01 16 15 14 → beklenen \'s, %.0fpx\' ---')
sif = bytes.fromhex('2226 3534 363f 0116 1514'.replace(' ',''))
beklenen = b's, %.0fpx'[:len(sif)] if len(sif) <= 10 else b's, %.0fpx'
VA = 0x101be2c0
for ad, f in [('tablo[S(x)]', None), ('tablo doğrudan', None)]:
    pass
# üç olası kompozisyon:
sonuclar = {}
for ad, coz_f in [
    ('A: ters[c⊕CYCLE]',      lambda c, va: ters[c ^ CYCLE[va % 8]]),
    ('B: tablo[c⊕CYCLE]',     lambda c, va: tablo[c ^ CYCLE[va % 8]]),
    ('C: ters[c]⊕CYCLE',       lambda c, va: ters[c] ^ CYCLE[va % 8]),
    ('D: tablo[c]⊕CYCLE',      lambda c, va: tablo[c] ^ CYCLE[va % 8]),
]:
    out = bytearray()
    for k, c in enumerate(sif):
        out.append(coz_f(c, VA + k))
    sonuclar[ad] = bytes(out)
    print(f'{ad:26s} → {out!r}')

print('\nBEKLENEN:', b's, %.0fpx'[:len(sif)])
for ad, v in sonuclar.items():
    if v == b's, %.0fpx'[:len(v)]:
        print(f'*** EŞLEŞME: {ad} — MODEL KANITLANDI ***')

# S kutusunun V488'ın 9 kanıtlı çiftiyle tutarlılığı:
kanitli = {'%':0x16, 's':0x34, ',':0x20, ' ':0x21, '.':0x0A, '0':0x0B, 'f':0x37, 'p':0x24, 'x':0x03}
print('\n--- V488 9-çift tutarlılığı (tablo[plain]=cipher mi?) ---')
ok, hata = 0, 0
for ch, cip in kanitli.items():
    if tablo[ch] == cip: ok += 1
    else:
        hata += 1
        print(f'  UYUMSUZ {ch!r}: tablo[{ord(ch)}]={tablo[ch]:02x}, beklenen {cip:02x}')
print(f'UYUMLU: {ok}/9')
