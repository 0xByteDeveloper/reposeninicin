#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432-1: b123 ÖNGÖRÜ TESTİ — zincir 8/8 + otomatik döngü taraması.
v432u1 koşusu (bütçe 103,70M, iz #101,0M'den — ~2,7M satır).
Öngörüler (V431-1D):
  - b123 yürüyüş-başı @#102.274.829 (zincir 8. boşluk:
    b122 commit 102.235.335 + 39.494) — taban/boyut/gövde KEŞİF;
  - commit @#yürüyüş-başı + 16×boyut + 5 (Y362 denklemi);
  - crc = statik crc (öz-checksum yasası — YASA 123/123);
  - bütçe 103,70M (Y385 üst-seviye): b123 komiti + b124 yürüyüş-başı +
    b124 komiti en kötü durum gövde (42.737 bayt) altında TEK KOŞUDA.
Katmanlar:
  A) çapalar: v432u1 ↔ v431u1 olay günlükleri önek birebir + ham-iz
     tam-band [101.0M, 102.26M) — ALTINCI ikili-katman çapası, tarihin
     en genişi (önceki izin TAMAMI: 1,26M satır).
  B) Δ≠1 taraması.
  C) b123 testi: zincir 8/8 + keşif + denklem + yasa.
  D) ek döngüler: izdeki TÜM sonraki (yürüyüş, commit) çiftleri —
     her biri üç-eksen (yasa+denklem+zincir) doğrulanır (Y385 bedava).
  E) V433 öngörüsü: son commit + 39.494.
