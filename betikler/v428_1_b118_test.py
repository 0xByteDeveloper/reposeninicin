#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V428-1: b118 ÖNGÖRÜ TESTİ — ikinci çift-eksen-kesin (denklem + yasa).
v428u1 koşusu (bütçe 100,6M, iz #100,2M'den — ~400K satır).
Öngörü (V427-1D keşfi):
  - b118 yürüyüş-başı @#100.288.070 · taban 0x107763e3 · 13.626 bayt
    · statik crc 0x66daaff7 (KESİN — öz-checksum yasası)
  - commit @#100.506.091 (KESİN — Y362 denklemi: baş + 16×boyut + 5)
Katmanlar:
  A) çapalar: v428u1 ↔ v427u1 olay günlükleri (yazma/okuma/rdtsc/keylog)
     önek birebir + İLK KEZ ham-iz örtüşmesi (100,2M-100,4M satır-satır).
  B) Δ≠1 taraması (Y358) — iz bütünlüğü.
  C) b118 testi: denklem konum farkı (beklenen 0) + crc farkı (beklenen 0)
     → yasa 118/118 + denklem 38/38.
  D) b119 keşfi: b118 commit sonrası yürüyüş-başı → V429 öngörüsü.
  E) b118 yürüyüş gövdesi: (commit - baş - 5) / boyut ≈ 16 talimat/bayt.
Çıktı: v428_1_b118_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v428u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
t0 = time.time()
SONUC = {}

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v428u1_son_yazma.json', 'v427u1_son_yazma.json'),
        ('okuma', 'v428u1_son_okuma.json', 'v427u1_son_okuma.json'),
        ('rdtsc', 'v428u1_rdtsc.json', 'v427u1_rdtsc.json'),
        ('keylog', 'v428u1_keylog.json', 'v427u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

# A2) ham iz örtüşmesi: v427u1 izi 99,5M'den → v428u1 100,2M'den
# örtüşme bandı: insn ∈ [100.200.000, v427u1 sonu]
ort_uyum = ort_toplam = None
with gzip.open(f'{W}/v427u1_tamiz.txt.gz', 'rt') as f27, open(IZ) as f28:
    # v427u1'den 100,2M sonrasını topla (bellek: ~200K satır)
    onceki = {}
    for line in f27:
        p = line.split()
        if len(p) >= 2 and int(p[0]) >= 100_200_000:
            onceki[int(p[0])] = line.rstrip('\n')
    ort_uyum = ort_toplam = 0
    for line in f28:
        p = line.split()
        if len(p) >= 2:
            n = int(p[0])
            if n in onceki:
                ort_toplam += 1
                if onceki[n] == line.rstrip('\n'):
                    ort_uyum += 1
print(f'A2) ham iz örtüşmesi: {ort_uyum:,}/{ort_toplam:,} satır birebir '
      f'({time.time()-t0:.0f} sn)')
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

# ---- C) b118 testi ----
B118_BAS, B118_TABAN, B118_BOYUT = 100_288_070, 0x107763e3, 13_626
B118_COMMIT, B118_CRC = 100_506_091, 0x66daaff7
y118 = [y for y in yuruyus if abs(y[0] - B118_BAS) < 50_000
        and y[1] == B118_TABAN and y[2] == B118_BOYUT]
aday = [c for c in commitler if c[0] > B118_BAS]
if aday and y118:
    g_insn, g_crc = aday[0]
    denklem_fark = g_insn - (B118_BAS + 16 * B118_BOYUT + 5)
    SONUC['b118_testi'] = {
        'ongoru': {'yuruyus_basi': B118_BAS, 'taban': hex(B118_TABAN),
                   'boyut': B118_BOYUT, 'commit_denklem': B118_COMMIT,
                   'crc': hex(B118_CRC)},
        'gercek': {'yuruyus_basi_iz': y118[0][0], 'commit_insn': g_insn,
                   'commit_crc': hex(g_crc)},
        'denklem_konum_farki': denklem_fark,
        'crc_fark': (g_crc - B118_CRC) & M32,
        'yasa_118_118': g_crc == B118_CRC,
        'denklem_tam': denklem_fark == 0}
    print(f"C) b118: yürüyüş @#{y118[0][0]:,} · commit @#{g_insn:,} "
          f"(denklem {B118_COMMIT:,} → fark {denklem_fark:+d}) · "
          f"crc {g_crc:#010x} ↔ {B118_CRC:#010x} → "
          f"{'SIFIR FARK ✓ YASA 118/118' if g_crc == B118_CRC else 'FARK ✗'}"
          f" · denklem {'TAM ✓ 38/38' if denklem_fark == 0 else 'SAPMA ✗'}")
else:
    print('C) b118 adayı yok:', len(y118), len(aday))
    SONUC['b118_testi'] = {'hata': 'aday yok', 'y118': len(y118), 'aday': len(aday)}

# ---- D) b119 keşfi ----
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
    b118_commit = aday[0][0]
    y119 = [y for y in yuruyus if y[0] > b118_commit]
    if y119:
        _, taban, boyut = y119[0]
        statik = crc_aile(oku(taban, boyut))
        SONUC['b119_kesfi'] = {
            'yuruyus_basi_insn': y119[0][0], 'taban': hex(taban), 'boyut': boyut,
            'statik_crc': hex(statik),
            'commit_denklem': y119[0][0] + 16 * boyut + 5,
            'not': 'V429 testi — crc kesin (yasa) + konum KESİN (denklem Y362)'}
        print(f"D) b119 KEŞFİ: @#{y119[0][0]:,} taban {hex(taban)} boyut {boyut:,} · "
              f"statik crc {statik:#010x} · commit @#{y119[0][0] + 16*boyut + 5:,}")
    else:
        SONUC['b119_kesfi'] = {'not': 'bütçe içinde yürüyüş-başı yok'}
        print('D) b119 yürüyüş-başı yok')

# ---- E) b118 yürüyüş gövdesi hızı ----
if aday and y118:
    g_insn = aday[0][0]
    govde_insn = g_insn - y118[0][0] - 5
    hiz = govde_insn / B118_BOYUT
    SONUC['b118_yuruyus_govdesi'] = {
        'govde_talimat': govde_insn, 'bayt': B118_BOYUT,
        'talimat_bayt': round(hiz, 4),
        '16_yakin': abs(hiz - 16.0) < 0.01}
    print(f"E) gövde: {govde_insn:,} talimat / {B118_BOYUT:,} bayt = "
          f"{hiz:.4f} talimat/bayt {'≈16 ✓' if abs(hiz-16)<0.01 else '✗'}")

SONUC['ozet'] = {
    'yasa': f"b1-b117: 117/117 (V427) · b118: "
            f"{SONUC.get('b118_testi', {}).get('yasa_118_118')}",
    'denklem': f"b84-b117: 37/37 (V427) · b118: "
               f"{SONUC.get('b118_testi', {}).get('denklem_tam')}"}

json.dump(SONUC, open(f'{W}/v428_1_b118_test.json', 'w'), indent=1)
print(f'→ v428_1_b118_test.json ({time.time()-t0:.0f} sn)')
