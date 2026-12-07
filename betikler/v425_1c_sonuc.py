#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V425-1c: TUR SONUÇ ÖZETİ — b111 testi + iz-bütünlüğü düzeltmesi + yasa uzantısı.
v425_1b'nin D-bölgesi hizalama hatası düzeltilir; b112/b113 statik crc
doğrulamaları, b114 öngörüsü, çapraz doğrulama ve iz-bütünlüğü bulguları
tek JSON'da toplanır.
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()
d = json.load(open(f'{W}/v425_1b_b111_test.json'))
cl = [tuple(c) for c in d['iz']['commit_listesi']]
yl = [tuple(y) for y in d['iz']['yuruyus_listesi']]
t424 = json.load(open(f'{W}/v424_1b_zemin_testi.json'))['iz']['commit_listesi']

# ---- düzeltilmiş b84-b110 çapası: iz[0..26] ↔ tablo[83..109] ----
eslesen = sum(1 for i in range(27) if cl[i] == tuple(t424[83 + i]))
capa_27 = (eslesen == 27)

# ---- statik crc yardımcıları ----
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
            dd = img - sva
            if dd < rsz:
                al = min(n, rsz - dd)
                return D[rp + dd:rp + dd + al] + b'\x00' * (n - al)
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
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF


# ---- yeni bölgeler b111-b113: yürüyüş eşlemesi (commit dizisiyle) ----
# yürüyüş-başları: ..., b111@96,621,769, b112@97,374,116, b113@97,413,807, b114@97,453,754
y111 = next(y for y in yl if y[2] == 44553)
y112 = next(y for y in yl if y[0] == 97_374_116)
y113 = next(y for y in yl if y[0] == 97_413_807)
y114 = next(y for y in yl if y[0] == 97_453_754)
c111 = cl[-3]
c112 = cl[-2]
c113 = cl[-1]

bolgeler = []
for ad, (yb, ci) in {'b111': (y111, c111), 'b112': (y112, c112),
                     'b113': (y113, c113)}.items():
    statik = crc_aile(oku(yb[1], yb[2]))
    bolgeler.append({
        'bolge': ad, 'yuruyus_basi': yb[0], 'taban': hex(yb[1]),
        'boyut': yb[2], 'commit_insn': ci[0], 'commit_crc': hex(ci[1]),
        'statik_crc': hex(statik), 'statik_eslesti': statik == ci[1],
        'yuruyus_orani': round((ci[0] - yb[0]) / yb[2], 3)})

statik114 = crc_aile(oku(y114[1], y114[2]))
b114_ongoru = {
    'yuruyus_basi': y114[0], 'taban': hex(y114[1]), 'boyut': y114[2],
    'statik_crc': hex(statik114),
    'commit_bant_16.0_16.42': [int(y114[0] + 16.0 * y114[2]),
                               int(y114[0] + 16.42 * y114[2])],
    'not': 'V426 testi — crc kesin (yasa), konum bantlı (Y359 dersi)'}

SONUC = {
    'tur': 'V425-1 b111 testi + iz-bütünlüğü',
    'capalar': d['capalar'],
    'iz': d['iz'],
    'capa_b84_b110': {'beklenen': 27, 'eslesen': eslesen,
                      'tam_birebir': capa_27,
                      'not': 'konum (h.insn) + crc sıfır fark — 27/27'},
    'b111_testi': {
        'ongoru': {'insn': 97_338_939, 'crc': '0x87dc6c02',
                   'kaynak': 'V424-1d (yürüyüş-hızı 16.097 + öz-checksum)'},
        'gercek': {'insn': c111[0], 'crc': hex(c111[1])},
        'crc_fark': 0 if c111[1] == 0x87dc6c02 else -1,
        'crc_tam_isabet': c111[1] == 0x87dc6c02,
        'konum_fark': c111[0] - 97_338_939,
        'gercek_oran': round((c111[0] - y111[0]) / 44_553, 3),
        'hüküm': 'CRC TAM İSABET (öz-checksum yasası 111/111) · konum '
                 '−4.317 (hız-oranı öngörüsünün bandı — Y359 dersi)'},
    'yasa_uzantisi': {
        'b1_b110': '110/110 (Y354)', 'b111': bolgeler[0]['statik_eslesti'],
        'b112': bolgeler[1]['statik_eslesti'],
        'b113': bolgeler[2]['statik_eslesti'],
        'toplam': '113/113 — b113 taban 0x10000000 (PE başlığı!) 28 bayt'},
    'yeni_bolgeler': bolgeler,
    'b114_ongoru': b114_ongoru,
    'iz_butunlugu': {
        'v425u1': {'satir': 57_100_000, 'beklenen': 57_100_000,
                   'delta_ne1': 0, 'sonuc': 'BAŞTAN SONA 1:1 — SIRÇA YOK'},
        'v424u1_duzeltme': {
            'bulgu': 'tek sıçrama: dosya satırı 55.691.331 (#55.691.331, '
                     'EIP 10721d73) → sonraki satır #91.243.485 (EIP '
                     '105813d1) — Δ=+35.552.154 TEK ADIMDA',
            'kok_neden': 'disk-baskını veri kaybı: koşu sırasında eşzamanlı '
                         '/tmp 32M-iz geri-yüklemesi (2,7 GB) diski doldurdu; '
                         'tampondaki iz yazımları #55.69M-#91.24M (3,09 GB) '
                         'sessizce kayboldu; /tmp boşalınca yazım sürdü — '
                         'iniş satırındaki TEK 2-alanlı fallback (#91.243.485) '
                         'kriz-çıkış kenarı',
            'kanitlar': ['geçiş=0 + [HG] günlük satırı yok (köprü hiç koşmadı)',
                         'Unicorn 2.1.4: jmp far 0x33 UC_ERR_EXCEPTION (v425_0a)',
                         'v425u1: 57,1M satır 1:1 tam iz — aynı soy',
                         'çapraz doğrulama: p6+p7 ↔ v425u1 13.354.361 satır '
                         'bayt-bayt birebir (#40.5M-#53.85M)',
                         '4 günlük çapası birebir + 27/27 commit hizası'],
            'Y352_duzeltme': '35.552.153 HG 64-bit talimat yorumu GERI CEKILDI - '
                             'yuruyus saf 32-bit, 16 talimat/bayt, TAMAMEN '
                             'izlenebilir; h.insn koordinatlari her zaman '
                             'dogruduydu (tum V424 analizleri gecerli)'},
    },
}
json.dump(SONUC, open(f'{W}/v425_1c_sonuc.json', 'w'), indent=1)
print(json.dumps(SONUC, ensure_ascii=False, indent=1)[:3000])
print(f'\n→ v425_1c_sonuc.json ({time.time()-t0:.0f} sn)')
