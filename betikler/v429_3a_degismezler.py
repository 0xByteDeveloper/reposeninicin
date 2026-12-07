#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-3 AŞAMA-1: DIŞ-GÖVDE ÇEKİRDEK DEĞİŞMEZLERİ — iz-genel test.
Y374 modeli: dword borusu bitiminde TEK ECX_final hem anahtar yuvarlar hem
dispatch eder:
  EBX_next = EBX_old ^ ECX_final      (xor ebx,ecx)
  EDI_next = EDI_old + ECX_final      (add edi,ecx → push edi; ret)
⟹ ÇAPRAZ DEĞİŞMEZ: EBX_next == EBX_old ^ (EDI_next - EDI_old)
Bu iz-yazmaçlardan test edilebilir (boru iç yapısına bakmadan).
Ayrıca: ESI/EBP imleç geometrisi ve xor bl,al bayt-yuvarlama siteleri.
Kaynak iz: v427u2 (SING, #139.66M-141.31M, 1,65M satır).
Çıktı: v429_3a_degismezler.json
"""
import gzip
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v427u2_tamiz.txt.gz'

ADD_SITELERI = [0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d]
M32 = 0xFFFFFFFF

print('iz taranıyor (tam dosya)...')
satirlar = []
with gzip.open(IZ, 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))
print(f'{len(satirlar):,} satır yüklendi')

# ---- 1) çapraz değişmez: add edi,ecx siteleri ----
sonuc = {'add_siteleri': {}, 'toplam': {'uyum': 0, 'toplam': 0}}
for site in ADD_SITELERI:
    uyum = toplam = 0
    ornekler = []
    for i in range(len(satirlar) - 1):
        n, eip, r = satirlar[i]
        if eip != site:
            continue
        n2, eip2, r2 = satirlar[i + 1]
        ebx_old, edi_old = r[1], r[6]
        ebx_new, edi_new = r2[1], r2[6]
        dedi = (edi_new - edi_old) & M32
        beklenen = ebx_old ^ dedi
        tamam = beklenen == ebx_new
        toplam += 1
        uyum += tamam
        if not tamam and len(ornekler) < 3:
            ornekler.append({'insn': n, 'ebx_old': hex(ebx_old),
                             'ebx_new': hex(ebx_new),
                             'beklenen': hex(beklenen), 'dedi': hex(dedi)})
    sonuc['add_siteleri'][hex(site)] = {'uyum': uyum, 'toplam': toplam,
                                        'istisna_ornek': ornekler}
    sonuc['toplam']['uyum'] += uyum
    sonuc['toplam']['toplam'] += toplam
    print(f'  0x{site:08x}: {uyum}/{toplam} '
          f'({"%100" if uyum == toplam and toplam else "???"})')

print(f"TOPLAM çapraz değişmez: {sonuc['toplam']['uyum']:,}/"
      f"{sonuc['toplam']['toplam']:,} "
      f"({100*sonuc['toplam']['uyum']/max(1,sonuc['toplam']['toplam']):.2f}%)")

# ---- 2) xor bl,al bayt-yuvarlama: siteleri bul (izden en sık xor bl,al) ----
# iz EIP'lerinde 'xor bl,al' bilinmiyor — yerine: EBP +1 ilerlerken BL değişimi
# Y370: 5x(fetch+EBP+++xor dl,bl)... BL güncellemesi her fetch'te.
# Basit sinyal: BL (EBX&0xFF) değiştiği satırların oranı + EBP+1 ilerlemeleri
bl_degisim = sum(1 for i in range(len(satirlar) - 1)
                 if (satirlar[i][2][1] & 0xFF) != (satirlar[i+1][2][1] & 0xFF))
ebp_ilerleme = Counter()
for i in range(len(satirlar) - 1):
    d = satirlar[i+1][2][7] - satirlar[i][2][7]
    ebp_ilerleme[d] += 1
sonuc['bl_degisim_satiri'] = bl_degisim
sonuc['ebp_delta_dagilimi'] = {str(k): v for k, v in
                               sorted(ebp_ilerleme.items(), key=lambda x: -x[1])[:8]}
print(f'BL değişim satırı: {bl_degisim:,} · EBP delta dağılımı (ilk 5): '
      f'{dict(list(sorted(ebp_ilerleme.items(), key=lambda x: -x[1]))[:5])}')

# ---- 3) ESI +4 geometrisi ----
esi_delta = Counter()
for i in range(len(satirlar) - 1):
    d = satirlar[i+1][2][5] - satirlar[i][2][5]
    esi_delta[d] += 1
sonuc['esi_delta_dagilimi'] = {str(k): v for k, v in
                               sorted(esi_delta.items(), key=lambda x: -x[1])[:8]}
print('ESI delta dağılımı (ilk 5):',
      dict(list(sorted(esi_delta.items(), key=lambda x: -x[1]))[:5]))

json.dump(sonuc, open(f'{W}/v429_3a_degismezler.json', 'w'), indent=1)
print('→ v429_3a_degismezler.json')