Çıktı: v432_1_b123_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v432u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
COMMIT_ON = 0x106141e9
ZINCIR_GAP = 39_494
B122_COMMIT = 102_235_335
B123_BAS_ONGORU = B122_COMMIT + ZINCIR_GAP   # 102.274.829
t0 = time.time()
SONUC = {}

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v432u1_son_yazma.json', 'v431u1_son_yazma.json'),
        ('okuma', 'v432u1_son_okuma.json', 'v431u1_son_okuma.json'),
        ('rdtsc', 'v432u1_rdtsc.json', 'v431u1_rdtsc.json'),
        ('keylog', 'v432u1_keylog.json', 'v431u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

# A2) ham iz tam-band: v431u1 izinin TAMAMI [101.0M, 102.26M)
BAND_LO, BAND_HI = 101_000_000, 102_260_000
ort_uyum = ort_toplam = 0
with gzip.open(f'{W}/v431u1_tamiz.txt.gz', 'rt') as f31, open(IZ) as f32:
    onceki = {}
    for line in f31:
        p = line.split()
        if len(p) >= 10 and BAND_LO <= int(p[0]) < BAND_HI:
            onceki[int(p[0])] = line.rstrip('\n')
    for line in f32:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n in onceki:
                ort_toplam += 1
                if onceki[n] == line.rstrip('\n'):
                    ort_uyum += 1
print(f'A2) ham iz tam-band [101.0M,102.26M): {ort_uyum:,}/'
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

# ---- DLL + statik crc altyapısı (v431-1 deseni) ----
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


# ---- C+D) döngü taraması: b123 ve sonrası TÜM çiftler ----
# döngü kuralı (aile yasası):
#   yürüyüş-başı_{k+1} = commit_k + 39.494            (zincir)
#   commit_k = yürüyüş-başı_k + 16×boyut_k + 5        (denklem)
#   commit crc_k = statik crc(taban_k, boyut_k)       (yasa)
donguler = []
onceki_commit_insn = B122_COMMIT
kalan_yuruyus = [y for y in yuruyus if y[0] > B122_COMMIT]
for y in kalan_yuruyus:
    bas, taban, boyut = y
    zincir_fark = bas - (onceki_commit_insn + ZINCIR_GAP)
    statik = crc_aile(oku(taban, boyut))
    denklem_commit = bas + 16 * boyut + 5
    aday = [c for c in commitler if c[0] > bas]
    if aday:
        c_insn, c_crc = aday[0]
        denklem_fark = c_insn - denklem_commit
        crc_fark = (c_crc - statik) & M32
        govde = c_insn - bas - 5
        hiz = govde / boyut if boyut else 0
        kayit = {
            'yuruyus_basi': bas, 'taban': hex(taban), 'boyut': boyut,
            'statik_crc': hex(statik),
            'commit_insn': c_insn, 'commit_crc': hex(c_crc),
            'zincir_fark': zincir_fark, 'denklem_fark': denklem_fark,
            'crc_fark': crc_fark,
            'yasa_tam': c_crc == statik, 'denklem_tam': denklem_fark == 0,
            'zincir_tam': zincir_fark == 0,
            'govde_talimat': govde, 'talimat_bayt': round(hiz, 4),
            '16_yakin': abs(hiz - 16.0) < 0.01}
        onceki_commit_insn = c_insn
    else:
        kayit = {
            'yuruyus_basi': bas, 'taban': hex(taban), 'boyut': boyut,
            'statik_crc': hex(statik),
            'commit': 'bütçe dışı — iz sonunda görülmedi',
            'zincir_fark': zincir_fark, 'zincir_tam': zincir_fark == 0}
    donguler.append(kayit)

if donguler:
    d0 = donguler[0]
    idx = 123
    print(f"C) b{idx}: yürüyüş @{d0['yuruyus_basi']:,} · taban {d0['taban']} · "
          f"boyut {d0['boyut']:,} · zincir {d0.get('zincir_fark'):+d} "
          f"{'✓ 8/8' if d0.get('zincir_tam') else '✗'}"
          + (f" · commit @{d0.get('commit_insn'):,} · crc {d0.get('commit_crc')}"
             f" ↔ statik {d0.get('statik_crc')} → "
             f"{'YASA 123/123 ✓' if d0.get('yasa_tam') else 'FARK ✗'}"
             f" · denklem {d0.get('denklem_fark'):+d} "
             f"{'✓ 43/43' if d0.get('denklem_tam') else '✗'}"
             f" · gövde {d0.get('govde_talimat'):,}/{d0['boyut']:,} = "
             f"{d0.get('talimat_bayt')} talimat/bayt"
             if d0.get('commit_insn') else ' · commit bütçe dışı'))
    for i, d in enumerate(donguler[1:], start=124):
        durum = 'ÜÇ-EKSEN TAM ✓' if (d.get('yasa_tam') and d.get('denklem_tam')
                                     and d.get('zincir_tam')) else '✗'
        print(f"D) b{i}: @{d['yuruyus_basi']:,} · taban {d['taban']} · "
              f"boyut {d['boyut']:,} · "
              + (f"commit @{d.get('commit_insn'):,} · {durum} · "
                 f"gövde {d.get('talimat_bayt')} t/b"
                 if d.get('commit_insn') else 'commit bütçe dışı'))
SONUC['donguler'] = donguler

# ---- E) V433 öngörüsü ----
if donguler:
    son = donguler[-1]
    if son.get('commit_insn'):
        ongoru = son['commit_insn'] + ZINCIR_GAP
        SONUC['v433_ongoru'] = {
            'sonraki_yuruyus_basi': ongoru,
            'not': 'V433 testi — zincir öngörüsü (son commit + 39.494)'}
        print(f"E) V433 öngörüsü: sonraki yürüyüş-başı @#{ongoru:,}")

SONUC['ozet'] = {
    'capalar': 'hepsi birebir: ' + str(all(c['birebir'] for c in capalar.values())),
    'yasa': f"b1-b122: 122/122 (V431) · bu koşu: "
            + f"{sum(1 for d in donguler if d.get('yasa_tam'))}/{len(donguler)}",
    'denklem': f"b84-b122: 42/42 (V431) · bu koşu: "
               + f"{sum(1 for d in donguler if d.get('denklem_tam'))}/{len(donguler)}",
    'zincir': f"b116→b122: 7/7 (V431) · bu koşu: "
              + f"{sum(1 for d in donguler if d.get('zincir_tam'))}/{len(donguler)}"}
json.dump(SONUC, open(f'{W}/v432_1_b123_test.json', 'w'), indent=1)
print(f'\n→ v432_1_b123_test.json ({time.time()-t0:.0f} sn)')
