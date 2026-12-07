#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-2 AŞAMA-3: ÇIKIŞ PENCERELERİNİN ARİTMETİĞİ — üç malzeme penceresi.
Soyağacı (AŞAMA-2) bulgusu: çıktılar iki GAP'te de aynı satırlarda belirir:
  boyut @satır 34051 eip 0x1059f407 (pencere 33997-34198)
  crc   @satır 35750 eip 0x106db47f (pencere 35657-35783)
  taban @satır 39223 eip 0x105da89a (pencere 39076-39377)
Bu betik her pencerenin İKİ GAP'teki değer akışını yan yana döker:
  - pencere girişi (EAX/ECX/EDX), çıkışı, pencere-içi tüm satırların
    EIP+değerleri (iki GAP farklıysa ★ işareti),
  - çıktı satırındaki yazmaç kümesi,
amaç: dönüşümün cebirsel biçimini (sabit-xor / affine / tablo) tanımlamak.
Çıktı: v429_2c_cikis_pencereleri.json
"""
import gzip
import json

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v428u1_tamiz.txt.gz'

GAPLAR = {'GAP1': (100248576, 0xc47251fc, {'crc': 0x66daaff7, 'taban': 0x107763e3, 'boyut': 0x353a}),
          'GAP2': (100506091, 0x66daaff7, {'crc': 0x1de9e7e4, 'taban': 0x105bf081, 'boyut': 0x7940})}
PENCERELER = {'boyut': (33997, 34198, 34051),
              'crc': (35657, 35783, 35750),
              'taban': (39076, 39377, 39223)}


def gap_oku(lo):
    """lo'dan 39.494 satır."""
    out = []
    with gzip.open(IZ, 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n < lo:
                continue
            if n >= lo + 39494:
                break
            out.append((n, int(p[1], 16),
                        [int(p[k], 16) for k in range(2, 10)]))
    return out


print('okunuyor...')

g1 = gap_oku(GAPLAR['GAP1'][0])
g2 = gap_oku(GAPLAR['GAP2'][0])
print(f'GAP-1 {len(g1)} · GAP-2 {len(g2)} satır')

sonuc = {}
for cad, (a, b, o) in PENCERELER.items():
    kayit = {'pencere': [a, b], 'cikti_satiri': o}
    # pencere girişi: satır a-1 (genelde uyumlu), çıkışı: satır b+1
    for ad, g, (lo, girdi, ciktilar) in (('GAP1', g1, GAPLAR['GAP1']),
                                          ('GAP2', g2, GAPLAR['GAP2'])):
        ia, ib = max(0, a - 1), min(len(g) - 1, b + 1)
        kayit[f'{ad}_girdi'] = {'EAX': hex(g[ia][2][0]), 'ECX': hex(g[ia][2][2]),
                                'EDX': hex(g[ia][2][3])}
        kayit[f'{ad}_cikti_satiri'] = {
            'insn': g[o][0], 'eip': hex(g[o][1]),
            'EAX': hex(g[o][2][0]), 'EBX': hex(g[o][2][1]),
            'ECX': hex(g[o][2][2]), 'EDX': hex(g[o][2][3])}
        # pencere sonu sonrası ilk uyumlu satır
        kayit[f'{ad}_pencere_sonu'] = {'EAX': hex(g[ib][2][0]),
                                       'ECX': hex(g[ib][2][2]),
                                       'EDX': hex(g[ib][2][3])}
    # pencere-içi fark satırları (yalnız ilk 60)
    farklar = []
    for i in range(a, b + 1):
        f1, f2 = g1[i], g2[i]
        esit = (f1[2][0] == f2[2][0] and f1[2][2] == f2[2][2]
                and f1[2][3] == f2[2][3])
        if not esit or i in (a, o, b):
            farklar.append({
                'satir': i, 'insn': f1[0], 'eip': hex(f1[1]),
                'g1': [hex(f1[2][0]), hex(f1[2][2]), hex(f1[2][3])],
                'g2': [hex(f2[2][0]), hex(f2[2][2]), hex(f2[2][3])],
                'fark': not esit})
    kayit['satirlar'] = farklar[:80]
    kayit['toplam_fark_satiri'] = sum(1 for i in range(a, b + 1)
                                       if g1[i][2][0] != g2[i][2][0]
                                       or g1[i][2][2] != g2[i][2][2]
                                       or g1[i][2][3] != g2[i][2][3])
    sonuc[cad] = kayit
    print(f"--- {cad}: pencere [{a},{b}] · {kayit['toplam_fark_satiri']} fark satırı")
    print(f"    girdi  G1: {kayit['GAP1_girdi']} → G2: {kayit['GAP2_girdi']}")
    print(f"    çıkış  G1: {kayit['GAP1_cikti_satiri']}")
    print(f"           G2: {kayit['GAP2_cikti_satiri']}")

json.dump(sonuc, open(f'{W}/v429_2c_cikis_pencereleri.json', 'w'), indent=1)
print('→ v429_2c_cikis_pencereleri.json')
