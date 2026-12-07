#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-1: b117 ÖNGÖRÜ TESTİ — İLK KEZ ÇİFT EKSEN KESİN (denklem + yasa).
v427u1 koşusu (bütçe 100,4M, iz #99,5M'den — ~900K satır).
Öngörü (V426-1e keşfi):
  - b117 yürüyüş-başı @#99.540.491 (v426u2'de görüldü) · taban 0x1061a31c
    · 44.255 bayt · statik crc 0xc47251fc (KESİN — öz-checksum yasası)
  - commit @#100.248.576 (KESİN — Y362 denklemi: baş + 16×boyut + 5)
Katmanlar:
  A) çapalar: v427u1 ↔ v426u2 önekleri (yazma/okuma/rdtsc/keylog) — ardışık
     koşu determinizmi (99,6M → 100,4M uzatma).
  B) Δ≠1 taraması (Y358) — iz bütünlüğü.
  C) b117 testi: denklem konum farkı (beklenen 0) + crc farkı (beklenen 0)
     → yasa 117/117 + denklem 37/37.
  D) b118 keşfi: b117 commit sonrası yürüyüş-başı → V428 öngörüsü
     (denklem + statik crc — iki eksen kesin).
Çıktı: v427_1_b117_test.json
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v427u1_tamiz.txt'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
t0 = time.time()
SONUC = {}

# ---- A) çapalar ----
capalar = {}
for ad, yeni_d, eski_d in (
        ('yazma', 'v427u1_son_yazma.json', 'v426u2_son_yazma.json'),
        ('okuma', 'v427u1_son_okuma.json', 'v426u2_son_okuma.json'),
        ('rdtsc', 'v427u1_rdtsc.json', 'v426u2_rdtsc.json'),
        ('keylog', 'v427u1_keylog.json', 'v426u2_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
SONUC['capalar'] = capalar
print('A) çapalar:', json.dumps({k: v['birebir'] for k, v in capalar.items()}),
      f'({time.time()-t0:.0f} sn)')

# ---- B) tarama: commitler + yürüyüş-başları + Δ≠1 ----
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
            # commit yakalama: 0x106141e9'dan gelen satır — sonraki satırın ECX'i değer
            if son_eip == 0x106141e9:
                commitler.append((insn - 1, int(p[4], 16)))
        son_eip = eip
print(f"B) iz: {satir:,} satır · Δ≠1: {delta_ne1} · {len(commitler)} commit · "
      f"{len(yuruyus)} yürüyüş-başı ({time.time()-t0:.0f} sn)")
SONUC['iz'] = {'satir': satir, 'delta_ne1': delta_ne1,
               'commitler': commitler, 'yuruyusler': yuruyus}

# ---- C) b117 testi ----
B117_BAS, B117_TABAN, B117_BOYUT = 99_540_491, 0x1061a31c, 44_255
B117_COMMIT, B117_CRC = 100_248_576, 0xc47251fc
y117 = [y for y in yuruyus if abs(y[0] - B117_BAS) < 50_000
        and y[1] == B117_TABAN and y[2] == B117_BOYUT]
aday = [c for c in commitler if c[0] > B117_BAS]
if aday and y117:
    g_insn, g_crc = aday[0]
    denklem_fark = g_insn - (B117_BAS + 16 * B117_BOYUT + 5)
    SONUC['b117_testi'] = {
        'ongoru': {'yuruyus_basi': B117_BAS, 'taban': hex(B117_TABAN),
                   'boyut': B117_BOYUT, 'commit_denklem': B117_COMMIT,
                   'crc': hex(B117_CRC)},
        'gercek': {'yuruyus_basi_iz': y117[0][0], 'commit_insn': g_insn,
                   'commit_crc': hex(g_crc)},
        'denklem_konum_farki': denklem_fark,
        'crc_fark': (g_crc - B117_CRC) & M32,
        'yasa_117_117': g_crc == B117_CRC,
        'denklem_tam': denklem_fark == 0}
    print(f"C) b117: commit @#{g_insn:,} (denklem {B117_COMMIT:,} → fark "
          f"{denklem_fark:+d}) · crc {g_crc:#010x} ↔ {B117_CRC:#010x} → "
          f"{'SIFIR FARK ✓ YASA 117/117' if g_crc == B117_CRC else 'FARK ✗'}"
          f" · denklem {'TAM ✓ 37/37' if denklem_fark == 0 else 'SAPMA ✗'}")
else:
    print('C) b117 adayı yok:', len(y117), len(aday))
    SONUC['b117_testi'] = {'hata': 'aday yok', 'y117': len(y117), 'aday': len(aday)}

# ---- D) b118 keşfi ----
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
    b117_commit = aday[0][0]
    y118 = [y for y in yuruyus if y[0] > b117_commit]
    if y118:
        _, taban, boyut = y118[0]
        statik = crc_aile(oku(taban, boyut))
        SONUC['b118_kesfi'] = {
            'yuruyus_basi_insn': y118[0][0], 'taban': hex(taban), 'boyut': boyut,
            'statik_crc': hex(statik),
            'commit_denklem': y118[0][0] + 16 * boyut + 5,
            'not': 'V428 testi — crc kesin (yasa) + konum KESİN (denklem Y362)'}
        print(f"D) b118 KEŞFİ: @#{y118[0][0]:,} taban {hex(taban)} boyut {boyut:,} · "
              f"statik crc {statik:#010x} · commit @#{y118[0][0] + 16*boyut + 5:,}")
    else:
        SONUC['b118_kesfi'] = {'not': 'bütçe içinde yürüyüş-başı yok'}
        print('D) b118 yürüyüş-başı yok')

SONUC['ozet'] = {
    'yasa': f"b1-b116: 116/116 (V426) · b117: "
            f"{SONUC.get('b117_testi', {}).get('yasa_117_117')}",
    'denklem': f"b84-b116: 36/36 (V426) · b117: "
               f"{SONUC.get('b117_testi', {}).get('denklem_tam')}"}

json.dump(SONUC, open(f'{W}/v427_1_b117_test.json', 'w'), indent=1)
print(f'→ v427_1_b117_test.json ({time.time()-t0:.0f} sn)')
