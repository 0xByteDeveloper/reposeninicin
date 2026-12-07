#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-1e: b116 ÖRNEK-DIŞI TESTİ — +5 TAM KONUM DENKLEMİ (Y362).
v426u2 koşusu (bütçe 99,6M, iz #98,2M'den). Öngörü (V426-1b'den, denklem):
  - b116 yürüyüş-başı @#98.216.704 · taban 0x10b9262f · 80.268 bayt
  - commit @#99.500.997 (KESEN — bant yok) · crc 0x2b4aa0bb (statik, yasa)
Katmanlar:
  A) çapalar v426u1 öneklerine (yazma/okuma/rdtsc/keylog) — ardışık koşu
     determinizmi (v426u2, 98,5M'den 99,6M'ya uzatma).
  B) Δ≠1 taraması (Y358).
  C) b116 testi: konum Denklem farkı (beklenen 0) + crc farkı (beklenen 0)
     → yasa 116/116 + denklem 36/36.
  D) b117 keşfi: b116 commit sonrası yürüyüş-başı → V428 öngörüsü.
Çıktı: v426_1e_b116_test.json
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v426u2_tamiz.txt'
M32 = 0xFFFFFFFF
COMMIT_CRC_EIP = 0x106141e9
DONGU_A = 0x10721d6d
t0 = time.time()
SONUC = {}

# ---- A) çapalar: v426u2 ↔ v426u1 önekleri ----
try:
    capalar = {}
    for ad, yeni_d, eski_d in (
            ('yazma', 'v426u2_son_yazma.json', 'v426u1_son_yazma.json'),
            ('okuma', 'v426u2_son_okuma.json', 'v426u1_son_okuma.json'),
            ('rdtsc', 'v426u2_rdtsc.json', 'v426u1_rdtsc.json'),
            ('keylog', 'v426u2_keylog.json', 'v426u1_keylog.json')):
        yeni = json.load(open(f'{W}/{yeni_d}'))
        eski = json.load(open(f'{W}/{eski_d}'))
        capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                       'birebir': eski == yeni[:len(eski)]}
    SONUC['capalar'] = capalar
    print('A) çapalar:', json.dumps({k: v['birebir'] for k, v in capalar.items()}))
except FileNotFoundError as e:
    print('A) hata:', e)
    SONUC['capalar'] = {'hata': str(e)}

# ---- B) tarama ----
commitler, yuruyus = [], []
son_dongu_a = None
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
            if son_eip == COMMIT_CRC_EIP:
                commitler.append((insn - 1, int(p[4], 16)))
            if eip == DONGU_A:
                if son_dongu_a is None or (insn - 1) - son_dongu_a > 1_000:
                    yuruyus.append((insn, int(p[2], 16), int(p[5], 16)))
                son_dongu_a = insn - 1
        son_eip = eip
print(f"B) iz: {satir:,} satır · Δ≠1: {delta_ne1} · {len(commitler)} commit · "
      f"{len(yuruyus)} yürüyüş-başı")
SONUC['iz'] = {'satir': satir, 'delta_ne1': delta_ne1,
               'commit_listesi': commitler, 'yuruyus_listesi': yuruyus}

# ---- C) b116 testi ----
B116_BAS, B116_TABAN, B116_BOYUT = 98_216_704, 0x10b9262f, 80_268
B116_COMMIT, B116_CRC = 99_500_997, 0x2b4aa0bb
y116 = [y for y in yuruyus if abs(y[0] - B116_BAS) < 200_000
        and y[1] == B116_TABAN and y[2] == B116_BOYUT]
aday = [c for c in commitler if c[0] > B116_BAS]
if aday and y116:
    g_insn, g_crc = aday[0]
    denklem_fark = g_insn - (y116[0][0] + 16 * B116_BOYUT + 5)
    SONUC['b116_testi'] = {
        'ongoru': {'yuruyus_basi': B116_BAS, 'taban': hex(B116_TABAN),
                   'boyut': B116_BOYUT, 'commit_denklem': B116_COMMIT,
                   'crc': hex(B116_CRC)},
        'gercek': {'yuruyus_basi_iz': y116[0][0], 'commit_insn': g_insn,
                   'commit_crc': hex(g_crc)},
        'denklem_konum_farki': denklem_fark,
        'crc_fark': (g_crc - B116_CRC) & M32,
        'yasa_116_116': g_crc == B116_CRC,
        'denklem_tam': denklem_fark == 0}
    print(f"C) b116 TESTİ: commit @#{g_insn:,} (denklem {B116_COMMIT:,} → "
          f"fark {denklem_fark:+d}) · crc {g_crc:#010x} ↔ {B116_CRC:#010x} → "
          f"{'SIFIR FARK ✓ YASA 116/116' if g_crc == B116_CRC else 'FARK ✗'}"
          f" · denklem {'TAM ✓' if denklem_fark == 0 else 'SAPMA ✗'}")
else:
    print('C) b116 adayı yok:', len(y116), len(aday))
    SONUC['b116_testi'] = {'hata': 'aday yok'}

# ---- D) b117 keşfi ----
D = open('/home/z/my-project/work/binaries/'
         'metin2-mobware-v3.UNPACKED.dll', 'rb').read()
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
    b116_commit = aday[0][0]
    y117 = [y for y in yuruyus if y[0] > b116_commit]
    if y117:
        _, taban, boyut = y117[0]
        statik = crc_aile(oku(taban, boyut))
        SONUC['b117_kesfi'] = {
            'yuruyus_basi_insn': y117[0][0], 'taban': hex(taban),
            'boyut': boyut, 'statik_crc': hex(statik),
            'commit_denklem': y117[0][0] + 16 * boyut + 5,
            'not': 'V428 testi — crc kesin (yasa) + konum KESİN (denklem Y362)'}
        print(f"D) b117 KEŞFİ: @#{y117[0][0]:,} taban {hex(taban)} boyut "
              f"{boyut:,} · statik crc {statik:#010x} · commit "
              f"@#{y117[0][0] + 16*boyut + 5:,} (denklem)")
    else:
        SONUC['b117_kesfi'] = {'not': 'bütçe içinde yürüyüş-başı yok'}
        print('D) b117 yürüyüş-başı yok (bütçe erken bitti)')

SONUC['oz_checksum_yasasi'] = {
    'b1_b115': '115/115 (V426-1b)',
    'b116': SONUC.get('b116_testi', {}).get('yasa_116_116'),
    'konum_denklemi': {'kural': 'commit = yürüyüş-başı + 16×boyut + 5',
                       'b116_fark': SONUC.get('b116_testi', {})
                       .get('denklem_konum_farki')}}

json.dump(SONUC, open(f'{W}/v426_1e_b116_test.json', 'w'), indent=1)
print(f'→ v426_1e_b116_test.json ({time.time()-t0:.0f} sn)')
