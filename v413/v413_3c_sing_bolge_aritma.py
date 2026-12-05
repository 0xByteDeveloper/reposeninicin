#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-3c (v2 — HIZLI): SING bölge listesi arıtma + s1 çapraz doğrulama.
Optimizasyon: uzunluk üst sınırı = süpürme süresi / 17 insn-per-bayt × 1.5 + 4096.
  (bölge 2/3/9'dan kanıtlanmış sabit oran — motor deterministik)
"""
import json
import struct
from collections import defaultdict

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
IMG_SON = BASE + 0x1000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))

def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None

MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)

def cek(dosya, insn_lo, insn_hi):
    olay = []
    for r in json.load(open(dosya)):
        if not (insn_lo <= r[0] <= insn_hi) or r[1] != '0x2f78ec':
            continue
        v = int(r[3], 16)
        if r[4] == '0x10b4988e':
            olay.append((r[0], 'C', v))
        elif r[4] == '0x10549235' and BASE <= v < IMG_SON:
            olay.append((r[0], 'T', v))
    return olay

olay = cek(f'{W}/v412s2_yaz_pencere.json', 0, 119_700_000) \
      + cek(f'{W}/v412s3_yaz_pencere.json', 119_700_000, 142_800_000)
olay.sort()
print(f'olay: {len(olay)} (T={sum(1 for _,t,_ in olay if t=="T")}, '
      f'C={sum(1 for _,t,_ in olay if t=="C")})')

ciftler = []
son_t = None
for t, tur, v in olay:
    if tur == 'T':
        son_t = (t, v)
    else:
        if son_t:
            ciftler.append((son_t[1], v, son_t[0], t))
print(f'C→T çifti: {len(ciftler)}')

def uzunluk_bul(taban, crc_beklenen, sure):
    maks = min(4_000_000, int(sure / 17 * 1.5) + 4096)
    off = va2off(taban)
    if off is None:
        return None, 0
    veri = D[off:off+maks]
    s = 0
    M = MASTER
    for i, b in enumerate(veri, 1):
        s = M[(s ^ b) & 0xFF] ^ (s >> 8)
        if (s ^ 0xFFFFFFFF) == crc_beklenen:
            return i, maks
    return None, maks

kanitli = []
toplam_tarama = 0
for tb, cr, ti, ci in ciftler:
    L, tarama = uzunluk_bul(tb, cr, ci - ti)
    toplam_tarama += tarama
    if L:
        kanitli.append({'taban': tb, 'uzunluk': L, 'crc': cr,
                        'insn_taban': ti, 'insn_crc': ci})
print(f'taranan bayt toplamı: {toplam_tarama:,} · CRC-kanıtlı: {len(kanitli)}')

# ---- s1 çapraz doğrulama ----
s1 = json.load(open(f'{W}/v412_3b_sing_bolge_listesi_kapi.json'))
uyum = sapma = yok = 0
sapma_detay = []
for b in s1:
    tb = int(b['bas'], 16)
    aday = [k for k in kanitli if k['taban'] == tb and k['insn_crc'] < 20_000_000]
    if not aday:
        yok += 1
        continue
    k = aday[0]
    if k['uzunluk'] == b['boyut']:
        uyum += 1
    else:
        sapma += 1
        sapma_detay.append((hex(tb), b['boyut'], k['uzunluk']))
print(f's1 çapraz: birebir {uyum} · sapma {sapma} · eşleşme-yok {yok} / {len(s1)}')
for x in sapma_detay[:6]:
    print('  SAPMA:', x)

# ---- benzersizleştirme ----
gore = defaultdict(list)
for k in kanitli:
    gore[k['taban']].append((k['uzunluk'], k['crc'], k['insn_crc']))
tekil = {}
for tb, ls in gore.items():
    tekil[tb] = max(ls, key=lambda x: x[0])   # en uzun süpürme
coklu = {tb: ls for tb, ls in gore.items() if len({l for l, _, _ in ls}) > 1}
print(f'\nbenezersiz taban: {len(tekil)} · farklı-uzunluklu-yineleme: {len(coklu)}')

araliklar = sorted((tb, tb + L[0]) for tb, L in tekil.items())
birlesim = 0
cs2, ce = None, None
for s, e in araliklar:
    if cs2 is None:
        cs2, ce = s, e
    elif s <= ce:
        ce = max(ce, e)
    else:
        birlesim += ce - cs2
        cs2, ce = s, e
if cs2 is not None:
    birlesim += ce - cs2
IMAJ = 7_280_640
print(f'BİRLEŞİM: {birlesim:,} B / runtime imaj {IMAJ:,} = %{100*birlesim/IMAJ:.2f}')

buyuk = sorted(tekil.items(), key=lambda x: -x[1][0])[:10]
print('en büyük 10:')
for tb, (L, cr, ci) in buyuk:
    print(f'  0x{tb:08x} × {L:,} B  crc=0x{cr:08x}  @#{ci:,}')

json.dump({'kanitli': [{'taban': hex(k["taban"]), 'uzunluk': k["uzunluk"],
                        'crc': hex(k["crc"]), 'insn_crc': k["insn_crc"]} for k in kanitli],
           'tekil': {hex(t): {'uzunluk': v[0], 'crc': hex(v[1]), 'insn_crc': v[2]}
                      for t, v in tekil.items()},
           'birlesim_bayt': birlesim, 'imaj': IMAJ},
          open(f'{W}/v413_3c_sing_bolge_aritilmis.json', 'w'), indent=1)
print('yazıldı: v413_3c_sing_bolge_aritilmis.json')
