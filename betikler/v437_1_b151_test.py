#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V437-1: b151 KOMİT + b152 TABAN ÖNCÜL TESTİ — altı-eksen doğrulama.
v437u1 koşusu (bütçe 109,86M; iz #101,0M'den — ~8,86M satır).
Öngörüler (v437_pre_ongoru.json — Y398, koşu-öncesi):
  - b151 komit @#108.811.944 · YASA crc 0x1b7443bd (statik, koşu-öncesi);
  - b152 yürüyüş #108.851.438 · TABAN 0x10bb228d (İKİNCİ koşu-öncesi taban);
  - b152 A = 0x2271c188 · b153 A = 0x4c81c280 · b154 A = 0x403bed7b.
Eksenler: A) çapalar + ON BİRİNCİ tam-band (v436u1 tamamı 7.750.000)
B) Δ≠1 · C) b151+ üç-eksen · D) A-çizelge + b152 TABAN öncülü ·
E) B-formülü + RVA çevrimi · F) V438 öngörüsü.
Çıktı: v437_1_b151_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v437u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
COMMIT_ON = 0x106141e9
ZINCIR_GAP = 39_494
B150_COMMIT = 108_617_771
TABLO_B120 = 0x1074848f
t0 = time.time()
SONUC = {}

PRE = json.load(open(f'{W}/v437_pre_ongoru.json'))

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v437u1_son_yazma.json', 'v436u1_son_yazma.json'),
        ('okuma', 'v437u1_son_okuma.json', 'v436u1_son_okuma.json'),
        ('rdtsc', 'v437u1_rdtsc.json', 'v436u1_rdtsc.json'),
        ('keylog', 'v437u1_keylog.json', 'v436u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

BAND_LO, BAND_HI = 101_000_000, 108_750_000
ort_uyum = ort_toplam = 0
with gzip.open(f'{W}/v436u1_tamiz.txt.gz', 'rt') as f36, open(IZ) as f37:
    onceki = {}
    for line in f36:
        p = line.split()
        if len(p) >= 10 and BAND_LO <= int(p[0]) < BAND_HI:
            onceki[int(p[0])] = line.rstrip('\n')
    for line in f37:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n in onceki:
                ort_toplam += 1
                if onceki[n] == line.rstrip('\n'):
                    ort_uyum += 1
print(f'A2) ham iz tam-band [101.0M,108.75M): {ort_uyum:,}/'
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


# ---- C) döngü taraması: b151+ ----
donguler = []
onceki_commit_insn = B150_COMMIT
kalan_yuruyus = [y for y in yuruyus if y[0] > B150_COMMIT]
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

blok_no = 151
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

# ---- D) A-çizelge + b152 TABAN öncülü ----
print('\nD) A-çizelge + TABAN öncül ekseni:')
YAZ = json.load(open(f'{W}/v437u1_olay_yazma.json'))
bantlar = []
ci = 0
for w in yuruyus:
    while ci < len(commitler) and commitler[ci][0] < w[0]:
        ci += 1
    onceki = commitler[ci - 1][0] if ci > 0 else 0
    bantlar.append((onceki, w[0], w[1], w[2]))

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


ilk_kol = None
for e in YAZ:
    if int(e[4], 16) == 0x10b6bd91 and int(e[1], 16) == 0x2f7b54:
        ilk_kol = e[0]
        break
ilk_A = a_cek(ilk_kol) if ilk_kol else None
kayma = 0
if ilk_A is not None:
    if ilk_A == tablo_b120:
        kayma = 0
        print(f'  çapraz-çapa: ilk bant = b120 ✓ (sıfır kayma)')
    else:
        for k in range(1, 40):
            ad = TABLO_B120 + 12 * k
            if ilk_A == struct.unpack('<I', oku(ad, 4))[0]:
                kayma = k
                print(f'  çapraz-çapa: ilk bant = b{120+k} (+{k})')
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
    if blok >= 152:
        ong = PRE['ongoruler']['cizelge_ileri_b152_b159'].get(str(blok))
        ongoru_uyum = ong is not None and int(ong['A'], 16) == A
    taban_ongoru = None
    if blok == 152:
        taban_ongoru = {'ongoru': PRE['ongoruler']['b152_taban_ongoru'],
                        'gercek': hex(taban),
                        'uyum': hex(taban) == PRE['ongoruler']['b152_taban_ongoru']}
    if uyum:
        tablo_tam += 1
    tablo_sonuc.append({
        'blok': blok, 'yuruyus': yur, 'A': hex(A), 'tablo_A': hex(tablo_A),
        'tablo_uyum': uyum, 'oncul_uyum': ongoru_uyum,
        'taban': hex(taban), 'taban_ongoru': taban_ongoru,
        'not': 'ÖNCÜL' if blok >= 152 else 'geri-dönüşüm'})
    ek = f" · ÖNCÜL {'✓' if ongoru_uyum else '✗'}" if ongoru_uyum is not None else ''
    ek2 = f" · TABAN öncül {taban_ongoru['uyum']}" if taban_ongoru else ''
    print(f"  b{blok}: A={A:#010x} ↔ tablo={tablo_A:#010x} "
          f"{'✓' if uyum else '✗✗✗'}{ek}{ek2}")
SONUC['tablo_ekseni'] = {'tam': tablo_tam,
                         'toplam': len([t for t in tablo_sonuc if 'tablo_uyum' in t]),
                         'bantlar': tablo_sonuc}

# ---- E) B-formülü + RVA çevrimi ----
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
    if n < 108_700_000:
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
rva_cevrim = []
if donguler and b_kayitlar:
    print('  RVA = A⊕B kapalı çevrim (yeni bantlar):')
    for t in tablo_sonuc:
        blok = t['blok']
        if blok < 152 or 'A' not in t:
            continue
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

# ---- F) V438 öngörüsü ----
if donguler:
    son = donguler[-1]
    son_blok = 151 + len(donguler) - 1
    if son.get('commit_insn'):
        ongoru_yur = son['commit_insn'] + ZINCIR_GAP
        tablo_ad = TABLO_B120 + 12 * (son_blok + 1 - 120)
        tablo_A = struct.unpack('<I', oku(tablo_ad, 4))[0]
        rekor = max(d['boyut'] for d in donguler)
        butce = ongoru_yur + 16 * rekor + 5 + 50_000
        SONUC['v438_ongoru'] = {
            'sonraki_yuruyus_basi': ongoru_yur,
            'sonraki_blok': son_blok + 1,
            'tablo_A_ongorusu': hex(tablo_A),
            'rekor_govde': rekor, 'v438_butce': butce}
        print(f"\nF) V438 öngörüsü: b{son_blok+1} yürüyüş @#{ongoru_yur:,} · "
              f"A={tablo_A:#010x} · rekor {rekor:,} → bütçe {butce:,}")
    d0 = donguler[0]
    if d0.get('commit_insn'):
        SONUC['b151_oncul_karsilama'] = {
            'komit_ongoru': PRE['ongoruler']['b151_komit_insn'],
            'komit_gercek': d0['commit_insn'],
            'komit_uyum': d0['commit_insn'] == PRE['ongoruler']['b151_komit_insn'],
            'crc_ongoru': PRE['ongoruler']['b151_yasa_crc'],
            'crc_gercek': d0['commit_crc'],
            'yasa_uyum': d0['commit_crc'] == PRE['ongoruler']['b151_yasa_crc']}

SONUC['ozet'] = {
    'capalar': 'hepsi birebir: ' + str(all(c['birebir'] for c in capalar.values())),
    'yasa': 'b1-b150: 150/150 (V436) · bu koşu: '
            + f"{sum(1 for d in donguler if d.get('yasa_tam'))}/{len(donguler)}",
    'denklem': 'b84-b150: 70/70 (V436) · bu koşu: '
               + f"{sum(1 for d in donguler if d.get('denklem_tam'))}/{len(donguler)}",
    'zincir': 'b116→b151: 39/39 (V436) · bu koşu: '
              + f"{sum(1 for d in donguler if d['zincir_tam'])}/{len(donguler)}",
    'tablo': f"A-çizelge: {tablo_tam}/{SONUC['tablo_ekseni']['toplam']}",
    'b_formul': f"üst birleştirme: {SONUC['b_formul_ekseni']['tam']}/"
                f"{SONUC['b_formul_ekseni']['toplam']}",
    'rva_cevrim': f"{sum(1 for r in rva_cevrim if r['uyum'])}/{len(rva_cevrim)}"}
json.dump(SONUC, open(f'{W}/v437_1_b151_test.json', 'w'), indent=1)
print(f'\n→ v437_1_b151_test.json ({time.time()-t0:.0f} sn)')
