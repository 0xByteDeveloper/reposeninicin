#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-3b: AİLE-DÜZEYİ SABİT GRAMERİ — kaçak ailelerin kapanışı.
V433-3a bulgusu: BL-türev korelasyonu gürültü (94/504 < %31 spurious taban)
→ sabit BL'den değil. Yeni hipotez: C AİLE-DÜZEYİNDE sabittir (her kaçak
aile kendi boru sabitini taşır — 0x48/dec/dec2/not yalnız en baskın
dörtüydü). Test:
  1) her adayda İLK gidi değeri boru çıktısı kabul edilerek C hesapla
     (C = (g+1) ^ (x−1)) — ilk geçiş önceliği (belirsizliği azaltır),
  2) aile içi C tutarlılığı: tüm adaylar aynı C → AİLE-SABİTİ,
  3) aile-sabitli gramerle 46 kaçak ailenin uçtan-uca kapanışı,
  4) kapanmayan artık: gerçek veri-bağımlı sınıf (V434).
Çıktı: v433_3b_aile_sabiti.json
"""
import json
import pickle
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'

ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}

with open(f'{W}/v427u2_iz_ozet.pkl', 'rb') as f:
    ham = pickle.load(f)
satirlar = [(n, e, [eax, ebx, ecx, 0, esi, edi, 0, ebp])
            for n, e, eax, ebx, ecx, esi, edi, ebp in ham]
atesler = [i for i in range(len(satirlar)) if satirlar[i][1] in ADD_SITELERI]
govdeler = []
for k in range(1, len(atesler)):
    a, b = atesler[k - 1] + 1, atesler[k] + 1
    g = satirlar[a:b]
    if g:
        govdeler.append(g)
kanuni = []
for g, i_add in zip(govdeler, atesler[1:]):
    ebp_top = sum(g[j + 1][2][7] - g[j][2][7] for j in range(len(g) - 1))
    if 40 <= len(g) <= 700 and 1 <= ebp_top <= 60:
        kanuni.append((g, i_add))
aileler = defaultdict(list)
for g, i_add in kanuni:
    aileler[tuple(e for _, e, _ in g)].append((g, i_add))

d3a = json.load(open(f'{W}/v432_3a_isci_model_v3.json'))
kacak = [a for a in d3a['aileler'] if a['sinif'] == 'İMZA-KAÇAĞI']
print(f'{len(kacak)} İMZA-KAÇAĞI aile · aile-sabit testi:')

# ---- aday → ilk-gidi C ----
aile_C = defaultdict(Counter)     # aile_idx → C dağılımı
aile_ornek = defaultdict(list)
for ai, a in enumerate(kacak):
    giris, cikis = int(a['giris'], 16), int(a['cikis'], 16)
    for imza, ornekler_aile in aileler.items():
        if imza[0] == giris and imza[-1] == cikis and len(imza) == a['uzunluk']:
            for g, i_add in ornekler_aile:
                j = 0
                while j < len(g) - 1:
                    r1, r2 = g[j][2], g[j + 1][2]
                    al1, al2 = r1[0] & 0xFF, r2[0] & 0xFF
                    if al2 == (al1 ^ (r1[1] & 0xFF)) & 0xFF and al1 != al2:
                        x = al2
                        # ilk gidi değeri (boru çıktısı varsayımı)
                        ilk_g = None
                        k = j + 1
                        while k < len(g) - 1:
                            v = g[k + 1][2][0] & 0xFF
                            if v != x:
                                ilk_g = v
                                break
                            k += 1
                        if ilk_g is not None:
                            C = ((ilk_g + 1) & 0xFF) ^ ((x - 1) & 0xFF)
                            aile_C[ai][C] += 1
                            if len(aile_ornek[ai]) < 3:
                                aile_ornek[ai].append(
                                    {'x': hex(x), 'ilk_g': hex(ilk_g),
                                     'C': hex(C)})
                    j += 1

# ---- aile kapanış analizi ----
V432_C = {0x48: 'std-0x48', 0x01: 'dec', 0x00: 'dec2', 0xFF: 'not'}
sonuclar = []
tam, veri_bagimli, adaysiz = 0, 0, 0
for ai, a in enumerate(kacak):
    dag = aile_C.get(ai)
    if not dag:
        adaysiz += 1
        sonuclar.append({'giris': a['giris'], 'durum': 'ADAYSIZ',
                         'not': 'AL^BL geçişi yok (yapısal)'})
        continue
    top = sum(dag.values())
    baskin_C, baskin_n = dag.most_common(1)[0]
    if baskin_n == top:
        durum = 'AİLE-SABİTİ'
        tam += 1
    elif baskin_n / top >= 0.8:
        durum = 'AİLE-SABİTİ(≥%80)'
        tam += 1
    else:
        durum = 'VERİ-BAĞIMLI'
        veri_bagimli += 1
    sinif = V432_C.get(baskin_C, 'yeni-sabit')
    sonuclar.append({
        'giris': a['giris'], 'cikis': a['cikis'], 'durum': durum,
        'aday': top, 'baskin_C': hex(baskin_C), 'baskin_pay': round(baskin_n / top, 3),
        'C_dagilimi': {hex(c): n for c, n in dag.most_common(6)},
        'sinif': sinif, 'ornekler': aile_ornek[ai][:2]})
    print(f"  {a['giris']}→{a['cikis']}: {durum:18s} · aday {top} · "
          f"C={baskin_C:#04x} ({baskin_n}/{top}) · {sinif}")

print(f"\nAİLE-SABİTİ: {tam} · VERİ-BAĞIMLI: {veri_bagimli} · ADAYSIZ: {adaysiz}"
      f" (toplam {len(kacak)})")
yeni_sabitler = Counter(s['baskin_C'] for s in sonuclar
                        if s.get('sinif') == 'yeni-sabit')
print('yeni sabit dağılımı:', dict(yeni_sabitler))

json.dump({
    'hipotez': 'C aile-düzeyinde sabit (ilk-gidi önceliğiyle)',
    'bl_hipotez_reddi': 'V433-3a: 94/504 eşleşme < %31 spurious taban → gürültü',
    'aile_kapanis': {'AİLE-SABİTİ': tam, 'VERİ-BAĞIMLI': veri_bagimli,
                     'ADAYSIZ': adaysiz},
    'yeni_sabit_dagilimi': dict(yeni_sabitler),
    'aileler': sonuclar,
}, open(f'{W}/v433_3b_aile_sabiti.json', 'w'), indent=1, ensure_ascii=False)
print('→ v433_3b_aile_sabiti.json')
