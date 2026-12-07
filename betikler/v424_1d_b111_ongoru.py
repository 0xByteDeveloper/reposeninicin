#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V424-1d: b111 ÖNGÖRÜSÜ — sonraki ufuk için test edilebilir tahmin.
V424-1b keşfi: b110 commit @#96.582.275 sonrası bir yürüyüş-başı daha var:
@#96.621.769 taban 0x10ba5fb5 boyut 44.553 (b111) — bütçe 97.1M bunu
kesmeden bitirdi. Yürüyüş hızı yasası (~16 talimat/bayt, b107-b110
kanıtından) ile commit konumu + statik crc ÖNGÖRÜSÜ üretilir; V425
testi için kayıt.
Girdi: v424_1b_zemin_testi.json (yürüyüş listesi) + UNPACKED imaj.
Çıktı: v424_1d_b111_ongoru.json
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()
d = json.load(open(f'{W}/v424_1b_zemin_testi.json'))
yuruyus = [tuple(y) for y in d['iz']['yuruyus_listesi']]
commitler = [tuple(c) for c in d['iz']['commit_listesi']]

# b111 = son yürüyüş-başı (b110 commit #96.582.275 sonrası)
b110 = commitler[-1][0]
aday = [y for y in yuruyus if y[0] > b110]
y111 = aday[-1]
pos, taban, boyut = y111

# yürüyüş hızı yasası: son 4 bölgeden (b107-b110) talimat/bayt oranı
oranlar = []
for k in range(len(commitler) - 4, len(commitler)):
    onceki = commitler[k - 1][0]
    ci = commitler[k][0]
    # bu bölgenin yürüyüşü: önceki commit ile commit arasındaki son walk-start
    ys = [y for y in yuruyus if onceki < y[0] <= ci]
    if ys:
        yur_bas = ys[0][0]
        oranlar.append((ci - yur_bas) / ys[0][2])
oran = sum(oranlar) / len(oranlar)

# statik crc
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


statik = crc_aile(oku(taban, boyut))
tahmin_insn = int(pos + oran * boyut)

SONUC = {
    'b111': {'yuruyus_basi_insn': pos, 'taban': hex(taban), 'boyut': boyut,
             'statik_crc': hex(statik),
             'ongoru_commit_insn': tahmin_insn,
             'ongoru_crc': hex(statik),
             'yorum': 'öz-checksum yasası (b1-b110: 110/110) uygulanırsa '
                       'b111 commit crc = statik crc'},
    'yuruyus_hizi': {'talimat_per_bayt': round(oran, 3),
                     'b107_b110_oranlari': [round(o, 3) for o in oranlar],
                     'b111_tahmin_insn': tahmin_insn,
                     'not': 'bütçe 97.100.000 — b111 commit tahmini ~%s '
                            '(bütçe ~%s talimat kısa kaldı)'
                            % (f'{tahmin_insn:,}',
                               f'{tahmin_insn - 97_100_000:,}')},
    'test': 'V425: ≥%d bütçeli koşuda b111 commit konumu ve crc öngörüyle '
            'karşılaştırılır (sıfır fark beklenir)' % (tahmin_insn + 100_000),
}
print(json.dumps(SONUC, ensure_ascii=False, indent=1))
json.dump(SONUC, open(f'{W}/v424_1d_b111_ongoru.json', 'w'), indent=1)
print(f"→ v424_1d_b111_ongoru.json ({time.time()-t0:.1f} sn)")
