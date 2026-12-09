#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V457-2: DFG DEĞER-DÜZLEMİ — hücre rolleri + tur-değişken değerler.

V457-1: 75 L1 handler'ın hücre kümeleri TUR-DEĞİŞMEZ (Jaccard 1,0 —
graf sabit ikili yapı). Bu betik değer tarafını çözer:
  1) 38 yaz-hücresinin TUR BAŞINA değer dizileri: tur0↔tur125 özdeş mi?
     → ANAHTAR DÜZLEMİ (değer de sabit) / VERİ DÜZLEMİ (değer sayaçlı);
  2) hücre rolleri: tur-düzeyde yalnız-okunan / yalnız-yazılan / both;
  3) SAYAÇ AVI: değer dizisi 0,1,2,…(veya 125→0) giden hücre = tur
     sayacı (SING t-hücresi [0x2f705c] ailesi — MOB ayna?);
  4) ikili graf yoğunluğu: handler×hücre bitişiklik matrisi özeti;
  5) EBP imleç deltası (L1 fetch hacmi) handler başına.
Çıktı: work/v393/v457_2_dfg_deger_duzlemi.json
"""
import bisect
import gzip
import json
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt.gz'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0
BAS, SON = 123_230_564, 127_450_058
PERIYOT = 238

# dispatch dizisi
dispatchler = []
with gzip.open(IZ, 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip == L1_DISP or eip == L2_DISP:
            n = int(p[0])
            if n < BAS - 1000:
                continue
            if n > SON + 100000:
                break
            dispatchler.append((n, 'L1' if eip == L1_DISP else 'L2'))
bolge = [d for d in dispatchler if BAS <= d[0] <= SON]
N = len(bolge)
KAYMA = N % PERIYOT
TUR_SAYI = N // PERIYOT
n_dizi = [d[0] for d in bolge]
son_pencere = dispatchler[-1][0]


def pencere_bul(insn):
    i = bisect.bisect_right(n_dizi, insn) - 1
    if i < 0:
        return None
    ust = n_dizi[i + 1] if i + 1 < N else son_pencere
    return i if insn <= ust else None


def tur_of(i):
    return (i - KAYMA) // PERIYOT if i >= KAYMA else -1


# yazma olayları: [insn, addr, size, value, eip]
yazma = json.load(open(f'{W}/v445u1_olay_yazma.json'))
i0y = bisect.bisect_left([r[0] for r in yazma], BAS)
i1y = bisect.bisect_right([r[0] for r in yazma], SON)
bolge_yazma = yazma[i0y:i1y]
okuma = json.load(open(f'{W}/v445u1_olay_okuma.json'))
i0o = bisect.bisect_left([r[0] for r in okuma], BAS)
i1o = bisect.bisect_right([r[0] for r in okuma], SON)
bolge_okuma = okuma[i0o:i1o]

# tur → hücre → değer dizisi (yazma sırasıyla)
tur_yaz_deger = defaultdict(lambda: defaultdict(list))
tur_oku_gor = defaultdict(lambda: Counter())
for r in bolge_yazma:
    i = pencere_bul(r[0])
    if i is None:
        continue
    t = tur_of(i)
    if t < 0:
        continue
    tur_yaz_deger[t][int(r[1], 16)].append((int(r[3], 16), r[2]))
for r in bolge_okuma:
    i = pencere_bul(r[0])
    if i is None:
        continue
    t = tur_of(i)
    if t < 0:
        continue
    tur_oku_gor[t][int(r[1], 16)] += 1

print(f'tur sayısı: {TUR_SAYI} · yaz-hücre (tur0): {len(tur_yaz_deger[0])}')

# 1) değer-düzlemi sınıflandırması
hucre_duzlem = {}
for cell in sorted(tur_yaz_deger[0]):
    diziler = [tuple(v for v, _s in tur_yaz_deger[t][cell])
               for t in range(TUR_SAYI) if cell in tur_yaz_deger[t]]
    sabit = all(d == diziler[0] for d in diziler[1:]) if diziler else False
    genislik = Counter(s for _v, s in tur_yaz_deger[0][cell]).most_common(1)
    # sayaç avı: değerler ardışık artıyor mu? (ilk 8 tura bak)
    ilk_degerler = [d[0] if d else None for d in diziler[:8]]
    artisli = all(a is not None and b is not None and b - a == 1
                  for a, b in zip(ilk_degerler, ilk_degerler[1:])) \
        if len(ilk_degerler) >= 4 else False
    hucre_duzlem[hex(cell)] = {
        'duzlem': 'ANAHTAR' if sabit else 'VERİ',
        'yaz_sayi_tur0': len(diziler[0]) if diziler else 0,
        'genislik': genislik[0][0] if genislik else None,
        'ilk_degerler': [hex(v) if v is not None else None
                         for v in ilk_degerler[:6]],
        'sabit_dizi': sabit,
        'ardisila_artan': artisli}

anahtar = [h for h, v in hucre_duzlem.items() if v['duzlem'] == 'ANAHTAR']
veri = [h for h, v in hucre_duzlem.items() if v['duzlem'] == 'VERİ']
sayac_aday = [h for h, v in hucre_duzlem.items() if v['ardisila_artan']]
print(f'ANAHTAR düzlemi: {len(anahtar)} hücre · VERİ düzlemi: {len(veri)}')
print(f'sayaç adayı (ardışıl artan): {sayac_aday}')

# 2) hücre rolleri (tur-düzey)
tur0_yaz = set(tur_yaz_deger[0])
tur0_oku = set(tur_oku_gor[0])
rol_yalniz_oku = sorted(tur0_oku - tur0_yaz)
rol_yalniz_yaz = sorted(tur0_yaz - tur0_oku)
print(f'yalnız-okunan: {[hex(a) for a in rol_yalniz_oku]} · '
      f'yalnız-yazılan: {[hex(a) for a in rol_yalniz_yaz]}')

# 3) ikili graf: handler×hücre (v457_1 çıktısından)
dfg = json.load(open(f'{W}/v457_1_handler_dfg_l1.json'))
bitisik = 0
toplam_olasi = 0
for h, v in dfg['roller'].items():
    bitisik += v['oku_hucre'] + v['yaz_hucre']
    toplam_olasi += 2 * 76
print(f'ikili graf: {bitisik:,} kenar (handler→hücre) · '
      f"yoğunluk {bitisik / (76 * (len(tur0_oku | tur0_yaz))):.3f}")

# 4) EBP deltası (v457_1'den özet)
ebp_ort = [v['ebp_delta_ort'] for v in dfg['roller'].values()
           if v['ebp_delta_ort'] is not None]
ebp_hist = Counter(round(x) for x in ebp_ort)
print(f'EBP delta (L1 imleç) dağılımı: {dict(sorted(ebp_hist.items()))}')

# 5) sayacı derinleştir: VERİ düzlemi hücrelerinin ilk-son değerleri
veri_detay = {}
for h in veri:
    cell = int(h, 16)
    diziler = [tuple(v for v, _s in tur_yaz_deger[t][cell])
               for t in range(TUR_SAYI) if cell in tur_yaz_deger[t]
               and tur_yaz_deger[t][cell]]
    if not diziler:
        continue
    veri_detay[h] = {
        'tur0_ilk': hex(diziler[0][0]) if diziler[0] else None,
        'tur0_son': hex(diziler[0][-1]) if diziler[0] else None,
        'turSon_ilk': hex(diziler[-1][0]) if diziler[-1] else None,
        'turSon_son': hex(diziler[-1][-1]) if diziler[-1] else None,
        'uzunluk_tur0': len(diziler[0]),
        'uzunluk_turSon': len(diziler[-1])}

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'tur': TUR_SAYI, 'kayma': KAYMA,
    'yaz_hucre': len(tur0_yaz), 'oku_hucre': len(tur0_oku),
    'hucre_duzlemi': hucre_duzlem,
    'anahtar_duzlemi': anahtar,
    'veri_duzlemi': veri,
    'sayac_adaylari': sayac_aday,
    'veri_duzlemi_detay': veri_detay,
    'roller_hucre': {'yalniz_okunan': [hex(a) for a in rol_yalniz_oku],
                     'yalniz_yazilan': [hex(a) for a in rol_yalniz_yaz]},
    'ikili_graf': {'kenar': bitisik,
                   'yogunluk': round(bitisik / (76 * (len(tur0_oku | tur0_yaz))), 3)},
    'ebp_delta_dagilimi': {str(k): v for k, v in sorted(ebp_hist.items())},
}
json.dump(SONUC, open(f'{W}/v457_2_dfg_deger_duzlemi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn) → v457_2_dfg_deger_duzlemi.json')
