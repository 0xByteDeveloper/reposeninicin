#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-1: b120 ÖNGÖRÜ TESTİ — dördüncü çift-eksen-kesin + ZİNCİR 5/5.
v430u1 koşusu (bütçe 101,85M, iz #101,0M'den — ~850K satır).
Öngörü (V429-1D keşfi — ÜÇ Eksen KESİN):
  - b120 yürüyüş-başı @#101.081.724 · taban 0x10595fb2 · 42.737 bayt
    · statik crc 0x13668c46 (KESİN — öz-checksum yasası)
  - commit @#101.765.521 (KESİN — Y362 denklemi)
  - ZİNCİR 5. boşluk: b119 commit 101.042.230 + 39.494 = 101.081.724
Katmanlar:
  A) çapalar: v430u1 ↔ v429u1 olay günlükleri önek birebir + ham-iz
     örtüşmesi [101.0M, 101.15M] bandı (dördüncü ikili-katman çapası).
  B) Δ≠1 taraması.
  C) b120 testi: denklem + crc + zincir (5/5).
  D) b121 keşfi: b120 commit sonrası yürüyüş-başı → V431 öngörüsü.
  E) b120 yürüyüş gövdesi 16 talimat/bayt.
Çıktı: v430_1_b120_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v430u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
t0 = time.time()
SONUC = {}

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v430u1_son_yazma.json', 'v429u1_son_yazma.json'),
        ('okuma', 'v430u1_son_okuma.json', 'v429u1_son_okuma.json'),
        ('rdtsc', 'v430u1_rdtsc.json', 'v429u1_rdtsc.json'),
        ('keylog', 'v430u1_keylog.json', 'v429u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

# A2) ham iz örtüşmesi: v429u1 [101.0M, 101.15M] ∩ v430u1 [101.0M, ...]
ort_uyum = ort_toplam = 0
with gzip.open(f'{W}/v429u1_tamiz.txt.gz', 'rt') as f29, open(IZ) as f30:
    onceki = {}
    for line in f29:
        p = line.split()
        if len(p) >= 10 and 101_000_000 <= int(p[0]) < 101_150_000:
            onceki[int(p[0])] = line.rstrip('\n')
    for line in f30:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n in onceki:
                ort_toplam += 1
                if onceki[n] == line.rstrip('\n'):
                    ort_uyum += 1
print(f'A2) ham iz örtüşmesi [101.0M,101.15M]: {ort_uyum:,}/{ort_toplam:,} '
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

# ---- C) b120 testi ----
B120_BAS, B120_TABAN, B120_BOYUT = 101_081_724, 0x10595fb2, 42_737
B120_COMMIT, B120_CRC = 101_765_521, 0x13668c46
ZINCIR_GAP = 39_494
B119_COMMIT = 101_042_230
y120 = [y for y in yuruyus if abs(y[0] - B120_BAS) < 80_000
        and y[1] == B120_TABAN and y[2] == B120_BOYUT]
aday = [c for c in commitler if c[0] > B120_BAS]
if aday and y120:
    g_insn, g_crc = aday[0]
    denklem_fark = g_insn - (B120_BAS + 16 * B120_BOYUT + 5)
    zincir_fark = B120_BAS - (B119_COMMIT + ZINCIR_GAP)
    SONUC['b120_testi'] = {
        'ongoru': {'yuruyus_basi': B120_BAS, 'taban': hex(B120_TABAN),
                   'boyut': B120_BOYUT, 'commit_denklem': B120_COMMIT,
                   'crc': hex(B120_CRC)},
        'gercek': {'yuruyus_basi_iz': y120[0][0], 'commit_insn': g_insn,
                   'commit_crc': hex(g_crc)},
        'denklem_konum_farki': denklem_fark,
        'crc_fark': (g_crc - B120_CRC) & M32,
        'zincir_fark': zincir_fark,
        'yasa_120_120': g_crc == B120_CRC,
        'denklem_tam': denklem_fark == 0,
        'zincir_tam': zincir_fark == 0}
    print(f"C) b120: yürüyüş @#{y120[0][0]:,} · commit @#{g_insn:,} "
          f"(denklem {B120_COMMIT:,} → fark {denklem_fark:+d}) · "
          f"crc {g_crc:#010x} ↔ {B120_CRC:#010x} → "
          f"{'SIFIR FARK ✓ YASA 120/120' if g_crc == B120_CRC else 'FARK ✗'}"
          f" · denklem {'TAM ✓ 40/40' if denklem_fark == 0 else 'SAPMA ✗'}"
          f" · zincir {zincir_fark:+d} {'✓ 5/5' if zincir_fark == 0 else '✗'}")
else:
    print('C) b120 adayı yok:', len(y120), len(aday))
    SONUC['b120_testi'] = {'hata': 'aday yok', 'y120': len(y120),
                           'aday': len(aday)}

# ---- D) b121 keşfi ----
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
    b120_commit = aday[0][0]
    y121 = [y for y in yuruyus if y[0] > b120_commit]
    if y121:
        _, taban, boyut = y121[0]
        statik = crc_aile(oku(taban, boyut))
        zincir_ongoru = b120_commit + ZINCIR_GAP
        SONUC['b121_kesfi'] = {
            'yuruyus_basi_insn': y121[0][0], 'taban': hex(taban),
            'boyut': boyut, 'statik_crc': hex(statik),
            'commit_denklem': y121[0][0] + 16 * boyut + 5,
            'zincir_ongoru_bas': zincir_ongoru,
            'zincir_fark': y121[0][0] - zincir_ongoru,
            'not': 'V431 testi — üçlü öngörü (yasa + denklem + zincir 6. boşluk)'}
        print(f"D) b121 KEŞFİ: @#{y121[0][0]:,} taban {hex(taban)} boyut {boyut:,} · "
              f"statik crc {statik:#010x} · commit @#{y121[0][0] + 16*boyut + 5:,} · "
              f"zincir fark {y121[0][0]-zincir_ongoru:+d}")
    else:
        SONUC['b121_kesfi'] = {'not': 'bütçe içinde yürüyüş-başı yok'}
        print('D) b121 yürüyüş-başı yok')

# ---- E) b120 gövde ----
if aday and y120:
    g_insn = aday[0][0]
    govde_insn = g_insn - y120[0][0] - 5
    hiz = govde_insn / B120_BOYUT
    SONUC['b120_yuruyus_govdesi'] = {
        'govde_talimat': govde_insn, 'bayt': B120_BOYUT,
        'talimat_bayt': round(hiz, 4),
        '16_yakin': abs(hiz - 16.0) < 0.01}
    print(f"E) gövde: {govde_insn:,} talimat / {B120_BOYUT:,} bayt = "
          f"{hiz:.4f} talimat/bayt {'≈16 ✓' if abs(hiz-16)<0.01 else '✗'}")

SONUC['ozet'] = {
    'yasa': 'b1-b119: 119/119 (V429) · b120: ' +
            str(SONUC.get('b120_testi', {}).get('yasa_120_120')),
    'denklem': 'b84-b119: 39/39 (V429) · b120: ' +
               str(SONUC.get('b120_testi', {}).get('denklem_tam')),
    'zincir': 'b116→b120: 4/4 (V429) · b120→b121: ' +
              str(SONUC.get('b120_testi', {}).get('zincir_tam'))}
json.dump(SONUC, open(f'{W}/v430_1_b120_test.json', 'w'), indent=1)
print(f'\n→ v430_1_b120_test.json ({time.time()-t0:.0f} sn)')
