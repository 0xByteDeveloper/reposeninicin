#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432-3: KALAN 46 AİLENİN SINIFLANDIRMASI + MODEL v3.
V431-3d: 120 aileden 74'ü uçtan-uca %100; 46 aile tam değil (çoğunda
bayt_boru < dword_boru veya 0). Bu betik her başarısız aileyi teşhis eder:
  A) YAPISAL-BAYTSIZ : gövdede bayt-boru ADAYI bile yok (AL^BL geçişi
     hiç görünmemiş) → işçi gövdesi gerçekten yalnız dword işi yapıyor
     (malzemeleştirici yok) — model v3'ün 1. sınıfı; KAPALI sayılır.
  B) İMZA-KAÇAĞI    : aday var ama boru tamamlanmamış (AL-dizisi hedefe
     ulaşmamış) → sayaç + örnek (V433 malzemesi).
  C) DWORD-EKSIK    : xor-EBX imzası bazı gövdelerde hiç yok.
Ayrıca: BL-rulo 720/721'in TEK istisnası teşhis edilir.
Çıktı: v432_3a_isci_model_v3.json
"""
import gzip
import json
import time
T0 = time.time()
from collections import defaultdict

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
IMG_LO, IMG_HI = 0x10000000, 0x10C00000
K_SABIT = 0x4fea55aa
X2_XOR = 0x271E77E2
ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}

print('iz yükleniyor (pickle önbellek)...')
import pickle
with open(f'{W}/v427u2_iz_ozet.pkl', 'rb') as f:
    ham = pickle.load(f)
# (insn, eip, EAX, EBX, ECX, ESI, EDI, EBP) -> 3d formatına çevir
satirlar = [(n, e, [eax, ebx, ecx, 0, esi, edi, 0, ebp])
            for n, e, eax, ebx, ecx, esi, edi, ebp in ham]
print(f'{len(satirlar):,} satır · {time.time()-T0:.0f} sn', flush=True)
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
print(f'{len(govdeler)} gövde · kanuni: {len(kanuni)} · {time.time()-T0:.0f} sn', flush=True)

aileler = defaultdict(list)
for g, i_add in kanuni:
    aileler[tuple(e for _, e, _ in g)].append((g, i_add))

# BL-rulo istisnası + sınıflandırma
bl_istisna = []
sinif_tablosu = []
_sayac = 0
for imza, ornekler in sorted(aileler.items(), key=lambda kv: -len(kv[1])):
    _sayac += 1
    print(f'   aile {_sayac}: uzunluk={len(imza)} govde={len(ornekler)} '
          f'{time.time()-T0:.1f} sn', flush=True)
    govde = len(ornekler)
    dword_tam = 0
    bayt_aday = 0
    bayt_tam = 0
    al_degisim = 0
    esi_art4_top = 0
    eksik_detay = []
    for g, i_add in ornekler:
        # dword boruları (xor-EBX imzası)
        j = 0
        d_tam = 0
        while j < len(g) - 1:
            n1, e1, r1 = g[j]
            n2, e2, r2 = g[j + 1]
            if r2[2] == (r1[2] ^ r2[1]) & M32 and r2[2] != r1[2]:
                f_raw, gv = r1[2], r2[2]
                beklenen_a1 = (K_SABIT - gv) & M32
                k = j + 1
                adimlar = []
                while k < len(g) - 1 and len(adimlar) < 5:
                    ra, rb = g[k][2][2], g[k + 1][2][2]
                    if rb == ra:
                        k += 1
                        continue
                    adimlar.append((ra, rb))
                    k += 1
                a1 = (len(adimlar) >= 5 and
                      adimlar[0][1] == (~adimlar[0][0]) & M32 and
                      adimlar[1][1] == (adimlar[1][0] + K_SABIT) & M32 and
                      adimlar[2][1] == (-adimlar[2][0]) & M32 and
                      adimlar[3][1] == (adimlar[3][0] - 1) & M32 and
                      adimlar[4][1] == (-adimlar[4][0]) & M32)
                x2 = (len(adimlar) >= 4 and
                      adimlar[0][1] == (-adimlar[0][0]) & M32 and
                      adimlar[1][1] == ((adimlar[1][0] >> 17) |
                                        (adimlar[1][0] << 15)) & M32 and
                      adimlar[2][1] == (adimlar[2][0] - 1) & M32 and
                      adimlar[3][1] == (adimlar[3][0] ^ X2_XOR))
                if a1 or x2:
                    if a1:
                        out = adimlar[4][1]
                        beklenen = beklenen_a1
                    else:
                        out = adimlar[3][1]
                        t = (-gv) & M32
                        beklenen = ((((t >> 17) | (t << 15)) & M32) - 1) & M32
                        beklenen ^= X2_XOR
                    if out == beklenen:
                        d_tam += 1
                    j = k
                    continue
            j += 1
        # bayt boruları (xor-BL imzası) + AL değişimleri
        j = 0
        b_tam = 0
        b_aday = 0
        while j < len(g) - 1:
            n1, e1, r1 = g[j]
            n2, e2, r2 = g[j + 1]
            al1, al2 = r1[0] & 0xFF, r2[0] & 0xFF
            if al1 != al2:
                al_degisim += 1
            if al2 == (al1 ^ (r1[1] & 0xFF)) & 0xFF and al1 != al2:
                b_aday += 1
                bayt_aday += 1
                raw, x = al1, al2
                al_beklenen = ((((x - 1) & 0xFF) ^ 0x48) - 1) & 0xFF
                k = j + 1
                dizi = [al2]
                while k < len(g) - 1 and len(dizi) < 6:
                    v = g[k + 1][2][0] & 0xFF
                    if v != dizi[-1]:
                        dizi.append(v)
                        if v == al_beklenen:
                            break
                    k += 1
                if dizi[-1] == al_beklenen and len(dizi) >= 4:
                    b_tam += 1
                    bayt_tam += 1
                    # BL-rulo istisna avı
                    bl_eski = None
                    for jj in range(k + 1, min(k + 14, len(g))):
                        bl = g[jj][2][1] & 0xFF
                        if bl_eski is not None and bl != bl_eski:
                            if bl != (bl_eski ^ al_beklenen) & 0xFF:
                                bl_istisna.append({
                                    'govde_bas': g[0][0], 'al_beklenen': al_beklenen,
                                    'bl_eski': bl_eski, 'bl_yeni': bl,
                                    'beklenen_rulo': (bl_eski ^ al_beklenen) & 0xFF})
                            break
                        bl_eski = bl
                    j = k
                    continue
            j += 1
        esi_art4 = sum(1 for j in range(len(g) - 1)
                       if g[j + 1][2][4] - g[j][2][4] == 4)
        esi_art4_top += esi_art4
        if d_tam == 0:
            eksik_detay.append('dword-yok')
        dword_tam += d_tam

    # sınıflandırma
    if bayt_aday == 0 and al_degisim == 0:
        sinif = 'YAPISAL-BAYTSIZ'
    elif bayt_aday == 0:
        sinif = 'YAPISAL-BAYTSIZ(AL-değişir, aday yok)'
    elif bayt_tam < bayt_aday or bayt_tam < govde:
        sinif = 'İMZA-KAÇAĞI'
    elif 'dword-yok' in eksik_detay or dword_tam < govde:
        sinif = 'DWORD-EKSIK'
    else:
        sinif = 'TAM'
    sinif_tablosu.append({
        'giris': hex(imza[0]), 'cikis': hex(imza[-1]), 'uzunluk': len(imza),
        'govde': govde, 'dword_tam': dword_tam,
        'bayt_aday': bayt_aday, 'bayt_tam': bayt_tam,
        'al_degisim': al_degisim, 'esi_art4': esi_art4_top,
        'sinif': sinif})

say = defaultdict(int)
for s in sinif_tablosu:
    say[s['sinif']] += 1
print('SINIF TABLOSU:')
for s, n in sorted(say.items(), key=lambda kv: -kv[1]):
    print(f'   {s:36s} {n} aile')
print(f'BL-rulo istisnaları: {len(bl_istisna)}')
for e in bl_istisna[:3]:
    print(f"   @{e['govde_bas']:,}: AL_beklenen {e['al_beklenen']:#04x} · "
          f"BL {e['bl_eski']:#04x}→{e['bl_yeni']:#04x} "
          f"(beklenen {e['beklenen_rulo']:#04x})")

SONUC = {
    'aile_sayisi': len(sinif_tablosu),
    'sinif_dagilimi': dict(say),
    'aileler': sinif_tablosu,
    'bl_istisnalar': bl_istisna,
    'model_v3': {
        'sinif_1': 'TAM — dword+bayt borusu kapalı (V431-3d: 74 aile)',
        'sinif_2': 'YAPISAL-BAYTSIZ — işçi yalnız dword işi yapar; '
                   'malzemeleştirici/yürüyen-anahtar bayt kanalı YOK; '
                   'AL gövde boyunca değişmez → bayt borusu tanım gereği '
                   'boş; KAPALI sayılır (dword borusu + dispatch geçerli)',
        'sinif_3': 'İMZA-KAÇAĞI — aday var, AL-dizisi hedefe ulaşmamış; '
                   'V433: hedef-formül varyantı (0x48 maskesi/sıra)',
        'not': 'model v3 = iki-sınıflı işçi gövde modeli: baytlı (üretici '
               'ailesi — malzemeleştirici [ESP+AL]) ve baytsız (dword-only)'}}
json.dump(SONUC, open(f'{W}/v432_3a_isci_model_v3.json', 'w'), indent=1)
print('→ v432_3a_isci_model_v3.json')
