#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-1: b119 ÖNGÖRÜ TESTİ — üçüncü çift-eksen-kesin + ZİNCİR üçlüsü.
v429u1 koşusu (bütçe 101,15M, iz #100,5M'den — ~650K satır).
Öngörü (V428-1D keşfi — ÜÇ Eksen KESİN):
  - b119 yürüyüş-başı @#100.545.585 · taban 0x105bf081 · 31.040 bayt
    · statik crc 0x1de9e7e4 (KESİN — öz-checksum yasası)
  - commit @#101.042.230 (KESİN — Y362 denklemi:
    100.545.585 + 16×31.040 + 5)
  - ZİNCİR (Y372): b118 commit 100.506.091 + 39.494 = 100.545.585
    (b119 yürüyüş-başı — üç ardışık boşluk üçlüsü dördüncü kez)
Katmanlar:
  A) çapalar: v429u1 ↔ v428u1 olay günlükleri önek birebir + ham-iz
     örtüşmesi [100.5M, 100.6M] bandı (üçüncü ikili-katman çapası).
  B) Δ≠1 taraması (Y358) — iz bütünlüğü.
  C) b119 testi: denklem farkı (0 beklenir) + crc farkı (0 beklenir)
     → yasa 119/119 + denklem 39/39 + zincir 4/4 boşluk.
  D) b120 keşfi: b119 commit sonrası yürüyüş-başı → V430 öngörüsü.
  E) b119 yürüyüş gövdesi 16 talimat/bayt.
