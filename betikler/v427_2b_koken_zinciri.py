#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-2b: TANIMLAYICI KÖKEN ZİNCİRİ — ÖZYİNELEMELİ GERİYE-İZLEME.
V427-2a bulgusu: yükleyici paylaşılan kod — taban 0x1055f45f→[0x2f7b54],
boyut 0x105d6303→[0x2f7b58] (b116/b117 aynı eip). SORU: bu yazıcılar
değeri NEREDEN aldı? Zincir yürüyüş-başına kadar:

  zincir(x) = talimatta yazmaç x'e değer girdi:
    - bellek okuma ise → adrese son yazım → yazım anındaki kaynak yazmaç → zincir(kaynak)
    - yazmaç aritmetiği ise → GİRİŞ değerlerinin kökeni: talimattan ÖNCE değeri
      taşıyan diğer yazmaçlar (değişen-ön-değer analizi) — en eski ortak ata
    - statik okuma (hiç yazılmamış adres) → DUR: 'orijinal imaj'

Durumlar: (a) anlık/xor zinciri kökeni (b) statik imaj (c) derinlik sınırı.
Üç örnek: b115/b116/b117 — ortak yapı kanıtı.
Çıktı: v427_2b_koken_zinciri.json
"""
import gzip
import json
import struct
import time
from bisect import bisect_left

W = '/home/z/my-project/work/v393'
t0 = time.time()
M32 = 0xFFFFFFFF
ADLAR = {2: 'EAX', 3: 'EBX', 4: 'ECX', 5: 'EDX', 6: 'ESI', 7: 'EDI', 8: 'ESP', 9: 'EBP'}

YAZMA = json.load(open(f'{W}/v426u2_son_yazma.json'))
OKUMA = json.load(open(f'{W}/v426u2_son_okuma.json'))
OKUMA_IDX = {}
for insn, ad, vl, eip in OKUMA:
    OKUMA_IDX.setdefault(insn, []).append((int(ad, 16), int(vl, 16), int(eip, 16)))
YAZMA_SIRALI = sorted((insn, int(ad, 16), sz, int(vl, 16), int(eip, 16))
                      for insn, ad, sz, vl, eip in YAZMA)
YAZMA_ADRES_IDX = {}
for insn, ad, sz, vl, eip in YAZMA_SIRALI:
    YAZMA_ADRES_IDX.setdefault(ad, []).append((insn, sz, vl, eip))
print(f"günlükler hazır ({time.time()-t0:.0f} sn)")


def son_yazim(adres, onde):
    lst = YAZMA_ADRES_IDX.get(adres)
    if not lst:
        return None
    i = bisect_left([x[0] for x in lst], onde)
    return lst[i - 1] if i > 0 else None


def iz_oku(dosya, lo, hi):
    out = []
    with gzip.open(f'{W}/{dosya}_tamiz.txt.gz', 'rt') as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            insn = int(p[0])
            if insn < lo:
                continue
            if insn >= hi:
                break
            out.append((insn, int(p[1], 16), *(int(x, 16) for x in p[2:10])))
    return out


def konum_bul(satirlar, insn):
    lo, hi = 0, len(satirlar)
    while lo < hi:
        mid = (lo + hi) // 2
        if satirlar[mid][0] < insn:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo < len(satirlar) and satirlar[lo][0] == insn else None


def talimat_kokeni(satirlar, kon, reg_idx, deger, ziyaret, derinlik):
    """satirlar[kon] talimatında reg_idx'e deger girdi — kökenini çöz.
    Ziyaret edilen (insn,reg) çiftleri döngü koruması. Zincir listesi döner."""
    adimlar = []
    while derinlik < 14:
        derinlik += 1
        anahtar = (satirlar[kon][0], reg_idx)
        if anahtar in ziyaret:
            adimlar.append((satirlar[kon][0], hex(satirlar[kon][1]), ADLAR[reg_idx],
                            hex(deger), 'DONGU', 'ziyaret edildi'))
            return adimlar
        ziyaret.add(anahtar)
        sat = satirlar[kon]
        onceki = satirlar[kon - 1] if kon > 0 else None
        if onceki is None:
            adimlar.append((sat[0], hex(sat[1]), ADLAR[reg_idx], hex(deger),
                            'IZ-BASI', 'segment sınırı'))
            return adimlar
        if onceki[reg_idx] == deger:
            # değer daha eskiden — talimatı geriye kaydır
            kon -= 1
            continue
        # değer BU talimatta girdi
        okumalar = OKUMA_IDX.get(sat[0], [])
        bellek = None
        for ad, vl, eip in okumalar:
            if vl == deger:
                bellek = (ad, vl)
                break
        if bellek:
            ad, vl = bellek
            y = son_yazim(ad, sat[0])
            if y is None:
                adimlar.append((sat[0], hex(sat[1]), ADLAR[reg_idx], hex(deger),
                                'BELLEK-OKUMA', f'[{hex(ad)}]={hex(vl)} — HİÇ yazılmamış: STATİK İMAJ'))
                return adimlar
            adimlar.append((sat[0], hex(sat[1]), ADLAR[reg_idx], hex(deger),
                            'BELLEK-OKUMA',
                            f'[{hex(ad)}]={hex(vl)} ← yazan #{y[0]:,} eip {hex(y[3])}'))
            # yazanın kaynak yazmacı: yazım anındaki yazmaçlardan değeri taşıyan
            ykon = konum_bul(satirlar, y[0])
            if ykon is None:
                adimlar.append((y[0], hex(y[3]), '?', hex(y[2]),
                                'YAZIM-IZ-DISI', 'yazım bu iz segmentinin dışında'))
                return adimlar
            ysat = satirlar[ykon]
            tasiyan = [i for i in range(2, 10) if ysat[i] == deger]
            if not tasiyan:
                adimlar.append((y[0], hex(y[3]), '?', hex(y[2]),
                                'YAZIM-KAYNAK-YOK', 'yazım anında değeri taşıyan yazmaç yok — pushfd/imm?'))
                return adimlar
            reg_idx = tasiyan[0]
            kon = ykon
            continue
        # yazmaç aritmetiği: değeri üreten girdi yazmacı bul
        # talimat öncesi değeri taşıyan yazmaçlar (kendi dışında)
        adaylar = [i for i in range(2, 10)
                   if i != reg_idx and onceki[i] == deger]
        if adaylar:
            # değer başka yazmaçtan kopyalandı (mov reg2, reg1) — o yazmacı izle
            reg_idx = adaylar[0]
            kon -= 1
            adimlar.append((sat[0], hex(sat[1]), ADLAR[reg_idx], hex(deger),
                            'YAZMAC-KOPYA', f'{ADLAR[adaylar[0]]} → hedef (mov)'))
            continue
        # gerçek aritmetik (xor/add/...) — sonuç değer, girdiler önceki yazmaçlar
        adimlar.append((sat[0], hex(sat[1]), ADLAR[reg_idx], hex(deger),
                        'ARITMETIK', f'talimat {hex(sat[1])} — girdi yazmaçları iz-öncesi değerlerle'))
        return adimlar
    adimlar.append((satirlar[kon][0], hex(satirlar[kon][1]), ADLAR[reg_idx],
                    hex(deger), 'DERINLIK-SINIRI', ''))
    return adimlar


# ---- örnekler ----
# b116: yükleyici segmenti [b115 commit, b116 walk] v426u2 izinde
# b117: [b116 commit, b117 walk] v426u2 izinde
# b115: [b114 commit #98.133.263, b115 walk?] v426u1 izinde — walk izden bulunur
DURUM = {}

# b115 yürüyüş-başı: v426u1 izinde b114 commit sonrası ilk uzun-boşluklu DONGU_A
sat_v1 = iz_oku('v426u1', 98_133_263, 98_178_000)
b115_walk = None
son = None
for i, s in enumerate(sat_v1):
    if s[1] == 0x10721d6d:
        if son is not None and s[0] - son > 50_000:
            b115_walk = s
            break
        if son is None:
            b115_walk = s  # ilk görülme adayı
        son = s[0]
print(f"b115 yürüyüş-başı: @#{b115_walk[0]:,} taban {hex(b115_walk[2])} boyut {b115_walk[5]:,}"
      if b115_walk else "b115 bulunamadı")

ORNEK = []
if b115_walk:
    ORNEK.append(('b115', sat_v1, b115_walk))
sat_u2 = iz_oku('v426u2', 98_200_000, 98_216_714)
ORNEK.append(('b116', sat_u2, None))
sat_u2b = iz_oku('v426u2', 99_500_997, 99_540_492)
ORNEK.append(('b117', sat_u2b, None))

SONUC = {}
for etiket, satirlar, walk in ORNEK:
    if walk is None:
        # segment sonundaki yürüyüş-başı satırı
        walk = satirlar[-1]
        while walk[1] != 0x10721d6d:
            satirlar.pop()
            walk = satirlar[-1]
    taban, boyut = walk[2], walk[5]
    print(f"\n=== {etiket} @#{walk[0]:,} taban {hex(taban)} boyut {boyut:,} ===")
    kon = konum_bul(satirlar, walk[0])
    zt = talimat_kokeni(satirlar, kon, 2, taban, set(), 0)
    zb = talimat_kokeni(satirlar, kon, 5, boyut, set(), 0)
    SONUC[etiket] = {'yuruyus_basi': walk[0], 'taban': hex(taban), 'boyut': boyut,
                     'taban_zinciri': zt, 'boyut_zinciri': zb}
    print("  TABAN zinciri:")
    for a in zt:
        print('   ', a)
    print("  BOYUT zinciri:")
    for a in zb:
        print('   ', a)

json.dump(SONUC, open(f'{W}/v427_2b_koken_zinciri.json', 'w'), indent=1)
print(f"\n→ v427_2b_koken_zinciri.json ({time.time()-t0:.0f} sn)")
