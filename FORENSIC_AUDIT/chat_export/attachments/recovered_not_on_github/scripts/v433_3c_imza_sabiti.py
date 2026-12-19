#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-3c: İMZA-DÜZEYİ SABİT GRAMERİ (düzeltme).
V433-3b dersi: (giris,cikis,uzunluk) anahtarı aynı giriş/çıkışlı FARKLI
imza-ailelerini birleştiriyordu → %50 yarılmalar yapaydı. Doğru granülarite
TAM İMZA (gövde eip dizisi). Bu betik:
  1) imza-düzeyinde aday toplar (AL^BL geçişi → x → ilk-gidi C),
  2) imza içi C tutarlılığını ölçer (tekil C → KAPALI),
  3) 46 kaçak (giris,cikis,uzunluk) ailesinin İMZA alt-kümeleriyle
     uçtan-uca kapanışını kurar,
  4) artık veri-bağımlı adayları listeler (V434 hedefi).
Çıktı: v433_3c_imza_sabiti.json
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
V432_C = {0x48: 'std-0x48', 0x01: 'dec', 0x00: 'dec2', 0xFF: 'not'}

# ---- imza-düzeyi C toplama ----
# yalnız kaçak ailelere ait imzalar
kacak_anhtar = {(int(a['giris'], 16), int(a['cikis'], 16), a['uzunluk'])
                for a in kacak}
imza_C = {}          # imza → Counter(C)
imza_anahtar = {}    # imza → (giris,cikis,uzunluk)
for imza, ornekler_aile in aileler.items():
    anahtar = (imza[0], imza[-1], len(imza))
    if anahtar not in kacak_anhtar:
        continue
    sayac = Counter()
    for g, i_add in ornekler_aile:
        j = 0
        while j < len(g) - 1:
            r1, r2 = g[j][2], g[j + 1][2]
            al1, al2 = r1[0] & 0xFF, r2[0] & 0xFF
            if al2 == (al1 ^ (r1[1] & 0xFF)) & 0xFF and al1 != al2:
                x = al2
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
                    sayac[C] += 1
            j += 1
    if sayac:
        imza_C[imza] = sayac
        imza_anahtar[imza] = anahtar

print(f'imza-düzeyi: {len(imza_C)} imzada aday var '
      f'({len(kacak_anhtar)} kaçak anahtara ait)')

# ---- imza kapanışı ----
imza_sonuc = {}
kapali_imza = veri_imza = 0
C_dagilim_global = Counter()
for imza, sayac in imza_C.items():
    top = sum(sayac.values())
    baskin_C, baskin_n = sayac.most_common(1)[0]
    C_dagilim_global[baskin_C] += 1
    if baskin_n == top:
        imza_sonuc[imza] = {'durum': 'KAPALI', 'C': hex(baskin_C),
                            'aday': top, 'sinif': V432_C.get(baskin_C, 'yeni'),
                            'tutarlilik': 1.0}
        kapali_imza += 1
    else:
        imza_sonuc[imza] = {'durum': 'VERİ-BAĞIMLI', 'C': hex(baskin_C),
                            'aday': top,
                            'tutarlilik': round(baskin_n / top, 3),
                            'C_dagilimi': {hex(c): n for c, n in sayac.most_common(5)}}
        veri_imza += 1
print(f'imza kapanışı: KAPALI {kapali_imza} · VERİ-BAĞIMLI {veri_imza}')
print('baskın-C global dağılım:', {hex(c): n for c, n in C_dagilim_global.most_common(12)})

# ---- (giris,cikis,uzunluk) aile kapanışı: aile KAPALI = tüm imzaları kapalı ----
aile_imza = defaultdict(list)
for imza, sonuc in imza_sonuc.items():
    aile_imza[imza_anahtar[imza]].append(sonuc)
aile_kapali = sum(1 for l in aile_imza.values() if all(s['durum'] == 'KAPALI' for s in l))
aile_toplam = len(aile_imza)
print(f'aile kapanışı (imza birleşimi): {aile_kapali}/{aile_toplam} anahtar TAM kapalı')

# ---- veri-bağımlı artıklar ----
artik = [
    {'imza_uzunluk': len(imza), 'giris': hex(imza[0]), 'cikis': hex(imza[-1]),
     **sonuc}
    for imza, sonuc in imza_sonuc.items() if sonuc['durum'] == 'VERİ-BAĞIMLI']
print(f'veri-bağımlı imza: {len(artik)}')

json.dump({
    'duzeltme': 'granülarite = TAM İMZA (3b ders: (giriş,çıkış,uzunluk) farklı '
                'aileleri birleştiriyordu)',
    'imza_kapanis': {'KAPALI': kapali_imza, 'VERİ-BAĞIMLI': veri_imza},
    'aile_kapanis': f'{aile_kapali}/{aile_toplam} anahtar TAM kapalı',
    'baskin_C_global': {hex(c): n for c, n in C_dagilim_global.most_common()},
    'artik_veri_bagimli': artik,
    'imza_sonuc': [
        {'imza': [hex(e) for e in imza[:4]] + ['…'] + [hex(e) for e in imza[-2:]],
         **sonuc} for imza, sonuc in imza_sonuc.items()],
}, open(f'{W}/v433_3c_imza_sabiti.json', 'w'), indent=1, ensure_ascii=False)
print('→ v433_3c_imza_sabiti.json')
