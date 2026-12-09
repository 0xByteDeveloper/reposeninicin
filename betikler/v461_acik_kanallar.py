#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V461: AÇIK KANALLAR #1 ve #11 KİMLİĞİ (V458'in kalan iki bilinmezi).

Bilinen (V458-2): 0x2f705c'ye 17 yazı/tur; #9=karakter, #16=tur tabanı,
#12=0x2f7f00+t, #17=t+1, 12 sabit. AÇIK: #1 (0x2/0x6) ve #11
(0x83/0x87/0x93/0x97 = 0x83|bit2|bit4 → İKİ bayrak).

Yöntem (kimlik = yazıcı + semantik):
  1) kanal dizileri (126 tur) + YAZICI EIP'leri (olay_yazma 5. alan);
  2) #11 bit-2 / bit-4 bayraklarının mesaj karakteri sınıfıyla testi
     (harf/rakam/noktalama/boşluk/büyük-küçük);
  3) #1 bayrağının aynı testleri + t-paritesi;
  4) yazıcı EIP çevresinin sökümü (capstone) — değeri ne besliyor;
  5) aynı değerlerin komşu hücrelerdeki görünümleri (sistem bayrağı mı).
Çıktı: work/v393/v461_acik_kanallar.json
"""
import bisect
import gzip
import json
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0
BAS, SON = 123_230_564, 127_450_058
PERIYOT = 238

# ---------- 1) dispatch pencereleri (V458-2 yöntemi) ----------
disp = []
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip in (L1_DISP, L2_DISP):
            n = int(p[0])
            if BAS - 1000 <= n <= SON + 100000:
                disp.append((n, 'L1' if eip == L1_DISP else 'L2',
                             int(p[7] if eip == L1_DISP else p[6], 16)))
bolge = [d for d in disp if BAS <= d[0] <= SON]
N = len(bolge)
KAYMA = N % PERIYOT
n_dizi = [d[0] for d in bolge]
sp = disp[-1][0]
print(f'dispatch bölge: {N} kayıt')


def pencere(insn):
    i = bisect.bisect_right(n_dizi, insn) - 1
    if i < 0:
        return None
    return i if insn <= (n_dizi[i + 1] if i + 1 < len(n_dizi) else sp) else None


def tur_of(i):
    return (i - KAYMA) // PERIYOT if i >= KAYMA else -1


# ---------- 2) 0x2f705c kanal dizileri + yazıcılar ----------
yaz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
grup = defaultdict(list)      # t -> [(deger, eip)]
for r in yaz:
    if int(r[1], 16) != 0x2f705c:
        continue
    i = pencere(r[0])
    t = tur_of(i) if i is not None else -1
    if 0 <= t < 126:
        grup[t].append((int(r[3], 16), int(r[5 - 1], 16) if len(r) > 4 else 0))

ozet = json.load(open(f'{W}/v445u1_ozet.json'))
mesaj = ozet['olay_metin']
print(f'mesaj: {len(mesaj)} karakter')
K = {}
for kanal in (1, 11):
    dizi = []
    yazar = Counter()
    for t in range(126):
        g = grup[t]
        if len(g) >= kanal:
            dizi.append(g[kanal - 1][0])
            yazar[hex(g[kanal - 1][1])] += 1
    K[kanal] = {'dizi': dizi, 'yazar': yazar.most_common()}
    print(f'#{kanal}: {len(dizi)} değer · {len(set(dizi))} farklı '
          f'· yazar {yazar.most_common(4)}')

k1 = K[1]['dizi']
k11 = K[11]['dizi']
mes = mesaj[:len(k11)]
CH = [ord(c) for c in mes]

# ---------- 3) #11 bayrak ayrıştırması ----------
# 0x83=10000011 · 0x87=10000111 (bit2) · 0x93=10010011 (bit4) · 0x97=10110111
b2 = [(v >> 2) & 1 for v in k11]
b4 = [(v >> 4) & 1 for v in k11]


def sinif(c):
    if c == 0x20:
        return 'bosluk'
    if c == 0x0a or c == 0x0d:
        return 'yenisatir'
    if c == 0x21 or c in b".,'!?-":
        return 'noktalama'
    if 48 <= c <= 57:
        return 'rakam'
    if 65 <= c <= 90:
        return 'buyuk'
    if 97 <= c <= 122:
        return 'kucuk'
    return 'diger'


sin = [sinif(c) for c in CH]
test = {}
for ad, d in (('b2', b2), ('b4', b4)):
    tablo = defaultdict(Counter)
    for f, s in zip(d, sin):
        tablo[s][f] += 1
    test[ad] = {s: dict(v) for s, v in tablo.items()}
print('b2 sınıf-tablosu:', test['b2'])
print('b4 sınıf-tablosu:', test['b4'])

# kesin ayrışma kontrolü: her sınıf tek bayrak değerinde mi?
b2_saf = {s: len(v) for s, v in test['b2'].items()}
b4_saf = {s: len(v) for s, v in test['b4'].items()}

# #1 bayrağı (0x2→0 · 0x6→1) testleri
f1 = [1 if v == 0x6 else 0 for v in k1]
sin1 = [sinif(c) for c in CH[:len(f1)]]
t1_tablo = defaultdict(Counter)
for f, s in zip(f1, sin1):
    t1_tablo[s][f] += 1
parite_uyum = sum(1 for t, f in enumerate(f1) if f == (t & 1))
print(f'#1 bayrak sınıf-tablosu: { {s: dict(v) for s, v in t1_tablo.items()} }')
print(f'#1 t-paritesi uyumu: {parite_uyum}/{len(f1)}')

# ---------- 4) yazıcı EIP sökümü ----------
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
IMG = open(f'{W}/../binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
import struct
pe = struct.unpack_from('<I', IMG, 0x3c)[0]
nsec = struct.unpack_from('<H', IMG, pe + 6)[0]
opt = struct.unpack_from('<H', IMG, pe + 20)[0]
BASE = struct.unpack_from('<I', IMG, pe + 24 + 28)[0]
secs = []
so = pe + 24 + opt
for i in range(nsec):
    o = so + 40 * i
    va, rs, ra = (struct.unpack_from('<I', IMG, o + 12)[0],
                  struct.unpack_from('<I', IMG, o + 16)[0],
                  struct.unpack_from('<I', IMG, o + 20)[0])
    secs.append((va, rs, ra))


def rva2off(ea):
    rva = ea - BASE
    for va, rs, ra in secs:
        if va <= rva < va + rs:
            return ra + (rva - va)
    return None


md = Cs(CS_ARCH_X86, CS_MODE_32)
soz = {}
for kanal, adlar in ((1, K[1]['yazar']), (11, K[11]['yazar'])):
    for eip_hex, adet in adlar[:3]:
        eip = int(eip_hex, 16)
        off = rva2off(eip)
        if off is None:
            continue
        kod = IMG[off - 32:off + 16]
        # 32 bayt geriye: komut sınırına hizala (basit tarama)
        satirlar = []
        for geri in range(32, 0, -1):
            den = md.disasm(kod[32 - geri:], eip - geri, count=12)
            satirlar = [(hex(i.address), i.mnemonic, i.op_str)
                        for i in den]
            if satirlar and satirlar[-1][0] == hex(eip):
                break
        soz[f'#{kanal}@{eip_hex}'] = satirlar[-8:]
        print(f'#{kanal} yazıcı {eip_hex} ({adet}x):')
        for s in soz[f'#{kanal}@{eip_hex}']:
            print('   ', s[0], s[1], s[2])

# ---------- 5) komşu hücrelerde aynı değerler ----------
komsu = defaultdict(Counter)
for r in yaz:
    v = int(r[3], 16)
    if v in (0x2, 0x6, 0x83, 0x87, 0x93, 0x97):
        i = pencere(r[0])
        t = tur_of(i) if i is not None else -1
        if 0 <= t < 126 and int(r[1], 16) != 0x2f705c:
            komsu[hex(v)][hex(int(r[1], 16))] += 1
print('komşu görünümler:', {k: v.most_common(3) for k, v in komsu.items()})

SONUC = {
    'tur': 'V461 açık kanallar #1/#11',
    'kanal_1': {'dizi': k1, 'yazar': K[1]['yazar'],
                'bayrak_sınıf': {s: dict(v) for s, v in t1_tablo.items()},
                'parite_uyum': [parite_uyum, len(f1)]},
    'kanal_11': {'dizi': k11, 'yazar': K[11]['yazar'],
                 'b2_sınıf': test['b2'], 'b4_sınıf': test['b4'],
                 'b2_saf': b2_saf, 'b4_saf': b4_saf},
    'yazici_sozlumu': soz,
    'komsu_gorunum': {k: v.most_common(5) for k, v in komsu.items()},
    'sure_sn': round(time.time() - t0, 1),
}
json.dump(SONUC, open(f'{W}/v461_acik_kanallar.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'→ v461_acik_kanallar.json ({SONUC["sure_sn"]} sn)')
