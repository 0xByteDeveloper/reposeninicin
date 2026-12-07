#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-2: ÜRETİCİ F'NİN KAPALI-FORM ÇÖZÜMÜ — 126 pencerenin cebiri (Y373 derinleştirme).

V428-2 bulgusu: üretici boşluk (39.494 talimat) programı tamamen sabit;
yalnız EAX/ECX/EDX 126 kısa pencerede farklı; tek dinamik girdi adım-0 ECX
= önceki commit crc. Bu betik:
  1) v428u1 izinden GAP-1/GAP-2 dizilerini çıkarır (satır hizalı),
  2) 126 fark penceresinin TAM listesini üretir (baş-biti, EIP imzası,
     fark türleri),
  3) her pencerenin dönüşümünü çözer: girdi değerleri (pencere başı
     EAX/ECX/EDX) → çıktı değerleri (pencere sonu) — pencere-içi
     talimatlar sabit olduğundan dönüşüm = deterministik fonksiyon,
  4) KAPALI-FORM TESTİ: GAP-1'den kurulan F, GAP-2 girdisine
     uygulanarak b119 tanımlayıcısı (taban/boyut/crc) ÖNGÖRÜLÜR;
     v428u1'de gözlemlenen b119 değerleriyle karşılaştırılır.

Çıktı: v429_2_kapali_form.json
"""
import gzip
import json
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v428u1_tamiz.txt.gz'
M32 = 0xFFFFFFFF

GAP1_LO, GAP1_HI = 100248576, 100288070     # b117 commit → b118 yürüyüş-başı
GAP2_LO, GAP2_HI = 100506091, 100545585     # b118 commit → b119 yürüyüş-başı
CRC_B117, CRC_B118 = 0xc47251fc, 0x66daaff7
# b118 tanımlayıcısı (GAP-1 çıktısı — v427/V428 kanıtlı)
B118 = {'taban': 0x107763e3, 'boyut': 13626, 'crc': 0x66daaff7}
# b119 tanımlayıcısı (GAP-2 çıktısı — v428 keşif, V429-1 testi bekliyor)
B119 = {'taban': 0x105bf081, 'boyut': 31040, 'crc': 0x1de9e7e4}

t0 = time.time()
SONUC = {'tur': 'V429-2 üretici F 126-pencere kapalı-form çözümü'}


def izden_gap(lo, hi):
    """[lo, hi) insn aralığı satırlarını döndür (dizi: [eip,eax,ebx,ecx,edx,esi,edi,esp,ebp])."""
    out = []
    with gzip.open(IZ, 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n < lo:
                continue
            if n >= hi:
                break
            out.append((n, int(p[1], 16), int(p[2], 16), int(p[3], 16),
                        int(p[4], 16), int(p[5], 16), int(p[6], 16),
                        int(p[7], 16), int(p[8], 16), int(p[9], 16)))
    return out


print('GAP dizileri çıkarılıyor...', flush=True)
g1 = izden_gap(GAP1_LO, GAP1_HI)
g2 = izden_gap(GAP2_LO, GAP2_HI)
print(f'  GAP-1: {len(g1)} satır · GAP-2: {len(g2)} satır ({time.time()-t0:.0f} sn)',
      flush=True)
SONUC['gap_uzunluklari'] = {'gap1': len(g1), 'gap2': len(g2),
                            'beklenen': GAP1_HI - GAP1_LO}

# ---- adım-0 doğrulama: ECX = önceki crc ----
adim0_g1 = g1[0]
adim0_g2 = g2[0]
SONUC['adim0'] = {
    'gap1_ecx': hex(adim0_g1[4]), 'beklenen_b117_crc': hex(CRC_B117),
    'gap1_uyum': adim0_g1[4] == CRC_B117,
    'gap2_ecx': hex(adim0_g2[4]), 'beklenen_b118_crc': hex(CRC_B118),
    'gap2_uyum': adim0_g2[4] == CRC_B118,
}
print('adım-0 ECX: GAP-1', hex(adim0_g1[4]), '(b117 crc?) · GAP-2',
      hex(adim0_g2[4]), '(b118 crc?)')

# ---- fark taraması: EAX/ECX/EDX (kolon 2,4,5) ----
assert len(g1) == len(g2), 'uzunluk farkı!'
fark_var = [i for i in range(len(g1))
            if g1[i][2] != g2[i][2] or g1[i][4] != g2[i][4] or g1[i][5] != g2[i][5]]
print(f'farklı satır: {len(fark_var)} / {len(g1)}')

# pencereleştirme: bitişik farklı satırlar tek pencere; ≤3 satır boşlukta birleşme
pencereler = []
bas = None
son_f = -10
for i in fark_var:
    if bas is None:
        bas = i
    elif i - son_f > 4:            # ≥4 satır ayrılık → yeni pencere
        pencereler.append((bas, son_f))
        bas = i
    son_f = i
if bas is not None:
    pencereler.append((bas, son_f))
print(f'pencere sayısı: {len(pencereler)} (birleştirme eşiği 4 satır)')

# ---- sabitlik doğrulaması (izometri): EIP/EBX/ESI/EDI/ESP/EBP ----
sabit_ihlal = sum(1 for i in range(len(g1))
                   if g1[i][1] != g2[i][1] or g1[i][3] != g2[i][3]
                   or g1[i][6] != g2[i][6] or g1[i][7] != g2[i][7]
                   or g1[i][8] != g2[i][8] or g1[i][9] != g2[i][9])
SONUC['sabitlik'] = {'eip_ebx_esi_edi_esp_ebp_ihlal': sabit_ihlal,
                     'toplam_satir': len(g1),
                     'tam_sabit': sabit_ihlal == 0}
print('sabit iskelet ihlali:', sabit_ihlal, '(0 olmalı)')

# ---- pencere envanteri ----
envanter = []
for (a, b) in pencereler:
    # pencere-içi EIP imzası (program sabit → iki gap'ta aynı)
    imza = [g1[i][1] for i in range(a, b + 1)]
    # girdi: pencere öncesi son uyumlu satırın EAX/ECX/EDX (g1 ve g2)
    ia = max(0, a - 1)
    # çıktı: pencere sonrası ilk satır (genelde tekrar uyumlu)
    ib = min(len(g1) - 1, b + 1)
    envanter.append({
        'bas': a, 'son': b, 'uzunluk': b - a + 1,
        'eip_imza': [hex(x) for x in imza[:12]],
        'g1_girdi': [hex(g1[ia][2]), hex(g1[ia][4]), hex(g1[ia][5])],
        'g2_girdi': [hex(g2[ia][2]), hex(g2[ia][4]), hex(g2[ia][5])],
        'g1_cikti': [hex(g1[ib][2]), hex(g1[ib][4]), hex(g1[ib][5])],
        'g2_cikti': [hex(g2[ib][2]), hex(g2[ib][4]), hex(g2[ib][5])],
    })
SONUC['pencere_sayisi'] = len(pencereler)
SONUC['pencere_envanteri'] = envanter
uzunluk_dagilimi = {}
for e in envanter:
    uzunluk_dagilimi[e['uzunluk']] = uzunluk_dagilimi.get(e['uzunluk'], 0) + 1
SONUC['uzunluk_dagilimi'] = uzunluk_dagilimi
print('pencere uzunluk dağılımı:', sorted(uzunluk_dagilimi.items()))

json.dump(SONUC, open(f'{W}/v429_2_kapali_form.json', 'w'), indent=1)
print(f'\n→ v429_2_kapali_form.json ({time.time()-t0:.0f} sn) · AŞAMA-1 tamam')
