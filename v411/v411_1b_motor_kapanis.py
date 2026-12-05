#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-1b: M1 CRC motor formülünün KAPANMASI + dev bölge statik CRC doğrulaması.
Kanıt-1 (formül): bölge-83'ün görünür kuyruğunda son okumanın ECX durumu +
son bayt → bir güncelleme → yazım#83 değeri 0x8c001017 ile eşleşmeli.
Formül (V408 3-blok): state' = master[(state ^ bayt) & 0xFF] ^ (state >> 8);
init=0 (dev geçişin ilk okumasında ECX=0); final-xor yok (test edilir).
Kanıt-2 (dev bölge): [0x1078a33b, 0x10b4501e) statik baytlarından
CRC(init=0) → yazım#84 değeri 0x389ecd08 ile eşleşmeli (retard1'in 107
çalışma-zamanı değişikliği bu bölgeye denk gelmiyorsa veya sonradanysa).
"""
import json

BASE = 0x10000000
UNP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(UNP, 'rb').read()

# standart CRC-32 master tablosu (poly 0xEDB88320, yansıtılmış)
MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def m1_crc(data, init=0):
    s = init
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return s & 0xFFFFFFFF


cf = json.load(open('/home/z/my-project/work/v393/v411k2_crc_fetch.json'))
veri = [r for r in cf if r[1] == '0x10721d6d']
YAZIM83 = 29_322_267
once = [r for r in veri if r[0] <= YAZIM83]
sonra = [r for r in veri if r[0] > YAZIM83]

# ---- Kanıt-1: bölge-83 kapanışı ----
# kayıt: (insn, eip, addr, size, value, eax, ebx, ecx, edx, esi, edi, ebp)
son_okuma = once[-1]
ecx_son = int(son_okuma[7], 16)
son_bayt = int(son_okuma[4], 16)
beklenen83 = 0x8c001017
adaylar = {
    'std (s>>8 ^ master[(s^b)&FF])': m1_crc([son_bayt], ecx_son),
    'final-xor 0xffffffff': m1_crc([son_bayt], ecx_son) ^ 0xFFFFFFFF,
    'bayt yutulmadan (s yazıldı)': ecx_son,
}
print('[K1] bölge-83 son okuma: ECX=%s bayt=%s → yazım#83 = %s' %
      (hex(ecx_son), hex(son_bayt), hex(beklenen83)))
for ad, v in adaylar.items():
    print(f'  {ad:34s} = {hex(v)} {"<= EŞLEŞTİ" if v == beklenen83 else ""}')

# ---- Kanıt-2: dev bölge statik CRC ----
DEV_BAS, DEV_SON = 0x1078a33b, 0x10b4501e
blok = D[DEV_BAS - BASE:DEV_SON - BASE]
beklenen84 = 0x389ecd08
print(f'\n[K2] dev bölge [{hex(DEV_BAS)}, {hex(DEV_SON)}) = {len(blok):,} bayt')
print(f'  CRC(init=0, final-yok) = {hex(m1_crc(blok))}  (beklenen {hex(beklenen84)})')
print(f'  CRC(init=0, final-FF)  = {hex(m1_crc(blok) ^ 0xFFFFFFFF)}')
print(f'  zlib.crc32 (initFF/finFF) = {hex(__import__("zlib").crc32(blok) & 0xFFFFFFFF)}')

# ---- Kanıt-3: dev geçişin İLK baytları — statik dosyayla birebir mi? ----
# (çalışma-zamanı değerleri CRCFETCH'te var — statikle karşılaştır)
uyum = 0
farkli = []
for r in sonra[:2000]:
    a = int(r[2], 16)
    v = int(r[4], 16)
    sv = D[a - BASE]
    if sv == v:
        uyum += 1
    else:
        farkli.append((r[0], hex(a), hex(v), hex(sv)))
print(f'\n[K3] dev ilk ~{min(2000, len(sonra))} okuma: statik-uyum {uyum} · fark {len(farkli)}')
for f in farkli[:8]:
    print('   FARK:', f)

# ---- Kanıt-4: bölge-83'ün görünür kısmı statikle uyumlu mu ----
uyum83 = sum(1 for r in once if D[int(r[2], 16) - BASE] == int(r[4], 16))
print(f'[K4] bölge-83 görünür {len(once)} okuma: statik-uyum {uyum83}')

# ----Bonus: dev bölge başlangıcından geriye — bölge-83 sonu ile dev başı arası----
print(f'\n bölge-83 sonu (eax) = 0x10563fd3 · dev başı = 0x1078a33b · boşluk = {0x1078a33b-0x10563fd3:,} bayt (bölgeler dağınık)')
