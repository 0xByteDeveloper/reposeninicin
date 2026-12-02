#!/usr/bin/env python3
"""V380 Analiz D: ÇEVRİMLER-ARASI YAZMA FARKLARI (döngü sayacı + akümülatör).
olay_yazma: yazma olayları. Sabit fazın SON çevrimlerini kapsayan pencerede
iki ardışık çevrimin yazmalarını hizala: aynı yazmalar / ilerleyen hücreler / diğer.
"""
import json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yw = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
print(f"olay_yazma: {len(yw):,} kayıt")
print(f"ilk: {yw[0]}")
print(f"son: {yw[-1]}")
# format: [insn, addr, value, eip]?

# sabit faz sonu: #126,650,000 sonrası (kesilen oturum: yazma günlüğü #126.65M+)
# çevrim: 33,488 insn → son 5-6 çevrimi al
CEV = 33_488
sf = [r for r in kl if 126_650_000 <= r[0] <= 127_200_000]
cev_sinirlar = []
if sf:
    ilk = sf[0][0]
    # yazar insn'lerinden çevrim başlangıçları (1096-yazar periyot)
    periyot_yazar = 1096
    i = 0
    while i + periyot_yazar < len(sf):
        cev_sinirlar.append((sf[i][0], sf[i + periyot_yazar][0]))
        i += periyot_yazar
    print(f"\nyazma penceresinde tam çevrimler: {len(cev_sinirlar)}")
    for a, b in cev_sinirlar[-4:]:
        print(f"   #{a:,} → #{b:,}")

# son iki TAM çevrimin yazmalarını karşılaştır
if len(cev_sinirlar) >= 2:
    (a1, b1), (a2, b2) = cev_sinirlar[-2], cev_sinirlar[-1]
    # format: [insn, addr(str), boyut, eip(str), deger(str)]
    y1 = [(int(ad, 16), int(v, 16)) for insn, ad, sz, eip, v in yw if a1 <= insn < b1]
    y2 = [(int(ad, 16), int(v, 16)) for insn, ad, sz, eip, v in yw if a2 <= insn < b2]
    print(f"\nçevrim-1 yazmaları: {len(y1):,}  #{a1:,}-{b1:,}")
    print(f"çevrim-2 yazmaları: {len(y2):,}  #{a2:,}-{b2:,}")
    if len(y1) == len(y2):
        ayni = farkli = 0
        fark_detay = []
        for (ad1, v1), (ad2, v2) in zip(y1, y2):
            if ad1 == ad2 and v1 == v2:
                ayni += 1
            else:
                farkli += 1
                if len(fark_detay) < 20:
                    fark_detay.append((hex(ad1), hex(v1), hex(ad2), hex(v2), hex((v2 - v1) & 0xFFFFFFFF)))
        print(f"POZİSYON-HİZALI: aynı {ayni:,}, farklı {farkli:,}")
        print(f"farklı yazmalar (ad1, v1, ad2, v2, Δ):")
        for d in fark_detay:
            print(f"   {d}")
    # adres-bazlı: hangi hücreler ilerliyor?
    def adres_ozet(y, etiket):
        c = Counter(ad for ad, v in y)
        print(f"\n{etiket}: benzersiz adres {len(c)}, toplam {len(y):,}")
        return c
    c1 = adres_ozet(y1, 'çevrim-1')
    c2 = adres_ozet(y2, 'çevrim-2')
    tum = set(c1) | set(c2)
    ilerleyen = [(hex(a), c1.get(a, 0), c2.get(a, 0)) for a in tum if c1.get(a, 0) != c2.get(a, 0)]
    print(f"adres-bazlı farklı yazma sayısı hücreleri: {len(ilerleyen)}")
    for x in ilerleyen[:20]:
        print(f"   {x}")
    # yazma DEĞERLERİ değişen hücreler (akümülatör avı): aynı adrese farklı değerler
    d1 = defaultdict(set)
    d2 = defaultdict(set)
    for ad, v in y1: d1[ad].add(v)
    for ad, v in y2: d2[ad].add(v)
    degerismeyen = [a for a in tum if d1.get(a) == d2.get(a) and a in d1]
    degisen = [(hex(a), [hex(v) for v in sorted(d1.get(a, set()))], [hex(v) for v in sorted(d2.get(a, set()))]) for a in tum if d1.get(a) != d2.get(a)]
    print(f"\ndeğeri DEĞİŞMEYEN hücreler: {len(degerismeyen)}")
    print(f"değeri DEĞİŞEN hücreler: {len(degisen)}")
    for x in degisen[:25]:
        print(f"   {x}")
