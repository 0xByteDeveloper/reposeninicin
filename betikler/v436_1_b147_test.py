#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V436-1: b147 KOMİT + b148 TABAN ÖNCÜL TESTİ — altı-eksen doğrulama.
v436u1 koşusu (bütçe 108,75M; iz #101,0M'den — ~7,75M satır).
Öngörüler (v436_pre_ongoru.json — Y398, koşu-öncesi zaman damgalı):
  - b147 komit @#107.703.498 (denklem; rekor gövde 59.653);
  - b147 YASA: komit crc == 0x10c057bb (statik — koşu öncesi hesaplandı);
  - b148 yürüyüş-başı = #107.742.992 (zincir);
  - b148 TABAN = 0x106d325c (A⊕B kapalı çevrim — İLK koşu-öncesi TABAN);
  - b148 A = 0x69b686bc · b149 A = 0x82154d49 · b150 A = 0x415247ca.
Eksenler:
  A) çapalar + ONUNCU tam-band [101.0M, 106.93M) — önceki izin (v435u1)
     TAMAMI 5.930.000 satır (beşinci kez);
  B) Δ≠1;
  C) döngü taraması: b147+ üç-eksen;
  D) A-çizelge + b148 TABAN öncülü (Y404: çapraz-çapalı numaralandırma);
  E) B-formülü + RVA kapalı çevrim (yeni bantlar);
  F) V437 öngörüsü + Y395 bütçe kalibrasyonu.
Çıktı: v436_1_b147_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v436u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
COMMIT_ON = 0x106141e9
ZINCIR_GAP = 39_494
B146_COMMIT = 106_709_551
TABLO_B120 = 0x1074848f
t0 = time.time()
SONUC = {}

