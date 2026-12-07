#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-1b: b114 ÖNGÖRÜ TESTİ (v426u1 koşusu — bütçe 98,5M, iz #97,4M'den).
V425-1c öngörüsü:
  - b114 yürüyüş-başı @#97.453.754 · taban 0x106c8c73 · 42.469 bayt
  - statik crc 0x19547699 — KESİN (öz-checksum yasası, Y354/Y359)
  - commit konum bandı #98.133.258-#98.151.094 (16,0-16,42 hız oranı)
Kanıt katmanları:
  A) ÇAPALAR: v426u1 TAM günlükleri ↔ v425u1 önekleri (yazma 215.239 ·
     okuma 206.788 · rdtsc 30 · keylog 173.459) + motor sondası (V426-0a).
  B) İZ TARAMA: commit (0x106141e9→ECX), ffbc (0x105df782), yürüyüş-başı
     (0x10721d6d, ≥1.000 sessizlik) · Δ≠1 taraması (Y358).
  C) b113 DOĞRULAMA: commit @#97.414.260 crc 0x6db0cf02 (iz içinde).
  D) b114 TESTİ: crc sıfır-fark beklentisi (yasa 114/114) + konum bandı.
  E) b115 KEŞFİ: b114 commit sonrası yürüyüş-başı → taban/boyut → statik
     crc → V427 öngörüsü (yürüyüş-hızı yasası bandı).
