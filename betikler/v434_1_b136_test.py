#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V434-1: b136 KOMİT TESTİ + TABLO EKSENİ — dört-eksen doğrulama.
v434u1 koşusu (bütçe 106,12M — Y385 üst-seviye yeni rekor gövde 45.024;
iz #101,0M'den — ~5,1M satır).
Öngörüler:
  - b136 komiti @#104.619.276 + 16×45.024 + 5 (denklem; gerçek gövde keşif);
  - YASA 136/136 (crc = statik);
  - b137 yürüyüş-başı = b136 komiti + 39.494 (zincir);
  - YENİ EKSEN — A-TABLOSU: her bandın A değeri == img[0x1074848f +
    12×(blok−120)] (V434-2c çizelgesi; b137 için ÖNCÜL öngörü
    A=0xc04fab05).
Katmanlar:
  A) çapalar: olay önekleri + ham-iz TAM-BAND [101.0M, 105.15M) —
     SEKİZİNCİ çapa: önceki izin TAMAMI (4,15M satır — üçüncü kez).
  B) Δ≠1.
  C) döngü taraması: b136+ üç-eksen.
  D) A-tablo ekseni: her bandın A'sı çizelgeyle.
  E) V435 öngörüsü.
Çıktı: v434_1_b136_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v434u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
COMMIT_ON = 0x106141e9
ZINCIR_GAP = 39_494
B135_COMMIT = 104_579_782
B136_BAS = 104_619_276
TABLO_B120 = 0x1074848f
t0 = time.time()
SONUC = {}

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v434u1_son_yazma.json', 'v433u1_son_yazma.json'),
        ('okuma', 'v434u1_son_okuma.json', 'v433u1_son_okuma.json'),
        ('rdtsc', 'v434u1_rdtsc.json', 'v433u1_rdtsc.json'),
        ('keylog', 'v434u1_keylog.json', 'v433u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

BAND_LO, BAND_HI = 101_000_000, 105_150_000
ort_uyum = ort_toplam = 0
with gzip.open(f'{W}/v433u1_tamiz.txt.gz', 'rt') as f33, open(IZ) as f34:
    onceki = {}
    for line in f33:
        p = line.split()
        if len(p) >= 10 and BAND_LO <= int(p[0]) < BAND_HI:
            onceki[int(p[0])] = line.rstrip('\n')
    for line in f34:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n in onceki:
                ort_toplam += 1
                if onceki[n] == line.rstrip('\n'):
                    ort_uyum += 1
print(f'A2) ham iz tam-band [101.0M,105.15M): {ort_uyum:,}/'
      f'{ort_toplam:,} satır birebir ({time.time()-t0:.0f} sn)')
capalar['ham_iz_tamband'] = {'uyum': ort_uyum, 'toplam': ort_toplam,
                             'birebir': ort_uyum == ort_toplam}
SONUC['capalar'] = capalar

# ---- B) tarama ----
commitler, yuruyus = [], []
son_dongu = None
son_eip = None
delta_ne1 = 0
onceki_insn = None
satir = 0
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 2:
            continue
        satir += 1
        insn = int(p[0])
        eip = int(p[1], 16)
        if onceki_insn is not None and insn - onceki_insn != 1:
            delta_ne1 += 1
        onceki_insn = insn
        if len(p) == 10:
            if eip == DONGU_A:
                if son_dongu is None or (insn - 1) - son_dongu > 1_000:
                    yuruyus.append((insn, int(p[2], 16), int(p[5], 16)))
                son_dongu = insn - 1
            if son_eip == COMMIT_ON:
                commitler.append((insn - 1, int(p[4], 16)))
        son_eip = eip
print(f"B) iz: {satir:,} satır · Δ≠1: {delta_ne1} · {len(commitler)} commit · "
      f"{len(yuruyus)} yürüyüş-başı ({time.time()-t0:.0f} sn)")
SONUC['iz'] = {'satir': satir, 'delta_ne1': delta_ne1,
               'commitler': commitler, 'yuruyusler': yuruyus}

# ---- DLL + crc + tablo ----
D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def crc_aile(data):
    s = 0
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & M32


# ---- C) döngü taraması: b136+ ----
donguler = []
onceki_commit_insn = B135_COMMIT
kalan_yuruyus = [y for y in yuruyus if y[0] > B135_COMMIT]
for y in kalan_yuruyus:
    bas, taban, boyut = y
    zincir_fark = bas - (onceki_commit_insn + ZINCIR_GAP)
    statik = crc_aile(oku(taban, boyut))
    denklem_commit = bas + 16 * boyut + 5
    aday = [c for c in commitler if c[0] > bas]
    kayit = {
        'yuruyus_basi': bas, 'taban': hex(taban), 'boyut': boyut,
        'statik_crc': hex(statik), 'zincir_fark': zincir_fark,
        'zincir_tam': zincir_fark == 0}
    if aday:
        c_insn, c_crc = aday[0]
        kayit.update({
            'commit_insn': c_insn, 'commit_crc': hex(c_crc),
            'denklem_fark': c_insn - denklem_commit,
            'denklem_tam': c_insn == denklem_commit,
            'crc_fark': (c_crc - statik) & M32,
            'yasa_tam': c_crc == statik,
            'govde_talimat': c_insn - bas - 5,
            'talimat_bayt': round((c_insn - bas - 5) / boyut, 4) if boyut else 0})
        onceki_commit_insn = c_insn
    else:
        kayit['commit'] = 'bütçe dışı'
    donguler.append(kayit)

blok_no = 136
for d in donguler:
    tam = (d.get('yasa_tam') and d.get('denklem_tam') and d['zincir_tam'])
    print(f"C) b{blok_no}: @{d['yuruyus_basi']:,} · taban {d['taban']} · "
          f"boyut {d['boyut']:,} · zincir {d['zincir_fark']:+d}"
          + (f" · commit @{d['commit_insn']:,} · denklem {d.get('denklem_fark'):+d}"
             f" · crc {'✓' if d.get('yasa_tam') else '✗'}"
             f" · {'ÜÇ-EKSEN TAM' if tam else '✗'}"
             if d.get('commit_insn') else ' · komit bütçe dışı'))
    blok_no += 1
SONUC['donguler'] = donguler

# ---- D) A-TABLO EKSENİ: her bandın A'sı çizelgeyle ----
print('\nD) A-tablo ekseni (A_k == img[0x1074848f + 12×(k−120)]):')
YAZ = json.load(open(f'{W}/v434u1_olay_yazma.json'))
IMZALAR = [
    ('eax_kolu', 0x10bbb5fa, 0x2f7b58),
    ('ecx_kolu', 0x10b6bd91, 0x2f7b54),
    ('rva', 0x10556666, 0x2f7b58),
    ('crc', 0x106db47f, 0x2f7b58),
    ('taban', 0x105da89a, 0x2f7b58),
]
# bantlar: [önceki komit, yürüyüş]
bantlar = []
ci = 0
for w in yuruyus:
    while ci < len(commitler) and commitler[ci][0] < w[0]:
        ci += 1
    onceki = commitler[ci - 1][0] if ci > 0 else 0
    bantlar.append((onceki, w[0], w[1], w[2]))

tablo_sonuc = []
tablo_tam = 0
blok = 120 + (len(yuruyus) - len(kalan_yuruyus))  # ilk yürüyüş b120 (iz başı)
for idx, (bas, yur, taban, boyut) in enumerate(bantlar):
    if bas < 101_000_000 or blok < 133:      # b120-b132 eski koşularda teyitli
        blok += 1
        continue
    # 5 imza + KOL-AND A/B (2f deseni)
    imza = {}
    for e in YAZ:
        if not (bas <= e[0] <= yur):
            continue
        for ad, eip, hedef in IMZALAR:
            if ad not in imza and int(e[4], 16) == eip \
                    and int(e[1], 16) == hedef:
                imza[ad] = (e[0], int(e[3], 16))
    if len(imza) < 3 or 'ecx_kolu' not in imza:
        tablo_sonuc.append({'blok': blok, 'durum': 'eksik imza'})
        blok += 1
        continue
    # A: 0x1059459c satırını izden bul
    kol_insn = imza['ecx_kolu'][0]
    satirlar_b = []
    with open(IZ) as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > kol_insn + 2:
                break
            if n >= kol_insn - 40:
                satirlar_b.append((n, int(p[1], 16), int(p[2], 16),
                                   int(p[4], 16)))
    idx_k = next((i for i, s in enumerate(satirlar_b)
                  if s[1] == 0x1059459c), None)
    A = None
    if idx_k is not None:
        for j in range(idx_k + 1, min(idx_k + 5, len(satirlar_b))):
            if satirlar_b[j][1] in (0x105945a0, 0x105945a5):
                A = satirlar_b[j][3]
                break
    if A is None:
        tablo_sonuc.append({'blok': blok, 'durum': 'A satırı yok'})
        blok += 1
        continue
    tablo_ad = TABLO_B120 + 12 * (blok - 120)
    tablo_A = struct.unpack('<I', oku(tablo_ad, 4))[0]
    uyum = A == tablo_A
    if uyum:
        tablo_tam += 1
    tablo_sonuc.append({
        'blok': blok, 'yuruyus': yur, 'A': hex(A), 'tablo_adres': hex(tablo_ad),
        'tablo_A': hex(tablo_A), 'tablo_uyum': uyum,
        'not': 'ÖNCÜL öngörü' if blok >= 137 else 'geri-dönüşüm teyidi'})
    print(f"  b{blok}: A={A:#010x} ↔ tablo[{tablo_ad:#x}]={tablo_A:#010x} "
          f"{'✓' if uyum else '✗ ✗ ✗'}"
          + (' (ÖNCÜL — v434-2c öngörüsü)' if blok >= 137 else ''))
    blok += 1
SONUC['tablo_ekseni'] = {'tam': tablo_tam, 'toplam': len(
    [t for t in tablo_sonuc if 'tablo_uyum' in t]), 'bantlar': tablo_sonuc}

# ---- E) V435 öngörüsü ----
if donguler:
    son = donguler[-1]
    if son.get('commit_insn'):
        ongoru = son['commit_insn'] + ZINCIR_GAP
        son_blok = 136 + len(donguler) - 1
        tablo_ad = TABLO_B120 + 12 * (son_blok + 1 - 120)
        tablo_A = struct.unpack('<I', oku(tablo_ad, 4))[0]
        SONUC['v435_ongoru'] = {
            'sonraki_yuruyus_basi': ongoru,
            'sonraki_blok': son_blok + 1,
            'tablo_A_ongorusu': hex(tablo_A),
            'not': 'V435 testi — zincir (son komit + 39.494) + A-tablosu'}
        print(f"\nE) V435 öngörüsü: b{son_blok+1} yürüyüş-başı @#{ongoru:,} · "
              f"A-tablosu öngörüsü {tablo_A:#010x}")

SONUC['ozet'] = {
    'capalar': 'hepsi birebir: ' + str(all(c['birebir'] for c in capalar.values())),
    'yasa': f"b1-b135: 135/135 (V433) · bu koşu: "
            + f"{sum(1 for d in donguler if d.get('yasa_tam'))}/{len(donguler)}",
    'denklem': f"b84-b135: 55/55 (V433) · bu koşu: "
               + f"{sum(1 for d in donguler if d.get('denklem_tam'))}/{len(donguler)}",
    'zincir': f"b116→b136: 21/21 (V433) · bu koşu: "
              + f"{sum(1 for d in donguler if d['zincir_tam'])}/{len(donguler)}",
    'tablo': f"A-çizelge: {tablo_tam}/{len(SONUC['tablo_ekseni']['bantlar'])}"}
json.dump(SONUC, open(f'{W}/v434_1_b136_test.json', 'w'), indent=1)
print(f'\n→ v434_1_b136_test.json ({time.time()-t0:.0f} sn)')
