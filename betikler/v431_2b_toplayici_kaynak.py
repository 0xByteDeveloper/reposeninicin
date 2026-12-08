#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-2b: ECX_pre TOPLAYICI KAYNAK AVI — üretim zincirindeki add
sabitleri nereden geliyor?
Adaylar: (a) başka yazmaçta o an var (add reg) · (b) baytkod 0x106f141c
bölgesine gömülü ( bellek) · (c) işleyici kodunda anlık (sabit — GAP'lar
arasında değişmemeli).
Yöntem: zincirdeki her add satırında TÜM yazmaçları dök → toplayıcı
değerini başka yazmaçta ara · bulunamazsa UNPACKED dll'de 0x106f141c
çevresinde little-endian ara · işleyici EIP'sinde byte-imitation ara.
Çıktı: v431_2b_toplayici_kaynak.json
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
IZ = f'{W}/v431u1_tamiz.txt'
BAS, SON = 101_765_521, 101_805_015
REG = ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'ESP', 'EBP']
t0 = time.time()

band = []
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n < BAS:
                continue
            if n > SON:
                break
            band.append((n, int(p[1], 16),
                         [int(p[k], 16) for k in range(2, 10)]))

# zincir (v431_2 çıktısından): (insn, eip, girdi, cikti, toplayıcı)
ZINCIR = [
    (101_796_074, 0x106a0e6c, 0x0600962a, 0xf9ff69d5, 'not'),
    (101_796_069, 0x106a0e62, 0xfffaec0a, 0x0600962a, 0x0605aa20),
    (101_796_062, 0x1055c366, 0xfff5d815, 0xfffaec0a, 0x000513f5),
    (101_796_061, 0x1055c364, 0x000a27ea, 0xfff5d815, 'not'),
    (101_796_060, 0x1055c362, 0x000a27e9, 0x000a27ea, 'inc'),
    (101_796_058, 0x1073c2e4, 0x800513f4, 0x000a27e9, 0x800513f5),
    (101_796_055, 0x1073c2e0, 0x3c39e7fe, 0x800513f4, 0x43cb2bf6),
    (101_796_053, 0x105ed51a, 0x4c996111, 0x3c39e7fe, 0xefa086ed),
    (101_796_051, 0x105ed512, 0xfff079ff, 0x4c996111, 0x4ca8e712),
    (101_796_047, 0x105ed509, 0xfff079ea, 0xfff079ff, 0x15),
]

# UNPACKED dll okuma
D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
         'rb').read()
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


idx = {n: i for i, (n, _, _) in enumerate(band)}
SONUC = []
print('TOPLAYICI KAYNAK ANALİZİ (zincirdeki her add satırı):')
for insn, eip, girdi, cikti, top in ZINCIR:
    if not isinstance(top, int):
        continue
    i = idx.get(insn)
    if i is None:
        continue
    r = band[i][2]
    # (a) başka yazmaçta var mı?
    yazmac_kaynak = [REG[k] for k in range(8) if k != 2 and r[k] == top]
    # satırdaki TÜM yazmaçlar (tanıklık)
    tanik = {REG[k]: hex(r[k]) for k in range(8)}
    # (b) baytkod bölgesinde gömülü mü? 0x106f141c ± 4KB
    hedef_bayt = struct.pack('<I', top)
    bolge = oku(0x106f141c - 0x1000, 0x2000)
    ofsetler = []
    bas = 0
    while True:
        j = bolge.find(hedef_bayt, bas)
        if j < 0:
            break
        ofsetler.append(hex(0x106f141c - 0x1000 + j))
        bas = j + 1
    # (c) işleyici kodunda anlık mı? — eip çevresinde 4KB ara
    kod_cevre = oku(eip - 0x800, 0x1000)
    kod_ofsetler = []
    bas = 0
    while True:
        j = kod_cevre.find(hedef_bayt, bas)
        if j < 0:
            break
        kod_ofsetler.append(hex(eip - 0x800 + j))
        bas = j + 1
    kayit = {'insn': insn, 'eip': hex(eip), 'toplayici': hex(top),
             'yazmac_kaynak': yazmac_kaynak, 'tanik_yazmaclar': tanik,
             'baytkod_bolgesi_ofset': ofsetler,
             'isleyici_kodunda': kod_ofsetler}
    SONUC.append(kayit)
    print(f"  @#{insn:,} {hex(eip)}: +{top:#010x} · yazmaç: "
          f"{yazmac_kaynak or 'YOK'} · baytkod bölgesi: "
          f"{len(ofsetler)} kez · işleyici kodu: {len(kod_ofsetler)} kez")

# ek analiz: 0x513f5'in GAP-4 ile ilişkisi — V430-2'deki 'ofset 30.558'
print(f"\n0x513f5 = {0x513f5:,} · 30.558 = {30558:,} (V430-2 ofseti)")
json.dump(SONUC, open(f'{W}/v431_2b_toplayici_kaynak.json', 'w'), indent=1)
print(f'→ v431_2b_toplayici_kaynak.json ({time.time()-t0:.0f} sn)')
