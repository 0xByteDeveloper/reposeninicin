#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432-3b: İMZA-KAÇAĞI 46 ailenin varyant-sabit avı.
Bayt borusu hedefi: AL = (((x−1)^0x48)−1) — kaçak ailelerde bu hedef
asla görünmüyor. Bu betik her adayın (AL^BL geçişi) izleyen 8 AL-değişimini
alıp, x→gözlenen dönüşümü çözer:
  C1: g == ((x−1)^C)−1    (0x48 varyantı — C tarama)
  C2: g == (x^C)−1
  C3: g == (x−1)^C
  C4: g == x−C
  C5: g == x^C
  ayrıca 2-adımlı: (x^C1)−C2 taranamaz (uzay) — tek-adımlık yeter.
Tüm kaçak adaylarda baskın eşleme bulunursa: aileler o sabitle kapanır.
Çıktı: v432_3b_kacak_varyant.json
"""
import pickle
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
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
print(f'{len(aileler)} aile')

# 3a JSON'dan İMZA-KAÇAĞI aileleri bul
import json
d3a = json.load(open(f'{W}/v432_3a_isci_model_v3.json'))
kacak = [a for a in d3a['aileler'] if a['sinif'] == 'İMZA-KAÇAĞI']
print(f"{len(kacak)} İMZA-KAÇAĞI aile — varyant avı:")

eslesme_sayaci = Counter()      # (formül, C) -> kaç aday kapandı
aday_toplam = 0
kapanan_aday = 0
ornekler = []
for a in kacak:
    giris, cikis = int(a['giris'], 16), int(a['cikis'], 16)
    for imza, ornekler_aile in aileler.items():
        if imza[0] == giris and imza[-1] == cikis and len(imza) == a['uzunluk']:
            for g, i_add in ornekler_aile:
                j = 0
                while j < len(g) - 1:
                    r1, r2 = g[j][2], g[j + 1][2]
                    al1, al2 = r1[0] & 0xFF, r2[0] & 0xFF
                    if al2 == (al1 ^ (r1[1] & 0xFF)) & 0xFF and al1 != al2:
                        # aday: x = al2; izleyen 8 AL-değişimi
                        x = al2
                        gidi = [al2]
                        k = j + 1
                        while k < len(g) - 1 and len(gidi) < 9:
                            v = g[k + 1][2][0] & 0xFF
                            if v != gidi[-1]:
                                gidi.append(v)
                            k += 1
                        aday_toplam += 1
                        # hedef 0x48-formülü
                        hedef48 = ((((x - 1) & 0xFF) ^ 0x48) - 1) & 0xFF
                        if hedef48 in gidi[1:]:
                            kapanan_aday += 1
                            eslesme_sayaci[('C1', 0x48)] += 1
                            j = k
                            continue
                        # varyant taraması: her gidi değeri için hangi (formül,C) üretir?
                        for g_deger in gidi[1:]:
                            bulundu = False
                            for C in range(256):
                                if g_deger == ((((x - 1) & 0xFF) ^ C) - 1) & 0xFF:
                                    eslesme_sayaci[('C1', C)] += 1
                                    bulundu = True
                                    break
                            if bulundu:
                                break
                        if len(ornekler) < 8:
                            ornekler.append({'giris': a['giris'], 'govde': a['govde'],
                                             'x': hex(x), 'gidi': [hex(v) for v in gidi]})
                    j += 1

print(f"aday: {aday_toplam} · 0x48-hedefine ulaşan: {kapanan_aday}")
print('en baskın eşlemeler (formül, C):')
for (f_, c), n in eslesme_sayaci.most_common(12):
    print(f"   {f_} C={c:#04x}: {n}")
print('örnekler (x → izleyen AL dizisi):')
for o in ornekler[:8]:
    print(f"   {o['giris']} govde={o['govde']}: x={o['x']} → {o['gidi']}")

SONUC = {
    'kacak_aile': len(kacak), 'aday': aday_toplam,
    'kapanan_0x48': kapanan_aday,
    'baskin_eslesmeler': [[f_, c, n] for (f_, c), n in eslesme_sayaci.most_common(12)],
    'ornekler': ornekler}
json.dump(SONUC, open(f'{W}/v432_3b_kacak_varyant.json', 'w'), indent=1)
print('→ v432_3b_kacak_varyant.json')