PRE = json.load(open(f'{W}/v436_pre_ongoru.json'))

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v436u1_son_yazma.json', 'v435u1_son_yazma.json'),
        ('okuma', 'v436u1_son_okuma.json', 'v435u1_son_okuma.json'),
        ('rdtsc', 'v436u1_rdtsc.json', 'v435u1_rdtsc.json'),
        ('keylog', 'v436u1_keylog.json', 'v435u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

BAND_LO, BAND_HI = 101_000_000, 106_930_000
ort_uyum = ort_toplam = 0
with gzip.open(f'{W}/v435u1_tamiz.txt.gz', 'rt') as f35, open(IZ) as f36:
    onceki = {}
    for line in f35:
        p = line.split()
        if len(p) >= 10 and BAND_LO <= int(p[0]) < BAND_HI:
            onceki[int(p[0])] = line.rstrip('\n')
    for line in f36:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n in onceki:
                ort_toplam += 1
                if onceki[n] == line.rstrip('\n'):
                    ort_uyum += 1
print(f'A2) ham iz tam-band [101.0M,106.93M): {ort_uyum:,}/'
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
# Y404: iz-başı yapay yürüyüşü ayıkla (ilk satır DONGU_A eşleşmesi)
if yuruyus and yuruyus[0][0] <= 101_000_100:
    yapay = yuruyus.pop(0)
    print(f"B) iz-başı yapay yürüyüş ayıklandı: @{yapay[0]:,}")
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


# ---- C) döngü taraması: b147+ ----
donguler = []
onceki_commit_insn = B146_COMMIT
kalan_yuruyus = [y for y in yuruyus if y[0] > B146_COMMIT]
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

blok_no = 147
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

# ---- D) A-çizelge + b148 TABAN öncülü ----
print('\nD) A-çizelge + TABAN öncül ekseni:')
YAZ = json.load(open(f'{W}/v436u1_olay_yazma.json'))
bantlar = []
ci = 0
for w in yuruyus:
    while ci < len(commitler) and commitler[ci][0] < w[0]:
        ci += 1
    onceki = commitler[ci - 1][0] if ci > 0 else 0
    bantlar.append((onceki, w[0], w[1], w[2]))

# Y404: numaralandırmayı ÇAPRAŞ DOĞRULAMAYLA sabitle — ilk bandın A'sı
# çizelgenin b120 girdisiyle eşleşmeli
tablo_b120 = struct.unpack('<I', oku(TABLO_B120, 4))[0]


def a_cek(kol_insn):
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
    if idx_k is None:
        return None
    for j in range(idx_k + 1, min(idx_k + 5, len(satirlar_b))):
        if satirlar_b[j][1] in (0x105945a0, 0x105945a5):
            return satirlar_b[j][3]
    return None


# ilk bandın A'sını çek → b numarası
ilk_kol = None
for e in YAZ:
    if int(e[4], 16) == 0x10b6bd91 and int(e[1], 16) == 0x2f7b54:
        ilk_kol = e[0]
        break
ilk_A = a_cek(ilk_kol) if ilk_kol else None
kayma = 0
if ilk_A is not None:
    # ilk bant b120 mi? (iz 101,0M'den — v436 penceresi b120'den başlar)
    if ilk_A == tablo_b120:
        kayma = 0
        print(f'  çapraz-çapa: ilk bant A={ilk_A:#010x} == tablo b120 ✓ '
              '(numaralandırma sıfır kayma)')
    else:
        # kaydırarak ara
        for k in range(1, 30):
            ad = TABLO_B120 + 12 * k
            if ilk_A == struct.unpack('<I', oku(ad, 4))[0]:
                kayma = k
                print(f'  çapraz-çapa: ilk bant = b{120+k} (+{k} kayma)')
                break

tablo_sonuc = []
tablo_tam = 0
for idx, (bas, yur, taban, boyut) in enumerate(bantlar):
    blok = 120 + kayma + idx
    if bas < 101_000_000 or blok < 133:
        continue
    kol = None
    for e in YAZ:
        if bas <= e[0] <= yur and int(e[4], 16) == 0x10b6bd91 \
                and int(e[1], 16) == 0x2f7b54:
            kol = e[0]
            break
    if kol is None:
        continue
    A = a_cek(kol)
    if A is None:
        continue
    tablo_ad = TABLO_B120 + 12 * (blok - 120)
    tablo_A = struct.unpack('<I', oku(tablo_ad, 4))[0]
    uyum = A == tablo_A
    ongoru_uyum = None
    if blok >= 148:
        ong = PRE['ongoruler']['cizelge_ileri_b148_b155'].get(str(blok))
        ongoru_uyum = ong is not None and int(ong['A'], 16) == A
    # TABAN öncülü: b148 için
    taban_ongoru = None
    if blok == 148:
        taban_ongoru = {'ongoru': PRE['ongoruler']['b148_taban_ongoru'],
                        'gercek': hex(taban),
                        'uyum': hex(taban) == PRE['ongoruler']['b148_taban_ongoru']}
    if uyum:
        tablo_tam += 1
    tablo_sonuc.append({
        'blok': blok, 'yuruyus': yur, 'A': hex(A), 'tablo_A': hex(tablo_A),
        'tablo_uyum': uyum, 'oncul_uyum': ongoru_uyum,
        'taban': hex(taban), 'taban_ongoru': taban_ongoru,
        'not': 'ÖNCÜL' if blok >= 148 else 'geri-dönüşüm'})
    ek = f" · ÖNCÜL {'✓' if ongoru_uyum else '✗'}" if ongoru_uyum is not None else ''
    ek2 = f" · TABAN öncül {taban_ongoru['uyum']}" if taban_ongoru else ''
    print(f"  b{blok}: A={A:#010x} ↔ tablo={tablo_A:#010x} "
          f"{'✓' if uyum else '✗✗✗'}{ek}{ek2}")
SONUC['tablo_ekseni'] = {'tam': tablo_tam,
                         'toplam': len([t for t in tablo_sonuc if 'tablo_uyum' in t]),
                         'bantlar': tablo_sonuc}

# ---- E) B-formülü + RVA kapalı çevrim ----
print('\nE) B-formülü + RVA kapalı çevrim:')
b_olay = []
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        if int(p[1], 16) != 0x1055ec91:
            continue
        n = int(p[0])
        b_olay.append((n, int(p[2], 16), int(p[4], 16)))
b_kayitlar = []
for n, eax, ecx in b_olay:
    if n < 107_000_000:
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
# RVA kapalı çevrim: bant A⊕B == taban (b148+ bantları)
rva_cevrim = []
for t in tablo_sonuc:
    if t['blok'] < 148:
        continue
    # bu blokun B'si: b_{k} için üretim @walk_{k-1} − 1.108 civarı
    # bantların yürüyüşleri üzerinden eşleştir
    pass
# (RVA çevrimi donguler + b_kayitlar'dan yapılır — aşağıda)
if donguler and b_kayitlar:
    print('  RVA = A⊕B kapalı çevrim (yeni bantlar):')
    # her yeni blok için: A (tablo_ekseni) + B (walk_{k-1}−1.108 üretimi)
    for t in tablo_sonuc:
        blok = t['blok']
        if blok < 148 or 'A' not in t:
            continue
        # önceki bloğun yürüyüşü
        onceki_t = next((x for x in tablo_sonuc if x['blok'] == blok - 1), None)
        if not onceki_t:
            continue
        yur_onceki = onceki_t['yuruyus']
        aday_b = [b for b in b_kayitlar
                  if yur_onceki - 1500 < b['insn'] <= yur_onceki - 500]
        if not aday_b:
            continue
        B_deger = int(aday_b[-1]['B'], 16)
        A_deger = int(t['A'], 16)
        rva = A_deger ^ B_deger
        taban_gercek = int(t['taban'], 16)
        uyum = (0x10000000 | rva) == taban_gercek
        rva_cevrim.append({'blok': blok, 'A': t['A'], 'B': hex(B_deger),
                           'rva_hesap': hex(rva), 'taban_gercek': t['taban'],
                           'uyum': uyum})
        print(f"  b{blok}: A⊕B={rva:#010x} → TABAN {0x10000000|rva:#010x} "
              f"↔ gerçek {taban_gercek:#010x} {'✓' if uyum else '✗'}")
SONUC['rva_cevrim'] = rva_cevrim

# ---- F) V437 öngörüsü + bütçe ----
if donguler:
    son = donguler[-1]
    son_blok = 147 + len(donguler) - 1
    if son.get('commit_insn'):
        ongoru_yur = son['commit_insn'] + ZINCIR_GAP
        tablo_ad = TABLO_B120 + 12 * (son_blok + 1 - 120)
        tablo_A = struct.unpack('<I', oku(tablo_ad, 4))[0]
        # yeni rekor gövde?
        rekor = max(d['boyut'] for d in donguler)
        butce = ongoru_yur + 16 * rekor + 5 + 50_000
        SONUC['v437_ongoru'] = {
            'sonraki_yuruyus_basi': ongoru_yur,
            'sonraki_blok': son_blok + 1,
            'tablo_A_ongorusu': hex(tablo_A),
            'rekor_govde': rekor,
            'v437_butce': butce}
        print(f"\nF) V437 öngörüsü: b{son_blok+1} yürüyüş @#{ongoru_yur:,} · "
              f"A={tablo_A:#010x} · rekor gövde {rekor:,} → bütçe {butce:,}")
    # b147 öncül karşılaştırması
    d0 = donguler[0]
    if d0.get('commit_insn'):
        SONUC['b147_oncul_karsilama'] = {
            'komit_ongoru': PRE['ongoruler']['b147_komit_insn'],
            'komit_gercek': d0['commit_insn'],
            'komit_uyum': d0['commit_insn'] == PRE['ongoruler']['b147_komit_insn'],
            'crc_ongoru': PRE['ongoruler']['b147_yasa_crc'],
            'crc_gercek': d0['commit_crc'],
            'yasa_uyum': d0['commit_crc'] == PRE['ongoruler']['b147_yasa_crc']}

SONUC['ozet'] = {
    'capalar': 'hepsi birebir: ' + str(all(c['birebir'] for c in capalar.values())),
    'yasa': 'b1-b146: 146/146 (V435) · bu koşu: '
            + f"{sum(1 for d in donguler if d.get('yasa_tam'))}/{len(donguler)}",
    'denklem': 'b84-b146: 66/66 (V435) · bu koşu: '
               + f"{sum(1 for d in donguler if d.get('denklem_tam'))}/{len(donguler)}",
    'zincir': 'b116→b147: 34/34 (V435) · bu koşu: '
              + f"{sum(1 for d in donguler if d['zincir_tam'])}/{len(donguler)}",
    'tablo': f"A-çizelge: {tablo_tam}/{SONUC['tablo_ekseni']['toplam']}",
    'b_formul': f"üst birleştirme: {SONUC['b_formul_ekseni']['tam']}/"
                f"{SONUC['b_formul_ekseni']['toplam']}",
    'rva_cevrim': f"{sum(1 for r in rva_cevrim if r['uyum'])}/{len(rva_cevrim)}"}
json.dump(SONUC, open(f'{W}/v436_1_b147_test.json', 'w'), indent=1)
print(f'\n→ v436_1_b147_test.json ({time.time()-t0:.0f} sn)')
