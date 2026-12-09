#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V465: 0x2f70f8 / 0x2f710c VM DURUM MAKİNESİ TAM HARİTASI (V463 uzatma önerisi).

Bilinen (V461):
- #11 = [0x2f710c] kopyası: {131,135,147,151} = 0x83|bit2|bit4 (faz sözcüğü)
  · bit4 = (t mod 8 ∈ {1..5}) — 126/126 sıfır istisna
  · bit2 = periyot-48, [30,45] bitişik kusur bloğu
  · t↔t+96 özdeşlik (karakterden bağımsız)
- #1 = [0x2f70f8] kopyası: {2,6} = 0x2|bit2 (tip sözcüğü; 69×0x2 / 57×0x6)
  · üretici kural VM-içi durum makinesinde (bu turun hedefi)

Bu tur: iki sözcüğün TAM durum makinesi haritası — ayrı ayrı + birleşik
(8 durum) + geçiş tablosu + determinizm + karakter bağımsızlığı.
"""
import json
import math

W = '/home/z/my-project/work/v393'

d = json.load(open(f'{W}/v461_acik_kanallar.json'))
k1_dizi = d['kanal_1']['dizi']      # tip sözcüğü (0x2f70f8 kopyası)
k11_dizi = d['kanal_11']['dizi']    # faz sözcüğü (0x2f710c kopyası)
mesaj = json.load(open(f'{W}/v445u1_ozet.json'))['olay_metin']
N = len(k11_dizi)
assert len(k1_dizi) == N == len(mesaj) == 126, (len(k1_dizi), N, len(mesaj))

# t indeksleme: 0..125 (V461f ile AYNI — 0-tabanlı dizi konumu = tur sayacı)
T = list(range(N))   # 0-tabanlı

# ---------------------------------------------------------------- ayrıştırma
faz_b2 = [1 if (v >> 2) & 1 else 0 for v in k11_dizi]   # faz bit2
faz_b4 = [1 if (v >> 4) & 1 else 0 for v in k11_dizi]   # faz bit4
faz_taban = [v & ~0x14 for v in k11_dizi]               # 0x83 sabit mi?
tip_b2 = [1 if (v >> 2) & 1 else 0 for v in k1_dizi]    # tip bit2
tip_taban = [v & ~0x4 for v in k1_dizi]                 # 0x2 sabit mi?

rapor = {'tur': 'V465 VM durum makinesi haritası',
         'kaynak_hucreler': {'faz': '0x2f710c', 'tip': '0x2f70f8'},
         'n_tur': N}

# --- 1) FAZ SÖZCÜĞÜ (0x2f710c) -------------------------------------------
rapor['faz_sozcuk'] = {
    'taban_sabit_0x83': len(set(faz_taban)) == 1 and faz_taban[0] == 0x83,
    'degerler': sorted(set(k11_dizi)),
    'indeksleme': '0-tabanlı (V461f ile özdeş)',
}

# bit4 yasası: (t mod 8 ∈ {1..5}) — 0-tabanlı t
b4_kural_uyum = sum(1 for i, t in enumerate(T)
                    if faz_b4[i] == (1 if t % 8 in {1, 2, 3, 4, 5} else 0))
rapor['faz_sozcuk']['bit4_kesin'] = f'{b4_kural_uyum}/{N}'

# bit2: periyot-48 taban desen + ORTA BLOK TERS PENCERESİ (V465 keşfi):
# lag-48 kusurları i∈[30,45] → İKİNCİ blokta (i∈[78,93]) desen TERS;
# lag-96 kusuru 0 → üçüncü blok tekrar temiz
taban = list(faz_b2[:48])                              # i=0..47 temiz desen
ters_pencere = [(i, faz_b2[i]) for i in range(48, 96)
                if faz_b2[i] != taban[i - 48]]
ters_uyum = sum(1 for i, v in ters_pencere
                if v == 1 - taban[i - 48])
temiz2 = [i for i in range(48, 96) if i - 48 not in [k for k, _ in ters_pencere]]
dis_uyum = sum(1 for i in list(range(0, 48)) + list(range(96, N))
               if faz_b2[i] == taban[i % 48])
# lag-48/lag-96 kusur sayıları
def lag_kusur(lag):
    return [i for i in range(N - lag) if faz_b2[i] != faz_b2[i + lag]]
k48 = lag_kusur(48)
k96 = lag_kusur(96)
rapor['faz_sozcuk']['bit2_taban_periyot'] = 48
rapor['faz_sozcuk']['bit2_taban_desen_i0_47'] = ''.join(map(str, taban))
rapor['faz_sozcuk']['bit2_yapi'] = {
    'lag48_kusur_konumlari': k48,
    'lag48_kusur_sayisi': len(k48),
    'lag96_kusur_sayisi': len(k96),
    'yasa': 'b2(t) = B[t mod 48] XOR (48<=t<96 AND 30<=t mod 48<=45)',
    'orta_blok_ters_pencere': [48 + 30, 48 + 45],
    'ters_pencere_kontrol': f'{ters_uyum}/{len(ters_pencere)} (tamamı tabanın tersi)',
    'temiz_bolgeler_uyum': f'{dis_uyum}/{48 + (N - 96)}',
}

# t↔t+96 özdeşlik (faz)
ozdeş96_faz = sum(1 for i in range(N - 96) if k11_dizi[i] == k11_dizi[i + 96])
rapor['faz_sozcuk']['t_t96_ozdeslik'] = f'{ozdeş96_faz}/{N - 96}'

# --- 2) TİP SÖZCÜĞÜ (0x2f70f8) --------------------------------------------
rapor['tip_sozcuk'] = {
    'taban_sabit_0x2': len(set(tip_taban)) == 1 and tip_taban[0] == 2,
    'degerler': sorted(set(k1_dizi)),
    'sayim': {'0x2': k1_dizi.count(2), '0x6': k1_dizi.count(6)},
}

# t↔t+96 özdeşlik (tip)
ozdes96_tip = sum(1 for i in range(N - 96) if k1_dizi[i] == k1_dizi[i + 96])
rapor['tip_sozcuk']['t_t96_ozdeslik'] = f'{ozdes96_tip}/{N - 96}'

# periyodisite: tam özdeşlik arayan tüm gecikmeler
periyotlar = []
for g in range(1, N):
    u = sum(1 for i in range(N - g) if tip_b2[i] == tip_b2[i + g])
    if u == N - g:
        periyotlar.append(g)
rapor['tip_sozcuk']['tam_periyotlar'] = periyotlar

# otokorelasyon (bit düzeyinde, en güçlü 5 gecikme)
def otokor(x):
    n = len(x)
    m = sum(x) / n
    denom = sum((v - m) ** 2 for v in x) or 1
    out = {}
    for g in range(1, min(97, n)):
        num = sum((x[i] - m) * (x[i + g] - m) for i in range(n - g))
        out[g] = num / denom
    return out

ok_tip = otokor(tip_b2)
en_iyi = sorted(ok_tip.items(), key=lambda kv: -abs(kv[1]))[:5]
rapor['tip_sozcuk']['otokorelasyon_top5'] = {f'gecikme_{g}': round(v, 3) for g, v in en_iyi}

# Markov geçiş matrisi (bit2: 0→0, 0→1, 1→0, 1→1)
gm = {'0->0': 0, '0->1': 0, '1->0': 0, '1->1': 0}
for i in range(N - 1):
    gm[f'{tip_b2[i]}->{tip_b2[i+1]}'] += 1
rapor['tip_sozcuk']['gecis_matrisi'] = gm

# koşullu olasılıklar
top0 = gm['0->0'] + gm['0->1']
top1 = gm['1->0'] + gm['1->1']
rapor['tip_sozcuk']['kosullu'] = {
    'P(1|0)': round(gm['0->1'] / top0, 3) if top0 else None,
    'P(1|1)': round(gm['1->1'] / top1, 3) if top1 else None,
}

# run-length analizi
runs = []
cur = tip_b2[0]
uz = 1
for b in tip_b2[1:]:
    if b == cur:
        uz += 1
    else:
        runs.append((cur, uz))
        cur, uz = b, 1
runs.append((cur, uz))
rapor['tip_sozcuk']['run_length'] = {
    'sayi': len(runs),
    'dagilim': {str(u): sum(1 for _, x in runs if x == u) for _, u in runs},
    'maks': max(x for _, x in runs),
}

# faz bitleriyle eş-yapı: tip_b2 = faz_b2 mi? faz_b4 mü? tersleri?
for isim, ref in [('faz_b2', faz_b2), ('faz_b4', faz_b4),
                  ('faz_b2_ters', [1 - x for x in faz_b2]),
                  ('faz_b4_ters', [1 - x for x in faz_b4])]:
    u = sum(1 for i in range(N) if tip_b2[i] == ref[i])
    rapor['tip_sozcuk'][f'es_yapi_{isim}'] = f'{u}/{N}'

# karakter bağımlılığı: sınıf / kod-paritesi / bit0..6
def sinif(c):
    if c.isupper():
        return 'buyuk'
    if c.islower():
        return 'kucuk'
    if c == ' ':
        return 'bosluk'
    if c == '\n':
        return 'yenisatir'
    return 'noktalama'

uyum_sinif = 0
for i in range(N):
    s = sinif(mesaj[i])
    if (s in ('buyuk', 'kucuk', 'bosluk')) == (tip_b2[i] == 0):
        uyum_sinif += 1
rapor['tip_sozcuk']['karakter_sinif_uyum'] = f'{uyum_sinif}/{N}'

kod_testleri = {}
for bit in range(7):
    u = sum(1 for i in range(N) if ((ord(mesaj[i]) >> bit) & 1) == tip_b2[i])
    kod_testleri[f'kod_bit{bit}'] = f'{u}/{N}'
u = sum(1 for i in range(N) if (ord(mesaj[i]) % 2) == tip_b2[i])
kod_testleri['kod_parite'] = f'{u}/{N}'
rapor['tip_sozcuk']['kod_bit_testleri'] = kod_testleri

# t mod k belirleyiciliği: her k için (t mod k) → tip_b2 fonksiyonel mi?
belirleyici = []
for k in range(2, 97):
    gosterme = {}
    tutarli = True
    for i, t in enumerate(T):
        r = t % k
        if r in gosterme:
            if gosterme[r] != tip_b2[i]:
                tutarli = False
                break
        else:
            gosterme[r] = tip_b2[i]
    if tutarli:
        belirleyici.append(k)
rapor['tip_sozcuk']['t_mod_k_belirleyici'] = belirleyici

# karakter → tip_b2 fonksiyonel mi? (aynı karakter her zaman aynı bit?)
kar_gosterme = {}
kar_tutarli = True
for i in range(N):
    c = mesaj[i]
    if c in kar_gosterme:
        if kar_gosterme[c] != tip_b2[i]:
            kar_tutarli = False
            break
    else:
        kar_gosterme[c] = tip_b2[i]
rapor['tip_sozcuk']['karakter_fonksiyonel'] = kar_tutarli

# KARAKTER SINIFLANDIRICI TABLOSU (V465 keşfi — 126/126 fonksiyonel)
if kar_tutarli:
    sinif0 = sorted(kar_gosterme, key=ord)
    rapor['tip_sozcuk']['siniflandirici'] = {
        'kural': 'tip_b2 = f(karakter) — iki-sınıf karakter sınıflandırıcısı',
        'sinif_0x2': [repr(c) for c in sinif0 if kar_gosterme[c] == 0],
        'sinif_0x6': [repr(c) for c in sinif0 if kar_gosterme[c] == 1],
        'tekil_karakter': len(sinif0),
        'coklu_esleme': 0,
        'sesli_testi': 'DÜŞTÜ (a,u→0; e,i,o→1 — dilbilgisel değil)',
        'yorum': 'VM iç veri-yolu etiketi: karakterin VM içindeki işleme yolunu '
                 'etiketler (çok-yazarlı 0x2f70f8 trafiğinden) — mesaj '
                 'anlamından bağımsız, VM-yönlendirme sınıfı',
    }

# --- 3) BİRLEŞİK DURUM MAKİNESİ (8 durum) ---------------------------------
durumlar = []
for i in range(N):
    durumlar.append((k11_dizi[i], k1_dizi[i]))   # (faz, tip) çifti
durum_sayim = {}
for s in durumlar:
    durum_sayim[s] = durum_sayim.get(s, 0) + 1
rapor['birlesik'] = {
    'durum_uzayi': [f'faz=0x{f:x}|tip=0x{t:x}' for f, t in sorted(set(durumlar))],
    'gorulen_durum_sayisi': len(set(durumlar)),
    'durum_sayim': {f'faz=0x{f:x}|tip=0x{t:x}': c for (f, t), c in
                    sorted(durum_sayim.items())},
}

# geçiş tablosu: durum(t)→durum(t+1); determinizm = tek_succesor?
gecis = {}
for i in range(N - 1):
    a, b = durumlar[i], durumlar[i + 1]
    gecis.setdefault(f'faz=0x{a[0]:x}|tip=0x{a[1]:x}', {}).setdefault(
        f'faz=0x{b[0]:x}|tip=0x{b[1]:x}', 0)
    gecis[f'faz=0x{a[0]:x}|tip=0x{a[1]:x}'][f'faz=0x{b[0]:x}|tip=0x{b[1]:x}'] += 1
cok_succ = {k: v for k, v in gecis.items() if len(v) > 1}
rapor['birlesik']['gecis_tablosu'] = gecis
rapor['birlesik']['determinizm'] = {
    'tek_succesorlu_durum': sum(1 for v in gecis.values() if len(v) == 1),
    'cok_succesorlu_durum_sayisi': len(cok_succ),
    'cok_succesorlu': {k: v for k, v in list(cok_succ.items())[:6]},
}

# genişletilmiş durum: (t mod 8, faz, tip) → determinizm? (0-tabanlı)
gecis2 = {}
for i in range(N - 1):
    a = (T[i] % 8, durumlar[i][0], durumlar[i][1])
    b = (T[i + 1] % 8, durumlar[i + 1][0], durumlar[i + 1][1])
    gecis2.setdefault(repr(a), set()).add(repr(b))
rapor['birlesik']['genisletilmis_tmod8_determinizm'] = {
    'toplam_durum': len(gecis2),
    'belirsiz_durum': sum(1 for v in gecis2.values() if len(v) > 1),
}

# tam durum: (t mod 48, tip_b2) → faz tamamen belirlenir mi?
# (faz zaten t'nin fonksiyonu; tip'in t mod 48'den belirlenip belirlenmediği)
g48 = {}
tutarli48 = True
for i, t in enumerate(T):
    k = t % 48
    if k in g48:
        if g48[k] != tip_b2[i]:
            tutarli48 = False
            break
    else:
        g48[k] = tip_b2[i]
rapor['tip_sozcuk']['t_mod48_belirleyici'] = tutarli48

# --- 4) SAĞLAMA: faz sözcüğünün TAM üretimi t'den (0-tabanlı) -------------
# TAM FORMÜL (V465): b4 = (t mod 8 ∈ {1..5}); b2 = B[t%48] XOR orta-blok pencere
faz_tam_uyum = 0
faz_kusur = []
for t in range(N):
    inv = 1 if (48 <= t < 96 and 30 <= t % 48 <= 45) else 0
    beklenen_b2 = taban[t % 48] ^ inv
    beklenen_b4 = 1 if t % 8 in {1, 2, 3, 4, 5} else 0
    beklenen = 0x83 | (beklenen_b2 << 2) | (beklenen_b4 << 4)
    if k11_dizi[t] == beklenen:
        faz_tam_uyum += 1
    else:
        faz_kusur.append({'t': t, 'gelen': k11_dizi[t], 'beklenen': beklenen})
rapor['faz_sozcuk']['tam_uretim_formulu'] = (
    'faz(t) = 0x83 | (b2(t)<<2) | (b4(t)<<4); b4=(t mod 8 ∈ {1..5}); '
    'b2=B[t mod 48] XOR [48<=t<96 AND 30<=t mod 48<=45]')
rapor['faz_sozcuk']['tam_uretim_t_den_uyum'] = f'{faz_tam_uyum}/{N}'
rapor['faz_sozcuk']['uretim_kusurlari'] = faz_kusur[:16]

# --- 5) tur-geçiş bağlamı: fringe 0x1060533d (#17 = t+1 yazarı) ----------
# faz makinesi t'yi izliyor: her tur t→t+1 geçişi fringe handler'ın #17
# yazısıyla senkron. Durum makinesi tur-başı reset yok — t sürekli artıyor.
rapor['tur_gecisi'] = {
    'fringe_handler': '0x1060533d',
    'rol': '#17 (t+1) yazarı — tur geçişinde t sayacını ilerletir',
    'faz_makinesi': "t'nin SAF FONKSİYONU (karakterden bagimsiz - t<->t+96 ozdeslik)",
    'not': 'faz = tam zamanlı kontrol akışı; tip = veri-yolu etiketi',
}

cikti = f'{W}/v465_vm_durum_makinesi.json'
json.dump(rapor, open(cikti, 'w'), indent=1, ensure_ascii=False)
print(json.dumps(rapor, indent=1, ensure_ascii=False))
print(f'\n→ {cikti}')
