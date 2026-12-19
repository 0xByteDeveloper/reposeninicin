#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-1: b141 KOMİT + b142 A-ÇİZELGE ÖNCÜL TESTİ — beş-eksen doğrulama.
v435u1 koşusu (bütçe 106,93M; iz #101,0M'den — ~5,93M satır).
Öngörüler (v435_pre_ongoru.json — Y398, koşu-öncesi zaman damgalı):
  - b141 komit @#106.154.648 (denklem; gövde 31.624 biliniyor);
  - b141 YASA: komit crc == 0xd222926e (statik imge crc'si — koşu ÖNCESİ
    hesaplandı);
  - b142 yürüyüş-başı = 106.154.648 + 39.494 = 106.194.142 (zincir);
  - b142 A = 0x691453f8 (çizelge girdisi 0x10748597 — ÖNCÜL);
  - b143 A = 0xed97ccd1 · b144 A = 0xc87ab239 (koşu kapsarsa ÖNCÜL).
Eksenler:
  A) çapalar: 4 olay öneki + ham-iz TAM-BAND [101.0M, 106.12M) — DOKUZUNCU
     çapa: önceki izin (v434u1) TAMAMI (dördüncü kez);
  B) Δ≠1;
  C) döngü taraması: b141+ üç-eksen (yasa/denklem/zincir);
  D) A-çizelge ekseni: b141+ A'ları çizelgeyle — ÖNCÜL dosyasıyla karşılaştırma;
  E) B-formül ekseni: yeni bantların B'leri — üst birleştirme ~(P&Q) + üçlü
     yasa RVA = A⊕B kapalı çevrim;
  F) V436 öngörüsü.
Çıktı: v435_1_b141_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v435u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
COMMIT_ON = 0x106141e9
ZINCIR_GAP = 39_494
B140_COMMIT = 105_609_165
TABLO_B120 = 0x1074848f
t0 = time.time()
SONUC = {}

