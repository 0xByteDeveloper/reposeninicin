#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1j: DÖNÜŞ DEĞERİ YUTULMASI KANITI — 0x2f710c yuvasının yazma/okuma
zaman çizelgesi. API dönüşü (0x1d/1/1) yuvaya yazıldıktan sonra İLK OKUMADAN
ÖNCE üzerine yazılıyor mu? (yazılırsa: dönüş değeri HİÇ tüketilmedi = kanal ölü)"""
import json

WORK = '/home/z/my-project/work'
sw = json.load(open(f'{WORK}/v378/v403a_son_yazma.json'))
sr = json.load(open(f'{WORK}/v378/v403a_son_okuma.json'))

YUVA = 0x2f710c
print(f"=== YUVA 0x{YUVA:08x} YAZMA/OKUMA ZAMAN ÇİZELGESİ ===\n")

# tüm yazma ve okuma olaylarını birleştir, zamana göre sırala
olaylar = []
for w in sw:
    if int(w[1], 16) == YUVA:
        olaylar.append((w[0], 'YAZ', int(w[3], 16), int(w[4], 16)))
for r in sr:
    # son_okuma formatı: (n, hex(addr), hex(value), hex(eip)) — 4 alan
    try:
        if int(r[1], 16) == YUVA:
            val = int(r[2], 16)
            eip = int(r[3], 16) if len(r) > 3 else 0
            olaylar.append((r[0], 'OKU', val, eip))
    except (ValueError, IndexError):
        continue
olaylar.sort()

print(f"toplam {len(olaylar)} olay\n")

# API yazma anları
API_YAZILAR = {127_477_358: ('GMFNW-2', 0x1d), 128_029_206: ('GPWS', 1),
               128_042_717: ('GWOI', 1)}
for n_api, (ad, deger) in sorted(API_YAZILAR.items()):
    # API yazmasından sonraki ilk 5 olay
    sonraki = [o for o in olaylar if o[0] >= n_api][:6]
    print(f"--- {ad} dönüşü 0x{deger:x} @#{n_api:,} → sonraki olaylar:")
    for n, tip, val, eip in sonraki:
        isaret = ''
        if n == n_api and tip == 'YAZ':
            isaret = f'  ← {ad} dönüşü'
        elif tip == 'YAZ' and n > n_api:
            # API yazısından sonraki İLK yazma = üzerine yazma
            isaret = '  ← ÜZERİNE YAZMA'
        print(f"  #{n:>11,}  {tip}  değer 0x{val:08x}  eip 0x{eip:08x}{isaret}")
    # değer 0x1d/1'in OKUNDUĞU bir an var mı? (API yazısı ile üzerine yazma arası)
    ilk_uzeri = next((o for o in olaylar if o[0] > n_api and o[1] == 'YAZ'), None)
    if ilk_uzeri:
        aradaki_okuma = [o for o in olaylar if n_api < o[0] < ilk_uzeri[0] and o[1] == 'OKU']
        print(f"  → üzerine yazma #{ilk_uzeri[0]:,} (0x{ilk_uzeri[2]:08x});"
              f" aradaki okuma: {len(aradaki_okuma)}")
        for o in aradaki_okuma:
            print(f"      OKU #{o[0]:,} değer 0x{o[2]:08x} "
                  f"{'★ DÖNÜŞ TÜKETİLDİ!' if o[2] == deger else '(farklı değer — zaten üzerine yazılmış)'}")
    print()

# GMFNW-1 için: REGRING penceresi dışı (#120,550,965) — yazma ringinde ara
print("=== GMFNW-1 DÖNÜŞÜ (#120,550,965 civarı yuva olayları) ===")
gmfnw1 = [o for o in olaylar if 120_550_950 <= o[0] <= 120_551_100]
for n, tip, val, eip in gmfnw1[:14]:
    print(f"  #{n:>11,}  {tip}  değer 0x{val:08x}  eip 0x{eip:08x}")
