#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-3a: İŞÇİ MODEL v4 — KAÇAK AİLELERİN UÇTAN-UCA KAPANIŞI.
V432-3b: 467 adayın %84'ü dört sınıfla kapandı (std 0x48 · dec · dec2 ·
not). Kalan ~73 'veri-bağımlı' aday: C1 formül sınıfı (g == ((x−1)^C)−1)
tutuyor ama C sabit değil — aday-aday değişiyor (0x7e, 0xfe, 0x57, …).

HİPOTEZ: C = f(BL) — işçinin dönen-anahtarı (BL-rulo). BL her baytta
BL ^= AL ile güncellenir → C'nin BL'den türemesi 'veri-bağımlı' görünümü
verir. Test:
  1) her kaçak aday için C1-C'yi hesapla (tüm g seçenekleriyle),
  2) C ↔ BL (ve BL türevleri: ~BL, BL^0x48, BL−1, 2·BL, BL_next…) korelasyonu,
  3) aile-bazlı uçtan-uca kapanış: aile, TÜM adayları birleşik gramerle
     (std/dec/dec2/not/BL-sınıfı) kapanıyorsa KAPALI.

Çıktı: v433_3a_isci_model_v4.json
"""
import json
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
print(f'{len(aileler)} aile (v427u2 gövdeleri)')

d3a = json.load(open(f'{W}/v432_3a_isci_model_v3.json'))
kacak = [a for a in d3a['aileler'] if a['sinif'] == 'İMZA-KAÇAĞI']
print(f'{len(kacak)} İMZA-KAÇAĞI aile')

# ---- aday toplama + C hesabı + BL korelasyonu ----
BL_TUREV = {
    'BL': lambda bl: bl,
    '~BL': lambda bl: (~bl) & 0xFF,
    'BL^0x48': lambda bl: bl ^ 0x48,
    'BL−1': lambda bl: (bl - 1) & 0xFF,
    'BL+1': lambda bl: (bl + 1) & 0xFF,
    '~BL^0x48': lambda bl: ((~bl) & 0xFF) ^ 0x48,
}

adaylar = []          # her aday: (aile_idx, x, g_secilen, C, BL, gidi, bl_sonraki)
aile_aday_say = defaultdict(int)
for ai, a in enumerate(kacak):
    giris, cikis = int(a['giris'], 16), int(a['cikis'], 16)
    for imza, ornekler_aile in aileler.items():
        if imza[0] == giris and imza[-1] == cikis and len(imza) == a['uzunluk']:
            for g, i_add in ornekler_aile:
                j = 0
                while j < len(g) - 1:
                    r1, r2 = g[j][2], g[j + 1][2]
                    al1, al2 = r1[0] & 0xFF, r2[0] & 0xFF
                    bl1 = r1[1] & 0xFF
                    if al2 == (al1 ^ bl1) & 0xFF and al1 != al2:
                        x = al2
                        bl_an = bl1
                        gidi = [al2]
                        k = j + 1
                        while k < len(g) - 1 and len(gidi) < 9:
                            v = g[k + 1][2][0] & 0xFF
                            if v != gidi[-1]:
                                gidi.append(v)
                            k += 1
                        aile_aday_say[ai] += 1
                        # tüm (g, C) çiftleri
                        ciftler = []
                        for g_deger in gidi[1:]:
                            C = ((g_deger + 1) & 0xFF) ^ ((x - 1) & 0xFF)
                            ciftler.append((g_deger, C))
                        # BL sonraki durumu (rulo): BL2 = BL ^ x (AL=x idi)
                        bl_sonraki = bl_an ^ x
                        adaylar.append({
                            'aile': ai, 'x': x, 'gidi': gidi,
                            'ciftler': ciftler, 'BL': bl_an,
                            'BL_sonraki': bl_sonraki})
                    j += 1

print(f'toplam aday: {len(adaylar)}')

# ---- BL korelasyonu: her adayda C'lerden biri BL-türeviyle eşleşiyor mu? ----
eslesme = Counter()          # (türev_adı) → kaç adayda en-az-bir C eşleşti
kapanan_aday_bl = 0
for ad in adaylar:
    bulundu = set()
    for (g_deger, C) in ad['ciftler']:
        for ad_t, f in BL_TUREV.items():
            if f(ad['BL']) == C:
                bulundu.add(ad_t)
        # sonraki BL ile de dene
        if (('BL_sonraki' if False else None)):
            pass
        for ad_t, f in BL_TUREV.items():
            if f(ad['BL_sonraki']) == C:
                bulundu.add(ad_t + '@sonraki')
    for ad_t in bulundu:
        eslesme[ad_t] += 1
    if bulundu:
        kapanan_aday_bl += 1
print(f'BL-türeviyle kapanan aday: {kapanan_aday_bl}/{len(adaylar)}')
print('türel dağılım:', dict(eslesme.most_common(10)))

# ---- klasör bazlı kapanış (V432 grameri + BL-sınıfı) ----
# V432 grameri: C1 sabitleri {0x48, 0x01, 0x00, 0xff} (std/dec/dec2/not)
V432_C = {0x48, 0x01, 0x00, 0xFF}
BL_FONK = {ad_t: f for ad_t, f in BL_TUREV.items()}


def aday_kapanir(ad):
    """V432 sabit grameri veya BL-türev sınıfıyla aday kapanıyor mu?
    En-küçük-öncelik: V432 sabitleri; sonra BL-türevleri (belirsizliği
    azaltmak için ilk gidi değeri tercih edilir — borunun hedefi
    genelde x'ten hemen sonraki AL geçişidir)."""
    if len(ad['ciftler']) >= 1:
        g0, C0 = ad['ciftler'][0]
        if C0 in V432_C:
            return ('sabit', C0)
    for (g_deger, C) in ad['ciftler']:
        if C in V432_C:
            return ('sabit-geç', C)
    for (g_deger, C) in ad['ciftler']:
        for ad_t, f in BL_FONK.items():
            if f(ad['BL']) == C:
                return (f'BL:{ad_t}', C)
    return None


aile_durum = defaultdict(lambda: {'kapali': 0, 'toplam': 0})
for ad in adaylar:
    d = aday_kapanir(ad)
    aile_durum[ad['aile']]['toplam'] += 1
    if d:
        aile_durum[ad['aile']]['kapali'] += 1
        ad['kapanis'] = d
tam_kapali = sum(1 for v in aile_durum.values() if v['kapali'] == v['toplam'])
kismi = sum(1 for v in aile_durum.values() if 0 < v['kapali'] < v['toplam'])
acik = sum(1 for v in aile_durum.values() if v['kapali'] == 0)
print(f'\naile kapanışı: TAM {tam_kapali} · KISMİ {kismi} · AÇIK {acik} '
      f'(adayı olan {len(aile_durum)} kaçak aileden)')

# sınıf dağılımı
sinif_dag = Counter(ad['kapanis'][0] for ad in adaylar if ad.get('kapanis'))
print('kapanış sınıfı dağılımı:', dict(sinif_dag))

SONUC = {
    'model': 'v4 — V432 dört-sabit grameri + BL-türevli sabit sınıfı',
    'aday': len(adaylar),
    'bl_turev_eslesme': {k: v for k, v in eslesme.most_common()},
    'bl_ile_kapanan': kapanan_aday_bl,
    'aile_kapanis': {'TAM': tam_kapali, 'KISMİ': kismi, 'AÇIK': acik,
                     'adayli_aile': len(aile_durum)},
    'sinif_dagilimi': dict(sinif_dag),
    'ornek_kapananlar': [
        {'aile_giris': kacak[ad['aile']]['giris'], 'x': hex(ad['x']),
         'BL': hex(ad['BL']), 'gidi': [hex(v) for v in ad['gidi']],
         'kapanis': ad.get('kapanis')} for ad in adaylar[:12]],
}
json.dump(SONUC, open(f'{W}/v433_3a_isci_model_v4.json', 'w'), indent=1,
          ensure_ascii=False)
print('→ v433_3a_isci_model_v4.json')