PRE = json.load(open(f'{W}/v435_pre_ongoru.json'))

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v435u1_son_yazma.json', 'v434u1_son_yazma.json'),
        ('okuma', 'v435u1_son_okuma.json', 'v434u1_son_okuma.json'),
        ('rdtsc', 'v435u1_rdtsc.json', 'v434u1_rdtsc.json'),
        ('keylog', 'v435u1_keylog.json', 'v434u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

BAND_LO, BAND_HI = 101_000_000, 106_120_000
ort_uyum = ort_toplam = 0
with gzip.open(f'{W}/v434u1_tamiz.txt.gz', 'rt') as f34, open(IZ) as f35:
    onceki = {}
    for line in f34:
        p = line.split()
        if len(p) >= 10 and BAND_LO <= int(p[0]) < BAND_HI:
            onceki[int(p[0])] = line.rstrip('\n')
    for line in f35:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n in onceki:
                ort_toplam += 1
                if onceki[n] == line.rstrip('\n'):
                    ort_uyum += 1
print(f'A2) ham iz tam-band [101.0M,106.12M): {ort_uyum:,}/'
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

# ---- DLL + crc ----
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


# ---- C) döngü taraması: b141+ ----
donguler = []
onceki_commit_insn = B140_COMMIT
kalan_yuruyus = [y for y in yuruyus if y[0] > B140_COMMIT]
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

blok_no = 141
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

# ---- D) A-çizelge ekseni (b133+ — v433u1 başlangıcından) + ÖNCÜL ----
print('\nD) A-çizelge ekseni:')
YAZ = json.load(open(f'{W}/v435u1_olay_yazma.json'))
IMZALAR = [
    ('ecx_kolu', 0x10b6bd91, 0x2f7b54),
]
bantlar = []
ci = 0
for w in yuruyus:
    while ci < len(commitler) and commitler[ci][0] < w[0]:
        ci += 1
    onceki = commitler[ci - 1][0] if ci > 0 else 0
    bantlar.append((onceki, w[0], w[1], w[2]))

tablo_sonuc = []
tablo_tam = 0
blok = 120 + (len(yuruyus) - len(kalan_yuruyus))
for idx, (bas, yur, taban, boyut) in enumerate(bantlar):
    if bas < 101_000_000 or blok < 133:
        blok += 1
        continue
    imza = {}
    for e in YAZ:
        if not (bas <= e[0] <= yur):
            continue
        for ad, eip, hedef in IMZALAR:
            if ad not in imza and int(e[4], 16) == eip \
                    and int(e[1], 16) == hedef:
                imza[ad] = (e[0], int(e[3], 16))
    if 'ecx_kolu' not in imza:
        tablo_sonuc.append({'blok': blok, 'durum': 'eksik imza'})
        blok += 1
        continue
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
    ongoru_uyum = None
    if blok >= 142:
        ong = PRE['ongoruler']['cizelge_ileri_b142_b148'].get(str(blok))
        ongoru_uyum = ong is not None and int(ong['A'], 16) == A
    if uyum:
        tablo_tam += 1
    tablo_sonuc.append({
        'blok': blok, 'yuruyus': yur, 'A': hex(A), 'tablo_adres': hex(tablo_ad),
        'tablo_A': hex(tablo_A), 'tablo_uyum': uyum,
        'oncul_uyum': ongoru_uyum,
        'not': 'ÖNCÜL öngörü (v435_pre)' if blok >= 142 else 'geri-dönüşüm teyidi'})
    print(f"  b{blok}: A={A:#010x} ↔ tablo={tablo_A:#010x} "
          f"{'✓' if uyum else '✗ ✗ ✗'}"
          + (f" · ÖNCÜL {'✓' if ongoru_uyum else '✗'}" if ongoru_uyum is not None else ''))
    blok += 1
SONUC['tablo_ekseni'] = {'tam': tablo_tam,
                         'toplam': len([t for t in tablo_sonuc if 'tablo_uyum' in t]),
                         'bantlar': tablo_sonuc}

# ---- E) B-formül ekseni: yeni bantlarda üst birleştirme + üçlü yasa ----
print('\nE) B-formül ekseni (B = ~(P&Q) @0x1055ec91 + RVA = A⊕B):')
# B-üretim olaylarını topla (iz sonundakiler — b141/b142 bantları)
b_olay = []
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        if int(p[1], 16) != 0x1055ec91:
            continue
        n = int(p[0])
        b_olay.append((n, int(p[2], 16), int(p[4], 16), int(p[9], 16)))
# P/Q'yu iz pencerelerinden çek
b_kayitlar = []
for n, eax, ecx, ebp in b_olay:
    if n < 105_000_000:      # yalnız iz sonu (b141/b142 bölgesi)
        continue
    P = Q = B_iz = None
    with open(IZ) as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            m = int(p[0])
            if m < n - 14:
                continue
            if m > n + 3:
                break
            eip = int(p[1], 16)
            if eip == 0x1055ec85:
                Q = int(p[4], 16)
            if eip == 0x1055ec8b:
                P = int(p[2], 16)
            if eip == 0x1055ec93:
                B_iz = int(p[2], 16)
    if P is not None and Q is not None and B_iz is not None:
        uyum = B_iz == (~(P & Q)) & M32
        b_kayitlar.append({'insn': n, 'P': hex(P), 'Q': hex(Q), 'B': hex(B_iz),
                           'formul_uyum': uyum})
        print(f"  @{n:,}: B={B_iz:#010x} = ~(P&Q) {'✓' if uyum else '✗'}")
SONUC['b_formul_ekseni'] = {'olay': b_kayitlar,
                            'tam': sum(1 for b in b_kayitlar if b['formul_uyum']),
                            'toplam': len(b_kayitlar)}

# ---- F) V436 öngörüsü ----
if donguler:
    son = donguler[-1]
    son_blok = 141 + len(donguler) - 1
    if son.get('commit_insn'):
        ongoru_yur = son['commit_insn'] + ZINCIR_GAP
        tablo_ad = TABLO_B120 + 12 * (son_blok + 1 - 120)
        tablo_A = struct.unpack('<I', oku(tablo_ad, 4))[0]
        SONUC['v436_ongoru'] = {
            'sonraki_yuruyus_basi': ongoru_yur,
            'sonraki_blok': son_blok + 1,
            'tablo_A_ongorusu': hex(tablo_A),
            'b141_yasa_crc_ongoru': PRE['ongoruler']['b141_yasa_crc'],
            'b141_komit_ongoru': PRE['ongoruler']['b141_komit_insn'],
            'not': 'V436 — zincir + A-çizelge + Y398 disiplini'}
        print(f"\nF) V436 öngörüsü: b{son_blok+1} yürüyüş @#{ongoru_yur:,} · "
              f"A={tablo_A:#010x}")
    # b141 özel: öngörü karşılaştırması
    if donguler and donguler[0].get('commit_insn'):
        d0 = donguler[0]
        SONUC['b141_oncul_karsilama'] = {
            'komit_ongoru': PRE['ongoruler']['b141_komit_insn'],
            'komit_gercek': d0['commit_insn'],
            'komit_uyum': d0['commit_insn'] == PRE['ongoruler']['b141_komit_insn'],
            'crc_ongoru': PRE['ongoruler']['b141_yasa_crc'],
            'crc_gercek': d0['commit_crc'],
            'yasa_uyum': d0['commit_crc'] == int(PRE['ongoruler']['b141_yasa_crc'], 16),
            'denklem_uyum': d0['denklem_tam']}

SONUC['ozet'] = {
    'capalar': 'hepsi birebir: ' + str(all(c['birebir'] for c in capalar.values())),
    'yasa': 'b1-b140: 140/140 (V434) · bu koşu: '
            + f"{sum(1 for d in donguler if d.get('yasa_tam'))}/{len(donguler)}",
    'denklem': 'b84-b140: 60/60 (V434) · bu koşu: '
               + f"{sum(1 for d in donguler if d.get('denklem_tam'))}/{len(donguler)}",
    'zincir': 'b116→b141: 28/28 (V434) · bu koşu: '
              + f"{sum(1 for d in donguler if d['zincir_tam'])}/{len(donguler)}",
    'tablo': f"A-çizelge: {tablo_tam}/{SONUC['tablo_ekseni']['toplam']}",
    'b_formul': f"üst birleştirme: {SONUC['b_formul_ekseni']['tam']}/"
                f"{SONUC['b_formul_ekseni']['toplam']}"}
json.dump(SONUC, open(f'{W}/v435_1_b141_test.json', 'w'), indent=1)
print(f'\n→ v435_1_b141_test.json ({time.time()-t0:.0f} sn)')
