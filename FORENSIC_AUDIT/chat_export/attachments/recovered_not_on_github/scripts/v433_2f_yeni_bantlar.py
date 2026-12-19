#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-2f (DÜZELTİLMİŞ): ÜÇLÜ YASANIN YENİ BANTLARDA DOĞRULAMASI.
V432-2c imza mantığı: imza = (eip, HEDEF ADRES) çifti · bant = [önceki
commit, yürüyüş]. 2f ilk denemede adres eşleşmesini gevşek tuttuğu için
gürültülü yazmaları yakaladı (A=B çıktı) — bu sürüm birebir V432-2c
seçimi + üçlü yasa (AND/NAND-AND/XOR/TABAN) doğrulaması.
Çıktı: v433_2f_yeni_bantlar.json (üzerine yazar)
"""
import json
import time

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
t0 = time.time()

test = json.load(open(f'{W}/v433_1_b133_test.json'))
walks = test['iz']['yuruyusler']            # (insn, taban, boyut)
commits = test['iz']['commitler']           # (insn, crc)
YAZ = json.load(open(f'{W}/v433u1_olay_yazma.json'))

IMZALAR = [
    ('eax_kolu', 0x10bbb5fa, 0x2f7b58),
    ('ecx_kolu', 0x10b6bd91, 0x2f7b54),
    ('rva', 0x10556666, 0x2f7b58),
    ('crc', 0x106db47f, 0x2f7b58),
    ('taban', 0x105da89a, 0x2f7b58),
]

# bantlar: [önceki commit, yürüyüş]
bantlar = []
ci = 0
for w in walks:
    while ci < len(commits) and commits[ci][0] < w[0]:
        ci += 1
    onceki = commits[ci - 1][0] if ci > 0 else 0
    bantlar.append({'bas': onceki, 'yuruyus': w[0], 'taban': w[1],
                    'boyut': w[2]})


def iz_oku(bas, son):
    out = []
    with open(f'{W}/v433u1_tamiz.txt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > son:
                break
            if n >= bas:
                out.append((n, int(p[1], 16), int(p[2], 16), int(p[4], 16)))
    return out


SONUC = []
tum_tam = 0
say = 0
for b in bantlar:
    if b['bas'] < 101_000_000:
        continue          # iz başı sahte yürüyüş / önceki komit iz dışı
    # 5 imza: (eip, adres) çiftiyle İLK buluş [önceki commit, yürüyüş]
    imza = {}
    for e in YAZ:
        if not (b['bas'] <= e[0] <= b['yuruyus']):
            continue
        for ad, eip, hedef in IMZALAR:
            if ad not in imza and int(e[4], 16) == eip \
                    and int(e[1], 16) == hedef:
                imza[ad] = {'insn': e[0], 'deger': int(e[3], 16)}
    if len(imza) < 5:
        SONUC.append({'yuruyus': b['yuruyus'], 'durum': 'eksik imza',
                      'bulunan': sorted(imza)})
        continue
    say += 1
    # sıra kontrolü
    sira = sorted(imza.items(), key=lambda kv: kv[1]['insn'])
    sira_ok = [x[0] for x in sira] == ['eax_kolu', 'ecx_kolu', 'rva',
                                       'crc', 'taban']
    # A/B: ecx_kolu yazmasından önceki 0x1059459c okuması
    kol_insn = imza['ecx_kolu']['insn']
    satir = iz_oku(kol_insn - 40, kol_insn + 2)
    idx = next((i for i, s in enumerate(satir) if s[1] == 0x1059459c), None)
    if idx is None or idx + 3 >= len(satir):
        SONUC.append({'yuruyus': b['yuruyus'], 'durum': '0x1059459c yok'})
        continue
    # 2d deseni: 0x105945a0/a5 satırındaki ECX = A · 0x105945aa satırındaki EAX = B
    A = B = None
    for j in range(idx + 1, min(idx + 5, len(satir))):
        nn, ee, eax_j, ecx_j = satir[j]
        if ee in (0x105945a0, 0x105945a5) and A is None:
            A = ecx_j
        if ee == 0x105945aa and B is None:
            B = eax_j
    if A is None or B is None:
        SONUC.append({'yuruyus': b['yuruyus'], 'durum': 'A/B satırı yok'})
        continue
    eax_kolu = imza['eax_kolu']['deger']
    ecx_kolu = imza['ecx_kolu']['deger']
    rva = imza['rva']['deger']
    v_and, v_nand, v_xor = A & B, (~A & M32) & (~B & M32), A ^ B
    kayit = {
        'yuruyus': b['yuruyus'], 'taban': hex(b['taban']), 'boyut': b['boyut'],
        'A': hex(A), 'B': hex(B),
        'eax_kolu': hex(eax_kolu), 'ecx_kolu': hex(ecx_kolu),
        'rva': hex(rva), 'crc_imza': hex(imza['crc']['deger']),
        'imza_sira_ok': sira_ok,
        'AND': v_and == eax_kolu, 'NAND-AND': v_nand == ecx_kolu,
        'XOR': v_xor == rva, 'TABAN': (0x10000000 | v_xor) == b['taban'],
    }
    tam = (kayit['AND'] and kayit['NAND-AND'] and kayit['XOR']
           and kayit['TABAN'] and sira_ok)
    if tam:
        tum_tam += 1
    SONUC.append(kayit)
    print(f"@{b['yuruyus']:,} (taban {hex(b['taban'])}, {b['boyut']:,} B): "
          f"A={hex(A)} B={hex(B)} · AND {'✓' if kayit['AND'] else '✗'} · "
          f"NAND-AND {'✓' if kayit['NAND-AND'] else '✗'} · "
          f"XOR {'✓' if kayit['XOR'] else '✗'} · "
          f"TABAN {'✓' if kayit['TABAN'] else '✗'} · sıra "
          f"{'✓' if sira_ok else '✗'}")

print(f"\nÜÇLÜ YASA (v433u1, {say} tam bant): {tum_tam}/{say} TAM")
json.dump({'bantlar': SONUC, 'tam': tum_tam, 'toplam': say},
          open(f'{W}/v433_2f_yeni_bantlar.json', 'w'), indent=1)
print(f'→ v433_2f_yeni_bantlar.json ({time.time()-t0:.0f} sn)')
