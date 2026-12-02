#!/usr/bin/env python3
"""V380 Analiz F: geçiş fazı (#127.45M-#128.05M) tam haritası.
  F1) tüm ASCII word-yazımları (başka dize çözümleri avı)
  F2) yazar-EIP dizisi yapısı (yeni döngüler? periyotlar?)
  F3) yığın dökümünde diğer UTF-16 diziler
"""
import json, re
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yw = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))

# F1: ASCII word yazımları (geçiş fazı dahil tüm pencere)
print("F1) ASCII değerli WORD yazmaları (0x2f6000+, zaman sırası):")
kayit = []
for insn, ad, sz, v, e in yw:
    a, val = int(ad, 16), int(v, 16)
    if sz == 2 and 0x2f6000 <= a < 0x2fa000 and 0x20 <= val < 0x7f:
        kayit.append((int(insn), a, val))
print(f"   toplam {len(kayit)} yazma")
# adres-küme bazlı grupla (ardışık adresler = tampon)
tamponlar = []
for insn, a, v in sorted(kayit):
    if tamponlar and a - tamponlar[-1][-1][1] <= 4:
        tamponlar[-1].append((insn, a, v))
    else:
        tamponlar.append([(insn, a, v)])
for tb in tamponlar:
    metin = ''.join(chr(v) for _, _, v in tb)
    print(f"   #{tb[0][0]:,}-#{tb[-1][0]:,}: {tb[0][1]:#x}-{tb[-1][1]:#x} ({len(tb)} karakter): {metin[:90]!r}")

# F2: geçiş fazı yazar-EIP yapısı — periyot ara
g = [r for r in kl if 127_470_000 <= r[0] <= 128_050_000]
eips = [r[1] for r in g]
print(f"\nF2) geçiş fazı yazarları: {len(g):,}  #{g[0][0]:,} → #{g[-1][0]:,}")
print(f"    benzersiz yazar-EIP: {len(set(eips))}")
# ilk 400'lük imzanın tekrarları
if len(eips) > 800:
    hedef = tuple(eips[:200])
    tekrar = [i for i in range(200, len(eips) - 200) if tuple(eips[i:i+200]) == hedef]
    print(f"    ilk-200 imza tekrarları: {len(tekrar)} (periyot adayları: {[tekrar[i+1]-tekrar[i] for i in range(min(5, len(tekrar)-1))]})")

# EBX evrimi: geçiş fazında anahtar akışı (artık serbest)
ebx_dizi = [r[2] for r in g]
print(f"    EBX ilk {ebx_dizi[0]:#x}, son {ebx_dizi[-1]:#x}")

# F3: yığın dökümünde TÜM UTF-16 dizileri tara
data = open(f'{WORK}/v378/v378a_olay_yigin.bin', 'rb').read()
print(f"\nF3) yığın dökümünde UTF-16LE dizileri (>=6 karakter):")
i = 0
bulunan = []
while i < len(data) - 12:
    if 0x20 <= data[i] < 0x7f and data[i+1] == 0:
        j = i
        while j < len(data) - 2 and 0x20 <= data[j] < 0x7f and data[j+1] == 0:
            j += 2
        if (j - i) >= 12:
            metin = data[i:j].decode('utf-16le')
            bulunan.append((0x2f6000 + i, metin))
            i = j
        else:
            i += 2
    else:
        i += 1
for ad, m in bulunan:
    print(f"   {ad:#x}: {m[:120]!r}")
