#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-3 AŞAMA-1: İŞÇİ GÖVDE KEŞİF DÖKÜMÜ — en sık işçi ailelerinin tam
yazmaç evrimi. Amaç: 41-talimat basit gövdenin cebiri (bayt borusu +
A1/X2 dword borusu + BL-rulo + malzemeleştirici + dispatch) işçi
gövdelere (80-638 talimat, EBP+9..+50, 3-18 BL-rulo) nasıl genelleniyor?
İki aile dökülür: en sık uzun işçi (168×21) ve orta (100×20).
Çıktı: v431_3a_isci_kesif.json (konsola tam döküm)
"""
import gzip
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}
REG_ADLARI = ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'ESP', 'EBP']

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
print(f'{len(atesler)} ateşleme')

govdeler = []
for k in range(1, len(atesler)):
    a, b = atesler[k - 1] + 1, atesler[k] + 1
    govde = satirlar[a:b]
    if govde:
        imza = tuple(e for _, e, _ in govde)
        govdeler.append((imza, govde))
frekans = Counter(imza for imza, _ in govdeler)
print(f'{len(govdeler)} gövde · {len(frekans)} özgün imza')

# aile seç: uzunluk 168 (21×) ve 100 (20×)
HEDEF_UZUNLUKLAR = [168, 100]
dumps = {}
for hedef_uz in HEDEF_UZUNLUKLAR:
    adaylar = [(imza, g) for imza, g in govdeler if len(g) == hedef_uz]
    if not adaylar:
        print(f'{hedef_uz}: yok')
        continue
    imza, govde = adaylar[0]
    print(f'\n{"=" * 78}')
    print(f'=== AİLE: uzunluk {hedef_uz} · {len(adaylar)} örnek · '
          f'giriş {hex(imza[0])} → çıkış {hex(imza[-1])}')
    print(f'{"=" * 78}')
    print(f'{"#":>10} {"EIP":>9} {"EAX":>8} {"EBX":>8} {"ECX":>8} '
          f'{"EDX":>8} {"ESI":>8} {"EDI":>8} {"ESP":>8} {"EBP":>8}  not')
    onceki = None
    for n, eip, r in govde:
        notlar = []
        if onceki is not None:
            for k_ad, i in (('EAX', 0), ('EBX', 1), ('ECX', 2), ('EDX', 3),
                            ('ESI', 4), ('EDI', 5), ('ESP', 6), ('EBP', 7)):
                if r[i] != onceki[i]:
                    notlar.append(k_ad)
        print(f'{n:>10} {eip:09x} {r[0]:08x} {r[1]:08x} {r[2]:08x} '
              f'{r[3]:08x} {r[4]:08x} {r[5]:08x} {r[6]:08x} {r[7]:08x}'
              f'  {",".join(notlar) if notlar else ""}')
        onceki = r
    dumps[hedef_uz] = {
        'giris': hex(imza[0]), 'cikis': hex(imza[-1]),
        'ornek': len(adaylar),
        'satirlar': [{'insn': n, 'eip': hex(e),
                      'regs': [hex(x) for x in r]}
                     for n, e, r in govde]}

json.dump(dumps, open(f'{W}/v431_3a_isci_kesif.json', 'w'), indent=1)
print('\n→ v431_3a_isci_kesif.json')
