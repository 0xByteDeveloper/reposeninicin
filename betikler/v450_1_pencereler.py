#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V450-1: KARAKTER HESAP PENCERELERİ — tur 0-83 tam yazmaç dökümü.

Karakter yazıcı 0x10593048 tur-içi konum +22.033'te. Her tur için
[char_insn − 150, char_insn] penceresi izden çıkarılır:
  1) pencere EIP dizisi turdan tura SABİT mi? (program düzlemi);
  2) hangi KONUMLARDA yazmaç değerleri tura göre değişiyor (veri düzlemi
     konumları) — sayacın hesaba giriş noktası;
  3) sayaç hücrelerinin (0x2f705c = t+1) okunduğu talimat: pencerede
     0x2f705c/0x2f70ec değeriyle eşleşen yazmaç doğuşları;
  4) EDX'in son değer zincirindeki t-bağımlılık: tur-t son 20 EDX değeri.
Çıktı: v450_1_pencereler.json
"""
import gzip
import json
import time
from collections import defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()
TUR_BAS = 123231316
ADIM = 33488
KONUM = 22033
N_IZ_TUR = 84          # iz tur 0-83'ü kapsıyor
PENCERE = 150

REG = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp']

# hedef insn aralıkları (tur bazına)
hedefler = {}
for t in range(N_IZ_TUR):
    ci = TUR_BAS + t * ADIM + KONUM
    hedefler[t] = (ci - PENCERE, ci + 1)

pencereler = defaultdict(list)   # tur → [satırlar]
beklenen = {hedefler[t][0] for t in hedefler}
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        n = int(p[0])
        if n < 123_000_000:
            continue
        if n > TUR_BAS + 84 * ADIM:
            break
        for t, (lo, hi) in hedefler.items():
            if lo <= n <= hi:
                pencereler[t].append(p)
                break

print(f'pencereler: {len(pencereler)} tur · boyut '
      f'{[len(pencereler[t]) for t in sorted(pencereler)[:4]]}')

# 1) EIP dizisi sabitliği
ref = [p[1] for p in pencereler[0]]
eslesen = sum(1 for t in pencereler if [p[1] for p in pencereler[t]] == ref)
print(f'\n1) EIP dizisi tur-0 ile birebir: {eslesen}/{len(pencereler)} tur')
farkli_turlar = [t for t in pencereler
                 if [p[1] for p in pencereler[t]] != ref]
if farkli_turlar:
    t = farkli_turlar[0]
    for i, (a, b) in enumerate(zip(ref, [p[1] for p in pencereler[t]])):
        if a != b:
            print(f'  İLK FARK tur {t} konum {i}: {a} vs {b}')
            break

# 2) konum bazında yazmaç değişkenliği (hangi konumlar t-bağımlı)
konum_degisken = defaultdict(list)   # konum → değişen yazmaçlar
for i in range(len(pencereler[0])):
    for ri, rn in enumerate(REG):
        degerler = {pencereler[t][i][2 + ri] for t in pencereler}
        if len(degerler) > 1:
            konum_degisken[i].append(rn)
print(f'2) t-bağımlı konum sayısı: {len(konum_degisken)}/{len(pencereler[0])}')
# İLK t-bağımlı konumlar
ilk = sorted(konum_degisken)[:12]
for i in ilk:
    print(f'  konum {i} (char yazımına {-150+i:+d}): '
          f'{konum_degisken[i]}')

# 3) sayaç değeri (t+1) hangi konumda görünmeye başlıyor
print('\n3) sayaç (t+1) görünüm konumları:')
bulunan = 0
for i in sorted(konum_degisken)[:40]:
    for ri, rn in enumerate(konum_degisken[i]):
        oran = sum(1 for t in pencereler
                   if int(pencereler[t][i][2 + ri], 16) == t + 1) / len(pencereler)
        if oran > 0.9:
            print(f'  konum {i} (char yazımına {i-150:+d}) {rn}: değer=t+1 '
                  f'({oran*100:.0f}% tur) — SAYAÇ!')
            bulunan += 1
if bulunan == 0:
    print('  (pencere içinde t+1 doğrudan görünmüyor — türev biçimde giriyor)')

# 4) son 20 talimatta EDX zinciri tur-0 vs tur-1 vs tur-2
print('\n4) son 16 talimat EDX zinciri:')
for t in (0, 1, 2, 3):
    zincir = [p[5] for p in pencereler[t][-16:]]
    print(f'  tur {t}: {" → ".join(zincir)}')

SONUC = {
 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
 'tur_sayisi': len(pencereler), 'pencere_boyut': len(pencereler[0]),
 'eip_sabit_tur_sayisi': eslesen,
 't_bagimli_konum': {str(i): konum_degisken[i] for i in konum_degisken},
 'edx_zincir_son16': {str(t): [p[5] for p in pencereler[t][-16:]]
                      for t in (0, 1, 2, 3)},
}
json.dump(SONUC, open(f'{W}/v450_1_pencereler.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\ntamam ({time.time()-t0:.0f} sn)')