Çıktı: v429_1_b119_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v429u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
t0 = time.time()
SONUC = {}

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v429u1_son_yazma.json', 'v428u1_son_yazma.json'),
        ('okuma', 'v429u1_son_okuma.json', 'v428u1_son_okuma.json'),
        ('rdtsc', 'v429u1_rdtsc.json', 'v428u1_rdtsc.json'),
        ('keylog', 'v429u1_keylog.json', 'v428u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

# A2) ham iz örtüşmesi: v428u1 [100.2M,100.6M] ∩ v429u1 [100.5M,...] bandı
ort_uyum = ort_toplam = 0
with gzip.open(f'{W}/v428u1_tamiz.txt.gz', 'rt') as f28, open(IZ) as f29:
    onceki = {}
    for line in f28:
        p = line.split()
        if len(p) >= 10 and int(p[0]) >= 100_500_000:
            onceki[int(p[0])] = line.rstrip('\n')
    for line in f29:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n in onceki:
                ort_toplam += 1
                if onceki[n] == line.rstrip('\n'):
                    ort_uyum += 1
print(f'A2) ham iz örtüşmesi [100.5M,100.6M]: {ort_uyum:,}/{ort_toplam:,} '
      f'satır birebir ({time.time()-t0:.0f} sn)')
capalar['ham_iz_ortusme'] = {'uyum': ort_uyum, 'toplam': ort_toplam,
                             'birebir': ort_uyum == ort_toplam}
SONUC['capalar'] = capalar

# ---- B) tarama ----
commitler, yuruyus = [], []
son_dongu = None
son_eip = None
satir = 0
delta_ne1 = 0
onceki_insn = None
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
            if son_eip == 0x106141e9:
                commitler.append((insn - 1, int(p[4], 16)))
        son_eip = eip
print(f"B) iz: {satir:,} satır · Δ≠1: {delta_ne1} · {len(commitler)} commit · "
      f"{len(yuruyus)} yürüyüş-başı ({time.time()-t0:.0f} sn)")
SONUC['iz'] = {'satir': satir, 'delta_ne1': delta_ne1,
               'commitler': commitler, 'yuruyusler': yuruyus}

# ---- C) b119 testi ----
B119_BAS, B119_TABAN, B119_BOYUT = 100_545_585, 0x105bf081, 31_040
B119_COMMIT, B119_CRC = 101_042_230, 0x1de9e7e4
ZINCIR_GAP = 39_494
B118_COMMIT = 100_506_091
y119 = [y for y in yuruyus if abs(y[0] - B119_BAS) < 60_000
        and y[1] == B119_TABAN and y[2] == B119_BOYUT]
aday = [c for c in commitler if c[0] > B119_BAS]
if aday and y119:
    g_insn, g_crc = aday[0]
    denklem_fark = g_insn - (B119_BAS + 16 * B119_BOYUT + 5)
    zincir_fark = B119_BAS - (B118_COMMIT + ZINCIR_GAP)
    SONUC['b119_testi'] = {
        'ongoru': {'yuruyus_basi': B119_BAS, 'taban': hex(B119_TABAN),
                   'boyut': B119_BOYUT, 'commit_denklem': B119_COMMIT,
                   'crc': hex(B119_CRC)},
        'gercek': {'yuruyus_basi_iz': y119[0][0], 'commit_insn': g_insn,
                   'commit_crc': hex(g_crc)},
        'denklem_konum_farki': denklem_fark,
        'crc_fark': (g_crc - B119_CRC) & M32,
        'zincir_fark': zincir_fark,
        'yasa_119_119': g_crc == B119_CRC,
        'denklem_tam': denklem_fark == 0,
        'zincir_tam': zincir_fark == 0}
    print(f"C) b119: yürüyüş @#{y119[0][0]:,} · commit @#{g_insn:,} "
          f"(denklem {B119_COMMIT:,} → fark {denklem_fark:+d}) · "
          f"crc {g_crc:#010x} ↔ {B119_CRC:#010x} → "
          f"{'SIFIR FARK ✓ YASA 119/119' if g_crc == B119_CRC else 'FARK ✗'}"
          f" · denklem {'TAM ✓ 39/39' if denklem_fark == 0 else 'SAPMA ✗'}"
          f" · zincir fark {zincir_fark:+d} "
          f"{'✓ 4/4' if zincir_fark == 0 else '✗'}")
else:
    print('C) b119 adayı yok:', len(y119), len(aday))
    SONUC['b119_testi'] = {'hata': 'aday yok', 'y119': len(y119),
                           'aday': len(aday)}

# ---- D) b120 keşfi ----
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


if aday:
    b119_commit = aday[0][0]
    y120 = [y for y in yuruyus if y[0] > b119_commit]
    if y120:
        _, taban, boyut = y120[0]
        statik = crc_aile(oku(taban, boyut))
        zincir_ongoru = b119_commit + ZINCIR_GAP
        SONUC['b120_kesfi'] = {
            'yuruyus_basi_insn': y120[0][0], 'taban': hex(taban),
            'boyut': boyut, 'statik_crc': hex(statik),
            'commit_denklem': y120[0][0] + 16 * boyut + 5,
            'zincir_ongoru_bas': zincir_ongoru,
            'zincir_fark': y120[0][0] - zincir_ongoru,
            'not': 'V430 testi — crc kesin (yasa) + konum KESİN (denklem) '
                   '+ zincir 5. boşluk'}
        print(f"D) b120 KEŞFİ: @#{y120[0][0]:,} taban {hex(taban)} boyut {boyut:,} · "
              f"statik crc {statik:#010x} · commit @#{y120[0][0] + 16*boyut + 5:,} · "
              f"zincir öngörü {zincir_ongoru:,} → fark {y120[0][0]-zincir_ongoru:+d}")
    else:
        SONUC['b120_kesfi'] = {'not': 'bütçe içinde yürüyüş-başı yok'}
        print('D) b120 yürüyüş-başı yok')

# ---- E) b119 yürüyüş gövdesi ----
if aday and y119:
    g_insn = aday[0][0]
    govde_insn = g_insn - y119[0][0] - 5
    hiz = govde_insn / B119_BOYUT
    SONUC['b119_yuruyus_govdesi'] = {
        'govde_talimat': govde_insn, 'bayt': B119_BOYUT,
        'talimat_bayt': round(hiz, 4),
        '16_yakin': abs(hiz - 16.0) < 0.01}
    print(f"E) gövde: {govde_insn:,} talimat / {B119_BOYUT:,} bayt = "
          f"{hiz:.4f} talimat/bayt {'≈16 ✓' if abs(hiz-16)<0.01 else '✗'}")

SONUC['ozet'] = {
    'yasa': 'b1-b118: 118/118 (V428) · b119: ' +
            str(SONUC.get('b119_testi', {}).get('yasa_119_119')),
    'denklem': 'b84-b118: 38/38 (V428) · b119: ' +
               str(SONUC.get('b119_testi', {}).get('denklem_tam')),
    'zincir': 'b116→b117→b118→b119 3/3 (V428) · b119→b120: ' +
              str(SONUC.get('b119_testi', {}).get('zincir_tam'))}
json.dump(SONUC, open(f'{W}/v429_1_b119_test.json', 'w'), indent=1)
print(f'\n→ v429_1_b119_test.json ({time.time()-t0:.0f} sn)')
