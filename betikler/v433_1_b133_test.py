#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-1D: b133 ÖNGÖRÜ TESTİ — zincir 18/18 + otomatik döngü taraması.
v433u1 koşusu (bütçe 105,15M — Y385 üst-seviye, iz #101,0M'den — ~4,15M satır).
Öngörüler (V432-1E):
  - b133 yürüyüş-başı @#103.712.491 (zincir: b132 commit 103.672.997 +
    39.494) — taban/boyut/gövde KEŞİF;
  - commit @#yürüyüş-başı + 16×boyut + 5 (Y362 denklemi);
  - crc = statik crc (öz-checksum yasası — YASA 133/133 hedefi);
  - bütçe 105,15M: b133 komiti + b134 yürüyüş-başı + b134 komiti (en kötü
    durum) TEK KOŞUDA.
Katmanlar:
  A) çapalar: v433u1 ↔ v432u1 olay günlükleri önek birebir + ham-iz
     TAM-BAND [101.0M, 103.7M) — YEDİNCİ ikili-katman çapası: önceki izin
     TAMAMI (2,7M satır) — üst üste ikinci kez (tarihte ilk).
  B) Δ≠1 taraması.
  C) b133 testi: zincir 18/18 + keşif + denklem + yasa.
  D) ek döngüler: izdeki TÜM sonraki (yürüyüş, commit) çiftleri — üç-eksen.
  E) V434 öngörüsü: son commit + 39.494.
Çıktı: v433_1_b133_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v433u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
COMMIT_ON = 0x106141e9
ZINCIR_GAP = 39_494
B132_COMMIT = 103_672_997
B133_BAS_ONGORU = B132_COMMIT + ZINCIR_GAP   # 103.712.491
t0 = time.time()
SONUC = {}

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v433u1_son_yazma.json', 'v432u1_son_yazma.json'),
        ('okuma', 'v433u1_son_okuma.json', 'v432u1_son_okuma.json'),
        ('rdtsc', 'v433u1_rdtsc.json', 'v432u1_rdtsc.json'),
        ('keylog', 'v433u1_keylog.json', 'v432u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

# A2) ham iz tam-band: v432u1 izinin TAMAMI [101.0M, 103.7M)
BAND_LO, BAND_HI = 101_000_000, 103_700_000
ort_uyum = ort_toplam = 0
with gzip.open(f'{W}/v432u1_tamiz.txt.gz', 'rt') as f32, open(IZ) as f33:
    onceki = {}
    for line in f32:
        p = line.split()
        if len(p) >= 10 and BAND_LO <= int(p[0]) < BAND_HI:
            onceki[int(p[0])] = line.rstrip('\n')
    for line in f33:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n in onceki:
                ort_toplam += 1
                if onceki[n] == line.rstrip('\n'):
                    ort_uyum += 1
print(f'A2) ham iz tam-band [101.0M,103.7M): {ort_uyum:,}/'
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

# ---- DLL + statik crc ----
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


# ---- C+D) döngü taraması ----
donguler = []
onceki_commit_insn = B132_COMMIT
kalan_yuruyus = [y for y in yuruyus if y[0] > B132_COMMIT]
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
    print(f"C) b133: yürüyüş @{d0['yuruyus_basi']:,} (öngörü {B133_BAS_ONGORU:,}) · "
          f"taban {d0['taban']} · boyut {d0['boyut']:,} · "
          f"zincir {d0.get('zincir_fark'):+d} "
          f"{'✓ 18/18' if d0.get('zincir_tam') else '✗'}"
          + (f" · commit @{d0.get('commit_insn'):,} · crc {d0.get('commit_crc')}"
             f" ↔ statik {d0.get('statik_crc')} → "
             f"{'YASA 133/133 ✓' if d0.get('yasa_tam') else 'FARK ✗'}"
             f" · denklem {d0.get('denklem_fark'):+d} "
             f"{'✓ 53/53' if d0.get('denklem_tam') else '✗'}"
             f" · gövde {d0.get('govde_talimat'):,}/{d0['boyut']:,} = "
             f"{d0.get('talimat_bayt')} t/b"
             if d0.get('commit_insn') else ' · commit bütçe dışı'))
    for i, d in enumerate(donguler[1:], start=134):
        durum = 'ÜÇ-EKSEN TAM ✓' if (d.get('yasa_tam') and d.get('denklem_tam')
                                     and d.get('zincir_tam')) else '✗'
        print(f"D) b{i}: @{d['yuruyus_basi']:,} · taban {d['taban']} · "
              f"boyut {d['boyut']:,} · "
              + (f"commit @{d.get('commit_insn'):,} · {durum} · "
                 f"gövde {d.get('talimat_bayt')} t/b"
                 if d.get('commit_insn') else 'commit bütçe dışı'))
SONUC['donguler'] = donguler

# ---- E) V434 öngörüsü ----
if donguler:
    son = donguler[-1]
    if son.get('commit_insn'):
        ongoru = son['commit_insn'] + ZINCIR_GAP
        SONUC['v434_ongoru'] = {
            'sonraki_yuruyus_basi': ongoru,
            'not': 'V434 testi — zincir öngörüsü (son commit + 39.494)'}
        print(f"E) V434 öngörüsü: sonraki yürüyüş-başı @#{ongoru:,}")

SONUC['ozet'] = {
    'capalar': 'hepsi birebir: ' + str(all(c['birebir'] for c in capalar.values())),
    'yasa': f"b1-b132: 132/132 (V432) · bu koşu: "
            + f"{sum(1 for d in donguler if d.get('yasa_tam'))}/{len(donguler)}",
    'denklem': f"b84-b132: 52/52 (V432) · bu koşu: "
               + f"{sum(1 for d in donguler if d.get('denklem_tam'))}/{len(donguler)}",
    'zincir': f"b116→b132: 17/17 (V432) · bu koşu: "
              + f"{sum(1 for d in donguler if d.get('zincir_tam'))}/{len(donguler)}"}
json.dump(SONUC, open(f'{W}/v433_1_b133_test.json', 'w'), indent=1)
print(f'\n→ v433_1_b133_test.json ({time.time()-t0:.0f} sn)')
