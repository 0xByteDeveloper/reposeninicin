#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-1: b121 ÖNGÖRÜ TESTİ — beşinci çift-eksen-kesin + ZİNCİR 6/6.
v431u1 koşusu (bütçe 102,26M, iz #101,0M'den — ~1,26M satır).
Öngörü (V430-1D keşfi):
  - b121 yürüyüş-başı @#101.805.015 · taban 0x105c69c5 · 24.359 bayt
    · statik crc 0x7e61bb61 (KESİN — öz-checksum yasası)
  - commit @#102.194.764 (KESİN — Y362 denklemi:
    = 101.805.015 + 16×24.359 + 5)
  - ZİNCİR 6. boşluk: b120 commit 101.765.521 + 39.494 = 101.805.015
Katmanlar:
  A) çapalar: v431u1 ↔ v430u1 olay günlükleri önek birebir + ham-iz
     tam-band örtüşmesi [101.0M, 101.85M] (BEŞİNCİ ikili-katman çapası —
     850K satır, şimdiye kadarki en geniş).
  B) Δ≠1 taraması.
  C) b121 testi: denklem + crc + zincir (6/6).
  D) b122 keşfi: b121 commit sonrası yürüyüş-başı → V432 öngörüsü.
  E) b121 yürüyüş gövdesi 16 talimat/bayt.
