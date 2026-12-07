#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-4b: SING PROLOG AMPİRİK SEMANTİK — v427u2 izinden handler etkileri.
Statik çözüm (v427_4a): poz0/1/3/4 = fetch + EBP++ + xor dl,bl ·
poz2 = fetch + EBP++ (deşifresiz) + jmp · poz5 = [esi] + ESI+=4.
AMPİRİK SORULAR (v427u2 yazmaç izi, VM penceresi #139,66M+):
  1. Handler başına gerçek yürütüm sayısı + EBP/ESI delta dağılımı
  2. BL deşifre anahtarı: sabit mi, evriliyor mu? (xor dl,bl girdisi)
  3. Fetch değeri → dispatch seçimi bağı (sonraki handler eip = f(bayt)?)
  4. Tur yapısı: 21 handler × 12 tur → EBP bayt/tur oranı (Y366: +2/tur
     iddiası — prolog 5 fetch + faz handler fetch'leriyle toplam?)
  5. poz5 [esi] akışı: okunan değerler (tanımlayıcı bileşenleri?)
Çıktı: v427_4b_prolog_ampirik.json
"""
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()
IZ = f'{W}/v427u2_tamiz.txt'
M32 = 0xFFFFFFFF

PROLOG = {0: 0x1077bdab, 1: 0x10758a52, 2: 0x10519296, 3: 0x105c7477,
          4: 0x10566b43, 5: 0x1063fc4a}
DISPATCH = 0x1053b70b

rows = []
with open(IZ) as f:
    for line in f:
        p = line.split()
        if not p:
            continue
        rows.append((int(p[0]), int(p[1], 16),
                     *(int(x, 16) for x in p[2:10])))
print(f"iz: {len(rows):,} satır (#{rows[0][0]:,}-#{rows[-1][0]:,}) "
      f"({time.time()-t0:.0f} sn)")

# satır formatı: insn eip EAX EBX ECX EDX ESI EDI ESP EBP
idx = {v: k for k, v in PROLOG.items()}
samples = {i: [] for i in range(6)}
dispatch_satirlar = []
for i in range(len(rows) - 1):
    sat, nxt = rows[i], rows[i + 1]
    if sat[1] in idx:
        samples[idx[sat[1]]].append((sat, nxt))
    elif sat[1] == DISPATCH:
        dispatch_satirlar.append((sat, nxt))

SONUC = {'iz_uzunluk': len(rows), 'ornekler': {}}
for poz in range(6):
    ss = samples[poz]
    SONUC['ornekler'][f'poz{poz}'] = len(ss)
    if not ss:
        print(f'poz{poz}: 0 yürütüm')
        continue
    ebp_d = Counter()
    for sat, nxt in ss:
        d = nxt[9] - sat[9]
        ebp_d[d if -0x8000 < d < 0x8000 else ((d + 0x10000) % 0x10000) - 0x10000] += 1
    bl = Counter(sat[3] & 0xFF for sat, _ in ss)
    fetch_edx = Counter(nxt[5] & 0xFF for _, nxt in ss)
    print(f"poz{poz}: {len(ss)} yürütüm · EBPΔ {ebp_d.most_common(3)} · "
          f"BL {bl.most_common(3)} · fetch(EDX) {fetch_edx.most_common(4)}")
    SONUC['ornekler'][f'poz{poz}'] = {
        'yurutum': len(ss),
        'ebp_delta': {str(k): v for k, v in ebp_d.most_common(5)},
        'bl_anahtar': {hex(k): v for k, v in bl.most_common(6)},
        'fetch_edx': {hex(k): v for k, v in fetch_edx.most_common(8)}}

# poz5 [esi] okuma değerleri (sonraki EAX)
if samples[5]:
    esi_okuma = Counter(nxt[2] for _, nxt in samples[5])
    print(f"\npoz5 [esi] değerleri (EAX'e): {esi_okuma.most_common(8)}")
    SONUC['poz5_esi_degerleri'] = {hex(k): v for k, v in esi_okuma.most_common(12)}

# dispatch: yazdığı hedef değerler (sonraki talimat eip'leri üzerinden)
if dispatch_satirlar:
    hedefler = Counter(nxt[1] for _, nxt in dispatch_satirlar)
    print(f"\ndispatch {len(dispatch_satirlar)} yürütüm · {len(hedefler)} benzersiz hedef")
    SONUC['dispatch'] = {'yurutum': len(dispatch_satirlar),
                         'benzersiz_hedef': len(hedefler),
                         'en_sik': {hex(k): v for k, v in hedefler.most_common(10)}}

# EBP ilerleme hızı + tur yapısı: dispatch geçişleri arası EBP delta
if dispatch_satirlar and len(dispatch_satirlar) > 20:
    aralar = []
    for i in range(1, len(dispatch_satirlar)):
        d = dispatch_satirlar[i][0][9] - dispatch_satirlar[i-1][0][9]
        aralar.append(d if -0x8000 < d < 0x8000 else 0)
    c = Counter(aralar)
    print(f"dispatch-arası EBPΔ: {c.most_common(6)}")
    SONUC['dispatch_arasi_ebp'] = {str(k): v for k, v in c.most_common(8)}

json.dump(SONUC, open(f'{W}/v427_4b_prolog_ampirik.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"→ v427_4b_prolog_ampirik.json ({time.time()-t0:.0f} sn)")