Çıktı: v426_1b_b114_test.json
"""
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v426u1_tamiz.txt'
M32 = 0xFFFFFFFF
COMMIT_CRC_EIP = 0x106141e9
COMMIT_FFBC_EIP = 0x105df782
DONGU_A = 0x10721d6d
t0 = time.time()
SONUC = {}

# ---- A) çapalar ----
try:
    y26 = json.load(open(f'{W}/v426u1_son_yazma.json'))
    y25 = json.load(open(f'{W}/v425u1_son_yazma.json'))
    o26 = json.load(open(f'{W}/v426u1_son_okuma.json'))
    o25 = json.load(open(f'{W}/v425u1_son_okuma.json'))
    r26 = json.load(open(f'{W}/v426u1_rdtsc.json'))
    r25 = json.load(open(f'{W}/v425u1_rdtsc.json'))
    k26 = json.load(open(f'{W}/v426u1_keylog.json'))
    k25 = json.load(open(f'{W}/v425u1_keylog.json'))
    SONUC['capalar'] = {
        'yazma': {'yeni': len(y26), 'onceki': len(y25),
                  'birebir': y25 == y26[:len(y25)]},
        'okuma': {'yeni': len(o26), 'onceki': len(o25),
                  'birebir': o25 == o26[:len(o25)]},
        'rdtsc': {'yeni': len(r26), 'onceki': len(r25),
                  'birebir': r25 == r26[:len(r25)]},
        'keylog': {'yeni': len(k26), 'onceki': len(k25),
                   'birebir': k25 == k26[:len(k25)]}}
    print('A) çapalar:', json.dumps(
        {k: v['birebir'] for k, v in SONUC['capalar'].items()}))
except FileNotFoundError as e:
    print('A) çapa hatası:', e)
    SONUC['capalar'] = {'hata': str(e)}

# ---- B) iz tarama + Δ≠1 ----
commitler, ffbc, yuruyus = [], [], []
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
            elif son_eip == COMMIT_FFBC_EIP:
                ffbc.append(insn - 1)
            if eip == DONGU_A:
                if son_dongu_a is None or (insn - 1) - son_dongu_a > 1_000:
                    yuruyus.append((insn, int(p[2], 16), int(p[5], 16)))
                son_dongu_a = insn - 1
        son_eip = eip
SONUC['iz'] = {'satir': satir, 'delta_ne1': delta_ne1,
               'commit': len(commitler), 'ffbc': len(ffbc),
               'yuruyus_basi': len(yuruyus),
               'commit_listesi': commitler, 'ffbc_listesi': ffbc,
               'yuruyus_listesi': yuruyus}
print(f"B) iz: {satir:,} satır · Δ≠1: {delta_ne1} · {len(commitler)} commit · "
      f"{len(ffbc)} ffbc · {len(yuruyus)} yürüyüş-başı")

# ---- C) b113 doğrulama ----
b113_beklenen = (97_414_260, 0x6db0cf02)
b113_var = any(c[0] == b113_beklenen[0] and c[1] == b113_beklenen[1]
               for c in commitler)
SONUC['b113_dogrulama'] = {'beklenen': b113_beklenen, 'izde': b113_var}
print(f"C) b113 commit @#97.414.260 crc 0x6db0cf02 izde: {b113_var}")

# ---- D) b114 TESTİ ----
ongoru = json.load(open(f'{W}/v425_1c_sonuc.json'))['b114_ongoru']
b114_bas = ongoru['yuruyus_basi']          # 97.453.754
b114_taban = int(ongoru['taban'], 16)      # 0x106c8c73
b114_boyut = ongoru['boyut']               # 42.469
ong_crc = int(ongoru['statik_crc'], 16)    # 0x19547699
bant = ongoru['commit_bant_16.0_16.42']    # [98133258, 98151094]

y114 = [y for y in yuruyus if abs(y[0] - b114_bas) < 200_000
        and y[1] == b114_taban and y[2] == b114_boyut]
adaylar = [c for c in commitler if c[0] > b114_bas]
if adaylar and y114:
    g_insn, g_crc = adaylar[0]
    oran = (g_insn - y114[0][0]) / b114_boyut
    SONUC['b114_testi'] = {
        'ongoru': {'yuruyus_basi': b114_bas, 'taban': hex(b114_taban),
                   'boyut': b114_boyut, 'crc': hex(ong_crc),
                   'bant': bant},
        'gercek': {'yuruyus_basi_iz': y114[0][0], 'commit_insn': g_insn,
                   'commit_crc': hex(g_crc), 'yuruyus_orani': round(oran, 4)},
        'crc_fark': (g_crc - ong_crc) & M32,
        'crc_tam_isabet': g_crc == ong_crc,
        'konum_bantta': bant[0] <= g_insn <= bant[1],
        'konum_bant_farki': g_insn - bant[0],
        'hüküm': ('CRC TAM İSABET — yasa 114/114' if g_crc == ong_crc
                  else f'CRC FARK: {g_crc:#x} ↔ {ong_crc:#x}')}
    print(f"D) b114 TESTİ: öngörü crc {ong_crc:#010x} ↔ gerçek "
          f"@#{g_insn:,} crc {g_crc:#010x} → "
          f"{'SIFIR FARK ✓ (114/114)' if g_crc == ong_crc else 'FARK ✗'}")
    print(f"   konum: @#{g_insn:,} · bant [{bant[0]:,},{bant[1]:,}] → "
          f"{'BANT İÇİ' if bant[0] <= g_insn <= bant[1] else 'BANT DIŞI'}"
          f" · gerçek oran {oran:.3f}")
else:
    print('D) b114 adayı bulunamadı:', len(y114), len(adaylar))
    SONUC['b114_testi'] = {'hata': 'aday yok', 'y114': len(y114),
                           'aday': len(adaylar)}

# ---- E) b115 keşfi ----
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


if adaylar:
    b114_commit = adaylar[0][0]
    y115 = [y for y in yuruyus if y[0] > b114_commit]
    if y115:
        _, taban, boyut = y115[0]
        statik = crc_aile(oku(taban, boyut))
        # hız oranı: izdeki son 4 bölgenin gerçek oranları
        son4 = []
        cl = commitler
        for k in range(max(1, len(cl) - 4), len(cl)):
            onceki_c = cl[k - 1][0]
            ci = cl[k][0]
            ys = [y for y in yuruyus if onceki_c < y[0] <= ci]
            if ys:
                son4.append((ci - ys[0][0]) / ys[0][2])
        o_min = min(son4) if son4 else 16.0
        o_max = max(son4) if son4 else 16.42
        SONUC['b115_kesfi'] = {
            'yuruyus_basi_insn': y115[0][0], 'taban': hex(taban),
            'boyut': boyut, 'statik_crc': hex(statik),
            'commit_bant': [int(y115[0][0] + o_min * boyut),
                            int(y115[0][0] + o_max * boyut)],
            'hiz_orani_bandi': [round(o_min, 3), round(o_max, 3)],
            'not': 'V427 testi — crc kesin (yasa), konum bantlı (Y359)'}
        print(f"E) b115 KEŞFİ: yürüyüş-başı @#{y115[0][0]:,} taban {hex(taban)} "
              f"boyut {boyut:,} · statik crc {statik:#010x} · "
              f"commit bandı [#{int(y115[0][0] + o_min*boyut):,}, "
              f"#{int(y115[0][0] + o_max*boyut):,}]")
    else:
        print('E) b115 yürüyüş-başı pencerede yok (bütçe erken bitti)')
        SONUC['b115_kesfi'] = {'not': 'yürüyüş-başı yok'}

# yasa uzantısı
SONUC['oz_checksum_yasasi'] = {
    'b1_b113': '113/113 (V425, Y354+Y359)',
    'b114': SONUC.get('b114_testi', {}).get('crc_tam_isabet'),
    'b115_ongorusu': SONUC.get('b115_kesfi', {}).get('statik_crc')}

json.dump(SONUC, open(f'{W}/v426_1b_b114_test.json', 'w'), indent=1)
print(f'→ v426_1b_b114_test.json ({time.time()-t0:.0f} sn)')
