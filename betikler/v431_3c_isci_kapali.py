#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-3 AŞAMA-3 (v2): İŞÇİ GÖVDE KAPALI FORM — süzme + doğru hizalama.
Düzeltmeler (v1 dersleri):
  · GÖVDE SÜZMESİ: 40 ≤ uzunluk ≤ 700 · 1 ≤ EBP-toplam ≤ 60 (dev
    ara-parçalar — EBP 30952/515462 gibi — Handler gövdesi DEĞİL,
    kanuni sınıf dışı; ayrı raporlanır).
  · BAYT BORUSU: girdi x = EBP-satırı SONRASI ilk DEĞİŞEN EAX düşük
    baytı (fetch satırı); çıkış = segment son değeri; formül
    AL = ((x−1)^0x48)−1; BL-rulo = borudan sonraki ilk BL değişimi,
    BL_yeni == BL_eski ^ AL.
  · DWORD BORUSU: f = EBP-satırı ÖNCESİ ECX (fetch satırı); gramer =
    sıkışık değer zinciri adımları; A1-çekirdek (add 0x4fea55aa) tespiti;
    aile-içi gramer-özdeşliği (sabitler dahil) örnekler arasında.
  · DISPATCH: yalnız imge-aralığı [0x10000000,0x10c00000) EDI hedefleri;
    delta == gövde-içi boru çıkışlarından biri.
  · ESI İŞARETÇİ TÜKETİMİ: gövde başına ESI+4 sayısı == bayt borusu
    sayısı (malzemeleştirici işaretçisi).
  · EBX KAPANIŞI: EBX@add ^ ECX_final ∈ gövde-içi eski EBX (679/679).
