#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-3d: MİNİMAL GRAMER — küme-örtüsüyle imza kapanışı (son düzeltme).
Boru (V431): AL: x → x−1 → (x−1)^C → ((x−1)^C)−1 [ÇIKTI] → sonraki x'.
Herhangi bir gidi değeri g için C = (g+1)^(x−1) geçerli sabit üretir
(her g bir C verir) → tek aday her zaman bir sabitle 'kapanır'. Gerçek
soru: bir İMZA'nın TÜM adaylarını KAPATAN minimal sabit KÜMESİ ne?

Yöntem:
  1) her aday → geçerli C kümesi (tüm gidi değerlerinden),
  2) imza-düzeyinde aç-gözlü küme-örtüsü → minimal G,
  3) |G|=1 → TEK-SABİT gramer (tam kapanış) · küçük G → çok-sabitli
     aile · büyük G → veri-bağımlı (V434).
  4) global birleştirme: tüm imzaların G'lerinin birleşimi — işçi
     gramerinin toplam sabit sözlüğü.
Çıktı: v433_3d_minimal_gramer.json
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
kacak_anhtar = {(int(a['giris'], 16), int(a['cikis'], 16), a['uzunluk'])
                for a in kacak}
V432_C = {0x48: 'std-0x48', 0x01: 'dec', 0x00: 'dec2', 0xFF: 'not'}

# ---- aday → geçerli C kümesi (imza-düzeyi) ----
imza_aday_C = defaultdict(list)     # imza → [aday C-kümeleri]
imza_anahtar = {}
for imza, ornekler_aile in aileler.items():
    anahtar = (imza[0], imza[-1], len(imza))
    if anahtar not in kacak_anhtar:
        continue
    adaylar_C = []
    for g, i_add in ornekler_aile:
        j = 0
        while j < len(g) - 1:
            r1, r2 = g[j][2], g[j + 1][2]
            al1, al2 = r1[0] & 0xFF, r2[0] & 0xFF
            if al2 == (al1 ^ (r1[1] & 0xFF)) & 0xFF and al1 != al2:
                x = al2
                gidi = [al2]
                k = j + 1
                while k < len(g) - 1 and len(gidi) < 9:
                    v = g[k + 1][2][0] & 0xFF
                    if v != gidi[-1]:
                        gidi.append(v)
                    k += 1
                # geçerli C kümesi: her g için C=(g+1)^(x−1)
                C_kume = {(((g_v + 1) & 0xFF) ^ ((x - 1) & 0xFF)) for g_v in gidi[1:]}
                if C_kume:
                    adaylar_C.append(frozenset(C_kume))
            j += 1
    if adaylar_C:
        imza_aday_C[imza] = adaylar_C
        imza_anahtar[imza] = anahtar

print(f'{len(imza_aday_C)} imza · {sum(len(v) for v in imza_aday_C.values())} aday')

# ---- aç-gözlü küme-örtüsü: minimal G ----
def minimal_G(aday_kumeler):
    kalan = list(aday_kumeler)
    G = []
    while kalan:
        sayac = Counter()
        for kume in kalan:
            for c in kume:
                sayac[c] += 1
        if not sayac:
            break
        en_iyi = sayac.most_common(1)[0][0]
        G.append(en_iyi)
        kalan = [kume for kume in kalan if en_iyi not in kume]
    return G

imza_G = {}
for imza, adaylar_C in imza_aday_C.items():
    imza_G[imza] = minimal_G(adaylar_C)

boyut_dag = Counter(len(G) for G in imza_G.values())
print('minimal G boyut dağılımı:', dict(sorted(boyut_dag.items())))
tek_sabit = sum(1 for G in imza_G.values() if len(G) == 1)
iki_alti = sum(1 for G in imza_G.values() if 2 <= len(G) <= 6)
yedi_arti = sum(1 for G in imza_G.values() if len(G) >= 7)
print(f'TEK-SABİT: {tek_sabit} · 2-6 SABİT: {iki_alti} · ≥7 (veri-bağımlı): {yedi_arti}')

# ---- küme-örtüsü sabitlerinin global dağılımı ----
global_C = Counter()
for G in imza_G.values():
    for c in G:
        global_C[c] += 1
print('G sabitleri global:', {hex(c): n for c, n in global_C.most_common(16)})

# ---- (giris,cikis,uzunluk) birleşim kapanışı ----
aile_imza = defaultdict(list)
for imza in imza_G:
    aile_imza[imza_anahtar[imza]].append(imza)
aile_kapanis = {}
for anahtar, imzalar in aile_imza.items():
    tekler = sum(1 for i in imzalar if len(imza_G[i]) == 1)
    aile_kapanis[anahtar] = {
        'imza_sayisi': len(imzalar),
        'tek_sabit_imza': tekler,
        'max_G': max(len(imza_G[i]) for i in imzalar),
        'G_birlesim': sorted({c for i in imzalar for c in imza_G[i]})}
tam_aile = sum(1 for v in aile_kapanis.values() if v['tek_sabit_imza'] == v['imza_sayisi'])
print(f'aile TAM-kapanış (tüm imzalar tek-sabit): {tam_aile}/{len(aile_kapanis)}')

# ---- sözlük: imza → G (ilk 20 örnek) ----
sozluk = [{'giris': hex(imza[0]), 'cikis': hex(imza[-1]),
           'uzunluk': len(imza), 'aday': len(imza_aday_C[imza]),
           'G': [hex(c) for c in imza_G[imza]],
           'G_sinif': [V432_C.get(c, 'yeni') for c in imza_G[imza]]}
          for imza in sorted(imza_G, key=lambda i: len(imza_G[i]))]

json.dump({
    'yontem': 'aday başına geçerli-C kümesi + imza-düzeyi aç-gözlü küme-örtüsü',
    'boru': 'AL: x → x−1 → (x−1)^C → ((x−1)^C)−1 [ÇIKTI] (V431 üç-adım)',
    'imza_istatistik': {'toplam': len(imza_G), 'TEK-SABİT': tek_sabit,
                        '2-6': iki_alti, '≥7 veri-bağımlı': yedi_arti},
    'G_boyut_dagilimi': {str(k): v for k, v in sorted(boyut_dag.items())},
    'global_sabıtler': {hex(c): n for c, n in global_C.most_common()},
    'aile_tam_kapanis': f'{tam_aile}/{len(aile_kapanis)}',
    'imza_sozlugu': sozluk,
}, open(f'{W}/v433_3d_minimal_gramer.json', 'w'), indent=1, ensure_ascii=False)
print('→ v433_3d_minimal_gramer.json')
