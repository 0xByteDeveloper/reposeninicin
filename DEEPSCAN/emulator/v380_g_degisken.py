#!/usr/bin/env python3
"""V380 Analiz G: PER-ÇEVRİM DEĞİŞKENİ — kdf_reads adres-dizisi hizalama.
İki ardışık çevrimin imaj-okuma dizilerini pozisyon-hizalı karşılaştır:
  - aynı adrestekiler = sabit anahtar/program tabloları
  - ilerleyen adresler = EDI şifreli-dize akışı (karakter kaynağı!)
"""
import json
from collections import Counter

WORK = '/home/z/my-project/work'
kr = json.load(open(f'{WORK}/v378/v378a_kdf_reads.json'))
# [insn, addr, value, eip]
cev1 = (127_118_852, 127_152_340)
cev2 = (127_152_340, 127_185_828)

r1 = [(int(a), int(v)) for insn, a, v, e in kr if cev1[0] <= int(insn) < cev1[1]]
r2 = [(int(a), int(v)) for insn, a, v, e in kr if cev2[0] <= int(insn) < cev2[1]]
print(f"çevrim-1 imaj okuma: {len(r1):,}")
print(f"çevrim-2 imaj okuma: {len(r2):,}")

if len(r1) == len(r2):
    ayni_ad = sum(1 for (a1, v1), (a2, v2) in zip(r1, r2) if a1 == a2)
    farkli_ad = len(r1) - ayni_ad
    print(f"pozisyon-hizalı: aynı adres {ayni_ad:,}, farklı adres {farkli_ad:,}")
    # farklı olanların yapısı: adres farkı dağılımı
    farklar = Counter((a2 - a1) & 0xFFFFFFFF for (a1, v1), (a2, v2) in zip(r1, r2) if a1 != a2)
    print(f"adres farkı dağılımı: {[(hex(d), c) for d, c in farklar.most_common(10)]}")
    # farklı adresli okumaların değerleri de farklı mı?
    ornek = [((hex(a1), hex(v1)), (hex(a2), hex(v2))) for (a1, v1), (a2, v2) in zip(r1, r2) if a1 != a2][:15]
    for o in ornek:
        print(f"   çevrim-1: ad={o[0][0]} değer={o[0][1]}  |  çevrim-2: ad={o[1][0]} değer={o[1][1]}")
    # aynı adres ama farklı değer?
    ay_ad_fark_deger = [(hex(a1), hex(v1), hex(v2)) for (a1, v1), (a2, v2) in zip(r1, r2) if a1 == a2 and v1 != v2]
    print(f"aynı adres-farklı değer: {len(ay_ad_fark_deger)}")
    for x in ay_ad_fark_deger[:10]:
        print(f"   {x}")
else:
    # uzunluk farklı: eşleşen önek/sonek bul
    print("uzunluklar farklı — eşleşen önek:")
    i = 0
    while i < min(len(r1), len(r2)) and r1[i][0] == r2[i][0]:
        i += 1
    print(f"  önek eşleşmesi: {i}")
    j = 0
    while j < min(len(r1), len(r2)) and r1[-1-j][0] == r2[-1-j][0]:
        j += 1
    print(f"  sonek eşleşmesi: {j}")
    # fark bölgesini göster
    print("  çevrim-1 orta bölge:", [(hex(a), hex(v)) for a, v in r1[i:min(i+10, len(r1)-j)]])
    print("  çevrim-2 orta bölge:", [(hex(a), hex(v)) for a, v in r2[i:min(i+10, len(r2)-j)]])