Çıktı: v431_3c_isci_kapali.json (üzerine yazar)
"""
import gzip
import json
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
IMG_LO, IMG_HI = 0x10000000, 0x10C00000
K_SABIT = 0x4fea55aa
ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}


def islem_sinifi(a, b):
    if b == (~a) & M32:
        return ('not', 0)
    if b == (-a) & M32:
        return ('neg', 0)
    if b == (a + 1) & M32:
        return ('inc', 0)
    if b == (a - 1) & M32:
        return ('dec', 0)
    c = (b - a) & M32
    if c not in (0, 1, M32):
        return ('add', c)
    x = a ^ b
    if x and x != M32:
        return ('xor', x)
    return ('bos', 0)


def sicrakstir(degerler):
    s = [degerler[0]]
    for v in degerler[1:]:
        if v != s[-1]:
            s.append(v)
    return s


print('iz yükleniyor (v427u2)...')
satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))
print(f'{len(satirlar):,} satır')
atesler = [i for i in range(len(satirlar)) if satirlar[i][1] in ADD_SITELERI]

govdeler = []
for k in range(1, len(atesler)):
    a, b = atesler[k - 1] + 1, atesler[k] + 1
    g = satirlar[a:b]
    if g:
        govdeler.append(g)

# ---- gövde ön-analiz + süzme ----
on_analiz = []
for g in govdeler:
    ebp_top = 0
    for j in range(len(g) - 1):
        ebp_top += g[j + 1][2][7] - g[j][2][7]
    on_analiz.append((g, ebp_top))
kanuni = [(g, t) for g, t in on_analiz if 40 <= len(g) <= 700 and 1 <= t <= 60]
disarida = len(govdeler) - len(kanuni)
print(f'{len(govdeler)} gövde · kanuni sınıf: {len(kanuni)} · '
      f'süzülen (dev/sınır): {disarida}')

ist = Counter()
dword_ist = {'toplam': 0, 'a1_cekirdek': 0, 'turler': Counter()}
bayt_ist = {'toplam': 0, 'al_formul': 0, 'bl_rulo_uyum': 0,
            'bl_rulo_toplam': 0}
dispatch_ist = {'ara': 0, 'uyum': 0}
esi_ist = {'govde': 0, 'uyum': 0}
ebx_ist = {'toplam': 0, 'uyum': 0}

aileler = defaultdict(list)          # imza → gövdeler
for g, t in kanuni:
    imza = tuple(e for _, e, _ in g)
    aileler[imza].append(g)

aile_rapor = []
aile_gramer_uyum = Counter()
for imza, ornekler in sorted(aileler.items(),
                             key=lambda kv: (-len(kv[1]))):
    uz = len(imza)
    ebp_t = None
    aile = {'uzunluk': uz, 'govde': len(ornekler),
            'giris': hex(imza[0]), 'cikis': hex(imza[-1]),
            'dword_boru': 0, 'bayt_boru': 0, 'a1_cekirdek': 0,
            'al_formul': 0, 'bl_rulo': 0, 'dispatch_ara': 0,
            'tam': []}
    gramer_kayit = defaultdict(list)   # boru indeksi → gramer tuple listesi
    for g in ornekler:
        ebp_olay = []
        for j in range(len(g) - 1):
            d = g[j + 1][2][7] - g[j][2][7]
            if d:
                ebp_olay.append((j + 1, d))
        ebp_t = sum(d for _, d in ebp_olay)
        govde_tam = True
        boru_cikislari = []
        n_bayt = 0
        # ---- dword boruları ----
        for k_e, (j0, d) in enumerate(ebp_olay):
            if d != 4:
                continue
            j1 = (ebp_olay[k_e + 1][0] if k_e + 1 < len(ebp_olay)
                  else len(g))
            degerler = [g[j][2][2] for j in range(max(0, j0 - 1),
                                                  min(j1, len(g)))]
            if len(degerler) < 2:
                continue
            sık = sicrakstir(degerler)
            f, cikis = sık[0], sık[-1]
            adimlar = tuple(islem_sinifi(a, b) for a, b in zip(sık, sık[1:]))
            gramer_kayit[k_e].append(adimlar)
            a1_var = any(a == 'add' and c == K_SABIT for a, c in adimlar)
            dword_ist['toplam'] += 1
            aile['dword_boru'] += 1
            if a1_var:
                dword_ist['a1_cekirdek'] += 1
                aile['a1_cekirdek'] += 1
            tur = ('A1' if a1_var else 'DİĞER') + (
                '+öncül' if adimlar and adimlar[0][0] in ('add', 'xor')
                else '')
            dword_ist['turler'][tur] += 1
            boru_cikislari.append(cikis)
        # ---- bayt boruları + BL rulo ----
        for k_e, (j0, d) in enumerate(ebp_olay):
            if d != 1:
                continue
            j1 = (ebp_olay[k_e + 1][0] if k_e + 1 < len(ebp_olay)
                  else len(g))
            n_bayt += 1
            al_dizi = [g[j][2][0] & 0xFF
                       for j in range(j0, min(j1, len(g)))]
            if not al_dizi:
                continue
            sık = sicrakstir(al_dizi)
            bayt_ist['toplam'] += 1
            aile['bayt_boru'] += 1
            if len(sık) >= 2:
                x, al = sık[0], sık[-1]
                al_beklenen = ((((x - 1) & 0xFF) ^ 0x48) - 1) & 0xFF
                if al == al_beklenen:
                    bayt_ist['al_formul'] += 1
                    aile['al_formul'] += 1
                # BL rulo: segment sonrası ilk BL değişimi
                bl_eski = None
                for j in range(j1, min(j1 + 10, len(g))):
                    bl = g[j][2][1] & 0xFF
                    if bl_eski is not None and bl != bl_eski:
                        bayt_ist['bl_rulo_toplam'] += 1
                        if bl == (bl_eski ^ al) & 0xFF:
                            bayt_ist['bl_rulo_uyum'] += 1
                            aile['bl_rulo'] += 1
                        else:
                            govde_tam = False
                        break
                    bl_eski = bl
        # ---- dispatch zinciri (imge-aralığı EDI) ----
        for j in range(1, len(g)):
            edi_once, edi_son = g[j - 1][2][5], g[j][2][5]
            if edi_son != edi_once and IMG_LO <= edi_son < IMG_HI:
                dispatch_ist['ara'] += 1
                aile['dispatch_ara'] += 1
                delta = (edi_son - edi_once) & M32
                if delta in boru_cikislari:
                    dispatch_ist['uyum'] += 1
        # ---- ESI işaretçi tüketimi ----
        esi_art4 = sum(1 for j in range(len(g) - 1)
                       if g[j + 1][2][4] - g[j][2][4] == 4)
        esi_ist['govde'] += 1
        if esi_art4 == n_bayt:
            esi_ist['uyum'] += 1
        # ---- EBX kapanışı ----
        n_son, e_son, r_son = g[-1]
        ebx_ist['toplam'] += 1
        if (r_son[1] ^ r_son[2]) in {g[j][2][1] for j in range(len(g) - 1)}:
            ebx_ist['uyum'] += 1
        else:
            govde_tam = False
        aile['tam'].append(govde_tam)
    # gramer özdeşliği: her boru indeksinde tüm örnekler aynı gramer mi?
    gramer_ozdes = all(len(set(gs)) == 1 for gs in gramer_kayit.values())
    aile_gramer_uyum[gramer_ozdes] += 1
    tam = all(aile['tam']) and aile['tam']
    aile['ebp_toplam'] = ebp_t
    aile['gramer_ozdes'] = gramer_ozdes
    aile['tam_cozum'] = bool(tam)
    del aile['tam']
    aile_rapor.append(aile)

tam_aile = sum(1 for a in aile_rapor if a['tam_cozum'])
tam_govde = sum(a['govde'] for a in aile_rapor if a['tam_cozum'])
SONUC = {
    'govde_toplam': len(govdeler),
    'kanuni_govde': len(kanuni),
    'suzulen_dev': disarida,
    'aile_toplam': len(aile_rapor),
    'aile_tam_cozum': tam_aile,
    'govde_tam_cozum': tam_govde,
    'gramer_ozdesligi': {
        'ozdes': aile_gramer_uyum[True], 'farkli': aile_gramer_uyum[False]},
    'dword_boru': dword_ist,
    'bayt_boru': bayt_ist,
    'dispatch_zinciri': dispatch_ist,
    'esi_isaretci_tuketimi': esi_ist,
    'ebx_kapanis': ebx_ist,
    'aileler': aile_rapor,
}
json.dump(SONUC, open(f'{W}/v431_3c_isci_kapali.json', 'w'), indent=1)

print(f'\nKANUNİ: {len(kanuni)} gövde · {len(aile_rapor)} aile · '
      f'TAM ÇÖZÜM: {tam_aile} aile ({tam_govde} gövde)')
print(f"gramer özdeşliği: {aile_gramer_uyum[True]} aile özdeş · "
      f"{aile_gramer_uyum[False]} farklı")
print(f"dword borusu: {dword_ist['toplam']} · A1 çekirdek "
      f"{dword_ist['a1_cekirdek']} · türler {dict(dword_ist['turler'])}")
print(f"bayt borusu: {bayt_ist['toplam']} · AL formül "
      f"{bayt_ist['al_formul']} · BL-rulo {bayt_ist['bl_rulo_uyum']}/"
      f"{bayt_ist['bl_rulo_toplam']}")
print(f"dispatch: {dispatch_ist['uyum']}/{dispatch_ist['ara']} "
      f"(imge-aralığı EDI)")
print(f"ESI+4 == bayt borusu: {esi_ist['uyum']}/{esi_ist['govde']}")
print(f"EBX kapanışı: {ebx_ist['uyum']}/{ebx_ist['toplam']}")
print('→ v431_3c_isci_kapali.json')
