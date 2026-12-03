#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V392-1d: TERMİNAL TABLO — runtime okuma kanıtları + kayıt semantiği +
SBOX-CRC isim-hash eşleşmesi + SING aile karşılaştırması.
Bölge: VA 0x10bf9800..0x10c00320 (12-bayt period, 0x52BE sabit alan).
"""
import json, struct, glob
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
MOBU = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
SING = '/home/z/my-project/work/binaries/Singularity_final.dll'
BASE = 0x10000000
B0, B1 = 0x10bf9800, 0x10c00320

data = open(MOB, 'rb').read()
pe = pefile.PE(MOB)
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        r1_off, r1_sz, r1_rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress

def va2off(va):
    return r1_off + (va - BASE - r1_rva)

# ---- 1) runtime okuma kanıtları (tüm kanal logları) ----
print("=== 1) TERMİNAL BÖLGE RUNTIME OKUMALARI ===")
bulunan = []
for dosya in sorted(glob.glob('/home/z/my-project/work/v37*/v37*_olay_okuma.json') +
                    glob.glob('/home/z/my-project/work/v37*/v378*_olay_okuma*.json') +
                    glob.glob('/home/z/my-project/work/v37*/v388*_olay_okuma*.json')):
    try:
        d = json.load(open(dosya))
    except Exception:
        continue
    for r in d:
        # format: [insn, hedef?, okunan_adres?, değer?] — adres alanları hex string
        for i in (1, 2, 3):
            if i < len(r) and isinstance(r[i], str) and r[i].startswith('0x'):
                try:
                    v = int(r[i], 16)
                except ValueError:
                    continue
                if B0 <= v < B1:
                    bulunan.append((dosya.split('/')[-1], r))
                    break
print(f"bölgede okuma: {len(bulunan)} olay")
for dosya, r in bulunan[:20]:
    print(f"  [{dosya}] insn={r[0]} {r[1:]}")

# ---- 2) kayıt yapısı ----
print("\n=== 2) KAYIT YAPISI (12 bayt, bölge başına hizalı) ===")
bolge = data[va2off(B0):va2off(B1)]
n = len(bolge) // 12
kayitlar = []
for i in range(n):
    r = bolge[i*12:(i+1)*12]
    w = struct.unpack('<6H', r)
    kayitlar.append(w)
# alan istatistikleri
for j in range(6):
    vals = [k[j] for k in kayitlar]
    c = Counter(vals)
    en_cok = c.most_common(3)
    print(f"  w{j}: min={min(vals):#06x} max={max(vals):#06x} en-sık={[(hex(k), v) for k, v in en_cok]}")
# w4 sabit mi?
w4s = Counter(k[4] for k in kayitlar)
print(f"  w4 dağılımı: {[(hex(k), v) for k, v in w4s.most_common(5)]}")
w2y = Counter(k[2] >> 8 for k in kayitlar)
print(f"  w2 yüksek bayt: {[(hex(k), v) for k, v in w2y.most_common(5)]}")

# ---- 3) SBOX-CRC isim hash eşleşmesi ----
print("\n=== 3) SBOX-CRC İSİM-HASH EŞLEŞMESİ ===")
# SBOX: UNPACKED dll VA 0x10572628
du = open(MOBU, 'rb').read()
peu = pefile.PE(MOU := MOBU)
SBOX_OFF = None
for s in peu.sections:
    lo = BASE + s.VirtualAddress
    if lo <= 0x10572628 < lo + s.SizeOfRawData:
        SBOX_OFF = s.PointerToRawData + (0x10572628 - lo)
SBOX = list(struct.unpack('<256I', du[SBOX_OFF:SBOX_OFF + 1024]))
print(f"SBOX[0..3]: {[hex(x) for x in SBOX[:4]]}")

def sbox_crc(veri, h0=0):
    h = h0
    for b in veri:
        h = ((h >> 8) ^ SBOX[(b ^ h) & 0xFF]) ^ SBOX[0]
    return h & 0xFFFFFFFF

# isimleri yükle
isimler = []
for satir in open('/home/z/my-project/download/mob_sifreli_isim_tablosu_cozuldu.txt'):
    if satir.startswith('0x'):
        parca = satir.split()
        isimler.append((parca[0], parca[1]))
print(f"isim sayısı: {len(isimler)}")

# tablo değerleri kümesi (tüm alanların tüm yorumları)
tablod = set()
for k in kayitlar:
    for w in k:
        tablod.add(w)
tablo32 = set()
for i in range(len(bolge) // 4):
    tablo32.add(struct.unpack_from('<I', bolge, i*4)[0])

eslesen = []
for h0_etiket, h0 in (('h0=0', 0), ('h0=~0', 0xFFFFFFFF), ('h0=SEED', 0x37A93A62)):
    for va_hex, nm in isimler:
        for veri in (nm.encode(), nm.encode() + b'\x00'):
            h = sbox_crc(veri, h0)
            if h in tablo32 or (h & 0xFFFF) in tablod or (h >> 16) in tablod:
                eslesen.append((h0_etiket, nm, hex(h)))
print(f"eşleşen isim-hash: {len(eslesen)}")
for e in eslesen[:10]:
    print("   ", e)

# ---- 4) hash tablosu mu? — rastgele kontrol ----
# kontrol: 1000 rastgele 32-bit değer ile tabloda kaç isabet
import random
random.seed(1)
kontrol_isabet = sum(1 for _ in range(1000) if random.getrandbits(32) in tablo32)
print(f"kontrol (rastgele 32-bit): {kontrol_isabet}/1000 · tablo u32 kümesi={len(tablo32)}")

# ---- 5) SING terminal bölge karşılaştırması ----
print("\n=== 5) SING TERMİNAL ANALİZİ ===")
sd = open(SING, 'rb').read()
spe = pefile.PE(SING)
for s in spe.sections:
    nm = s.Name.decode(errors='replace').rstrip('\x00')
    if nm == '.UzA2':
        uz2 = (s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress)
    if nm == '.UzA0':
        uz0 = (s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress)
# .UzA2 son 64KB period analizi
o, z, rv = uz2
parca = sd[o + z - 65536:o + z]
for p in (12, 24, 6):
    esit = sum(1 for i in range(len(parca) - p) if parca[i] == parca[i + p])
    print(f"  SING .UzA2 son-64KB otokorelasyon p={p}: {esit/(len(parca)-p):.3f}")
# .UzA0 son 64KB
o, z, rv = uz0
parca = sd[o + z - min(z, 65536):o + z]
for p in (12, 24, 6):
    esit = sum(1 for i in range(len(parca) - p) if parca[i] == parca[i + p])
    print(f"  SING .UzA0 son-64KB otokorelasyon p={p}: {esit/(len(parca)-p):.3f}")
# MOB .retard1 akış bölgesi kontrol (yapının bölgeye özgü olduğunu doğrula)
orta = data[r1_off + 0x100000:r1_off + 0x164000]
for p in (12, 24):
    esit = sum(1 for i in range(len(orta) - p) if orta[i] == orta[i + p])
    print(f"  MOB .retard1 orta-400KB otokorelasyon p={p}: {esit/(len(orta)-p):.3f}")
