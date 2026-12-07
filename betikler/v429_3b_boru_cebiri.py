#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-3 AŞAMA-2c: BORU KAPALI FORMLARI — 680 ateşleme ölçekli test.
Pencere kanıtı (#139765265): dword borusu not→+0x4fea55aa→neg→dec→neg
= ECX_final = 0x4fea55aa − fetched. Bayt borusu (bu varyant):
AL_final = ((raw ^ BL_eski) ^ 0x48) − 1 · BL_yeni = BL_eski ^ AL_final.
Test (her add-ateşlemesi):
  D1: 0x4fea55aa − ECX_final değeri i_f..i_add arasındaki ECX değerleri
      arasında var mı (fetched'in izde gerçekten görünmesi),
  D2: EBX roll: EBX@i_add == EBX@i_f ^ ECX_final (satır-bazlı — çapraz
      değişmezle aynı, burada i_f bazlı),
  B1: bayt fetch (EBP+1 satırı i_b): EAX pipeline değerlerinden
      AL_final == ((EAX[i_b+1] ^ BL_eski) ^ 0x48) − 1 testi (varyant
      hassas — farklı handlerlarda farklı baharat; eşleşme oranı raporlanır).
Çıktı: v429_3b_boru_cebiri.json (üzerine yazar)
"""
import gzip
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
SABIT = 0x4fea55aa
ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}

print('iz yükleniyor...')
satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))
print(f'{len(satirlar):,} satır')

atesler = [i for i in range(len(satirlar) - 1) if satirlar[i][1] in ADD_SITELERI]
print(f'add ateşleme: {len(atesler)}')

D1 = Counter()
dogrulanan = toplam = 0
istisna_ornegi = []
for i_add in atesler:
    n, eip, r = satirlar[i_add]
    ecx_final = r[2]
    # geriye en yakın EBP+4 (dword fetch bölgesi)
    i_f = None
    for j in range(i_add - 1, max(0, i_add - 90), -1):
        if satirlar[j+1][2][7] - satirlar[j][2][7] == 4:
            i_f = j
            break
    if i_f is None:
        D1['fetch_satiri_yok'] += 1
        continue
    tahmin_fetched = (SABIT - ecx_final) & M32
    # izde i_f..i_add arasındaki ECX değerleri
    ecx_kumesi = {satirlar[j][2][2] for j in range(i_f, i_add + 1)}
    toplam += 1
    if tahmin_fetched in ecx_kumesi:
        dogrulanan += 1
        D1['kapali_form_uyum'] += 1
    else:
        # varyantlar: xor'lu, sabitsiz
        v_xor = (SABIT - (ecx_final)) & M32      # aynı
        eskiyok = (~ecx_final + 1) & M32          # 0 − ecx
        D1['uyusmazlik'] += 1
        if len(istisna_ornegi) < 6:
            istisna_ornegi.append({'insn': n, 'ecx_final': hex(ecx_final),
                                   'tahmin_fetched': hex(tahmin_fetched),
                                   'ecx_aralikta': [hex(x) for x in sorted(ecx_kumesi)][:6]})

print(f'\nD1 KAPALI FORM (ECX_final = 0x4fea55aa − fetched): '
      f'{dogrulanan}/{toplam} ({100*dogrulanan/max(1,toplam):.2f}%)')
print('dağılım:', dict(D1))
for o in istisna_ornegi[:4]:
    print('  istisna:', o)

# ---- B1: bayt borusu (varyant taraması) ----
# bayt fetch: EBP+1 satırı; BL roll: EBX düşük bayt değişimi
# her ateşleme çevresinde: i_b (EBP+1) bul → EAX[i_b+1] = raw
# BL_eski = EBX[i_b] & 0xFF; BL_yeni = sonraki EBX değişim satırındaki
# kapalı form testi: BL_yeni == BL_eski ^ (((raw ^ BL_eski) ^ C) − 1) & 0xFF
# C ∈ {0x48, 0x80, 0x3c, ...} — pencere kanıtı 0x48
B1 = Counter()
for i_add in atesler[:200]:
    n, eip, r = satirlar[i_add]
    i_b = None
    for j in range(i_add - 1, max(0, i_add - 90), -1):
        if satirlar[j+1][2][7] - satirlar[j][2][7] == 1:
            i_b = j
            break
    if i_b is None:
        continue
    raw = satirlar[i_b+1][2][0] & 0xFF
    bl_eski = satirlar[i_b][2][1] & 0xFF
    # BL roll satırı: i_b sonrası ilk EBX değişimi (i_add'den önce)
    bl_yeni = None
    for j in range(i_b + 1, i_add):
        bl_j = satirlar[j][2][1] & 0xFF
        if bl_j != bl_eski:
            bl_yeni = bl_j
            break
    if bl_yeni is None:
        B1['bl_roll_yok'] += 1
        continue
    bulundu = False
    for C in (0x48, 0x80, 0x3c, 0x00, 0xff):
        for adim in ('xor_dec', 'sade_dec', 'xor_not', 'xor_neg_not'):
            al = raw ^ bl_eski
            if adim == 'xor_dec':
                al = ((al ^ C) - 1) & 0xFF if C else (al - 1) & 0xFF
            elif adim == 'sade_dec':
                al = (al - 1) & 0xFF
            elif adim == 'xor_not':
                al = (~(al ^ C)) & 0xFF
            elif adim == 'xor_neg_not':
                al = ((~(-(al ^ C))) & 0xFF) if C else al
            if (bl_eski ^ al) == bl_yeni:
                B1[f'{adim}_C{C:#x}'] += 1
                bulundu = True
                break
        if bulundu:
            break
    if not bulundu:
        B1['esen_yok'] += 1

print('\nB1 bayt borusu varyant dağılımı (ilk 200 ateşleme):', dict(B1))

json.dump({'D1_ozet': {'dogrulanan': dogrulanan, 'toplam': toplam,
                       'oransal': round(100*dogrulanan/max(1,toplam), 2)},
           'D1_dagilim': dict(D1), 'istisna_ornekleri': istisna_ornegi,
           'B1_dagilim': dict(B1)},
          open(f'{W}/v429_3b_boru_cebiri.json', 'w'), indent=1)
print('→ v429_3b_boru_cebiri.json')