Çıktı: v431_1_b121_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v431u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
t0 = time.time()
SONUC = {}

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v431u1_son_yazma.json', 'v430u1_son_yazma.json'),
        ('okuma', 'v431u1_son_okuma.json', 'v430u1_son_okuma.json'),
        ('rdtsc', 'v431u1_rdtsc.json', 'v430u1_rdtsc.json'),
        ('keylog', 'v431u1_keylog.json', 'v430u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

# A2) ham iz tam-band örtüşmesi: v430u1 [101.0M, 101.85M] ∩ v431u1
ort_uyum = ort_toplam = 0
with gzip.open(f'{W}/v430u1_tamiz.txt.gz', 'rt') as f30, open(IZ) as f31:
    onceki = {}
    for line in f30:
        p = line.split()
        if len(p) >= 10 and 101_000_000 <= int(p[0]) < 101_850_000:
            onceki[int(p[0])] = line.rstrip('\n')
    for line in f31:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n in onceki:
                ort_toplam += 1
                if onceki[n] == line.rstrip('\n'):
                    ort_uyum += 1
print(f'A2) ham iz tam-band örtüşmesi [101.0M,101.85M]: {ort_uyum:,}/'
      f'{ort_toplam:,} satır birebir ({time.time()-t0:.0f} sn)')
capalar['ham_iz_tamband'] = {'uyum': ort_uyum, 'toplam': ort_toplam,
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

# ---- C) b121 testi ----
B121_BAS, B121_TABAN, B121_BOYUT = 101_805_015, 0x105c69c5, 24_359
B121_COMMIT, B121_CRC = 102_194_764, 0x7e61bb61
ZINCIR_GAP = 39_494
B120_COMMIT = 101_765_521
y121 = [y for y in yuruyus if abs(y[0] - B121_BAS) < 80_000
        and y[1] == B121_TABAN and y[2] == B121_BOYUT]
aday = [c for c in commitler if c[0] > B121_BAS]
if aday and y121:
    g_insn, g_crc = aday[0]
    denklem_fark = g_insn - (B121_BAS + 16 * B121_BOYUT + 5)
    zincir_fark = B121_BAS - (B120_COMMIT + ZINCIR_GAP)
    SONUC['b121_testi'] = {
        'ongoru': {'yuruyus_basi': B121_BAS, 'taban': hex(B121_TABAN),
                   'boyut': B121_BOYUT, 'commit_denklem': B121_COMMIT,
                   'crc': hex(B121_CRC)},
        'gercek': {'yuruyus_basi_iz': y121[0][0], 'commit_insn': g_insn,
                   'commit_crc': hex(g_crc)},
        'denklem_konum_farki': denklem_fark,
        'crc_fark': (g_crc - B121_CRC) & M32,
        'zincir_fark': zincir_fark,
        'yasa_121_121': g_crc == B121_CRC,
        'denklem_tam': denklem_fark == 0,
        'zincir_tam': zincir_fark == 0}
    print(f"C) b121: yürüyüş @#{y121[0][0]:,} · commit @#{g_insn:,} "
          f"(denklem {B121_COMMIT:,} → fark {denklem_fark:+d}) · "
          f"crc {g_crc:#010x} ↔ {B121_CRC:#010x} → "
          f"{'SIFIR FARK ✓ YASA 121/121' if g_crc == B121_CRC else 'FARK ✗'}"
          f" · denklem {'TAM ✓ 41/41' if denklem_fark == 0 else 'SAPMA ✗'}"
          f" · zincir {zincir_fark:+d} {'✓ 6/6' if zincir_fark == 0 else '✗'}")
else:
    print('C) b121 adayı yok:', len(y121), len(aday))
    SONUC['b121_testi'] = {'hata': 'aday yok', 'y121': len(y121),
                           'aday': len(aday)}

# ---- D) b122 keşfi ----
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
    b121_commit = aday[0][0]
    y122 = [y for y in yuruyus if y[0] > b121_commit]
    if y122:
        _, taban, boyut = y122[0]
        statik = crc_aile(oku(taban, boyut))
        zincir_ongoru = b121_commit + ZINCIR_GAP
        SONUC['b122_kesfi'] = {
            'yuruyus_basi_insn': y122[0][0], 'taban': hex(taban),
            'boyut': boyut, 'statik_crc': hex(statik),
            'commit_denklem': y122[0][0] + 16 * boyut + 5,
            'zincir_ongoru_bas': zincir_ongoru,
            'zincir_fark': y122[0][0] - zincir_ongoru,
            'not': 'V432 testi — üçlü öngörü (yasa + denklem + zincir 7. boşluk)'}
        print(f"D) b122 KEŞFİ: @#{y122[0][0]:,} taban {hex(taban)} boyut "
              f"{boyut:,} · statik crc {statik:#010x} · commit @#"
              f"{y122[0][0] + 16*boyut + 5:,} · zincir fark "
              f"{y122[0][0]-zincir_ongoru:+d}")
        # D2) b122 ÜÇ-EKSEN TESTİ — commit bütçe içinde göründü!
        if len(aday) >= 2:
            g2_insn, g2_crc = aday[1]
            denklem2 = g2_insn - (y122[0][0] + 16 * boyut + 5)
            zincir2 = y122[0][0] - (b121_commit + ZINCIR_GAP)
            SONUC['b122_testi'] = {
                'yuruyus_basi_iz': y122[0][0], 'commit_insn': g2_insn,
                'commit_crc': hex(g2_crc), 'statik_crc': hex(statik),
                'denklem_konum_farki': denklem2,
                'crc_fark': (g2_crc - statik) & M32,
                'zincir_fark': zincir2,
                'yasa_122_122': g2_crc == statik,
                'denklem_tam': denklem2 == 0,
                'zincir_tam': zincir2 == 0}
            print(f"D2) b122 ÜÇ-EKSEN: commit @#{g2_insn:,} · crc "
                  f"{g2_crc:#010x} ↔ statik {statik:#010x} → "
                  f"{'YASA 122/122 ✓' if g2_crc == statik else 'FARK ✗'}"
                  f" · denklem {denklem2:+d} {'✓ 42/42' if denklem2 == 0 else '✗'}"
                  f" · zincir {zincir2:+d} {'✓ 7/7' if zincir2 == 0 else '✗'}")
        # D3) b123 zincir öngörüsü (V432 malzemesi)
        if len(aday) >= 2:
            b122_commit = aday[1][0]
            SONUC['b123_ongoru'] = {
                'yuruyus_basi_ongoru': b122_commit + ZINCIR_GAP,
                'not': 'V432 testi — zincir 8. boşluk öngörüsü'}
            print(f"D3) b123 zincir öngörüsü: yürüyüş-başı @#"
                  f"{b122_commit + ZINCIR_GAP:,}")
    else:
        SONUC['b122_kesfi'] = {'not': 'bütçe içinde yürüyüş-başı yok'}
        print('D) b122 yürüyüş-başı yok')

# ---- E) b121 gövde ----
if aday and y121:
    g_insn = aday[0][0]
    govde_insn = g_insn - y121[0][0] - 5
    hiz = govde_insn / B121_BOYUT
    SONUC['b121_yuruyus_govdesi'] = {
        'govde_talimat': govde_insn, 'bayt': B121_BOYUT,
        'talimat_bayt': round(hiz, 4),
        '16_yakin': abs(hiz - 16.0) < 0.01}
    print(f"E) gövde: {govde_insn:,} talimat / {B121_BOYUT:,} bayt = "
          f"{hiz:.4f} talimat/bayt {'≈16 ✓' if abs(hiz-16)<0.01 else '✗'}")

SONUC['ozet'] = {
    'yasa': 'b1-b120: 120/120 (V430) · b121: ' +
            str(SONUC.get('b121_testi', {}).get('yasa_121_121')),
    'denklem': 'b84-b120: 40/40 (V430) · b121: ' +
               str(SONUC.get('b121_testi', {}).get('denklem_tam')),
    'zincir': 'b116→b121: 5/5 (V430) · b121→b122: ' +
              str(SONUC.get('b121_testi', {}).get('zincir_tam'))}
json.dump(SONUC, open(f'{W}/v431_1_b121_test.json', 'w'), indent=1)
print(f'\n→ v431_1_b121_test.json ({time.time()-t0:.0f} sn)')
