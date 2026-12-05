#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-2a: BEKLENEN-CRC ENVANTERİ (Görev 2) — 197 bölgenin tam kapanışı.
Veri: k2+k3 son_yazma (tüm süpürme yığın yazımları) + v410k3 CRCWRITE
(197 bölge: insn, değer, eax=son adres) + k2/k3 CRCFETCH (bölge başlangıç
doğrulaması) + statik dosya (doğru eşleme) + kapalı motor formülü
(CRC-32(init=0, final^FF)).
Yöntem: her bölge-N için [yazım#N-1, yazım#N) penceresinde:
  (a) imaj-adresi yazımları = başlangıç adayları → CRC(statik[başl..son)) ==
      değer ile doğrula → bölge [başl, son) KANITLI;
  (b) değer == yazım#N.value olan ERKEN yazım = GÖMÜLÜ BEKLENEN-CRC
      (S15 slot7←0xba42e463 kalıbının genelleşmesi).
"""
import json
import struct

YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))


def oku(va, n):
    img = va - BASE
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al]
    return b'\x00' * n


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def crc32_aile(data):
    s = 0
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF


# ---- veri yükle ----
k2y = json.load(open('/home/z/my-project/work/v393/v411k2_son_yazma.json'))
k3y = json.load(open('/home/z/my-project/work/v393/v411k3_son_yazma.json'))
cw = json.load(open('/home/z/my-project/work/v392/v410k3_crc_write.json'))
print(f'k2 son_yazma: {len(k2y):,} [#{k2y[0][0]:,}..#{k2y[-1][0]:,}]')
print(f'k3 son_yazma: {len(k3y):,} [#{k3y[0][0]:,}..#{k3y[-1][0]:,}]')
print(f'CRCWRITE: {len(cw)}')

# birleştir (k2 #0-29.45M · k3 #~20M-121M+ → kesişimi k3 ile çöz)
birlesik = {r[0]: r for r in k2y}
for r in k3y:
    birlesik[r[0]] = r
tum = sorted(birlesik.values(), key=lambda r: r[0])
print(f'birleşik yazım: {len(tum):,} [#{tum[0][0]:,}..#{tum[-1][0]:,}]')

# ---- bölge döngüsü ----
rapor = []
basarili = 0
beklenen_gomulu = 0
for i, w in enumerate(cw):
    insn_w, deger, son_adr = w[0], int(w[4], 16), int(w[5], 16)
    onceki = cw[i-1][0] if i else 0
    # pencere: onceki+1 .. insn_w (yazım anı dahil değil)
    pencere = [r for r in tum if onceki < r[0] <= insn_w]
    # (a) imaj-adresi yazımları (başlangıç adayları) — CRCWRITE'dan önceki son 8
    adaylar = [r for r in pencere if r[0] < insn_w and BASE <= int(r[3], 16) < BASE + 0xc03000]
    # (b) beklenen-CRC: değerin yazımdan ÖNCE yazılması
    erken = [r for r in pencere if r[0] < insn_w and int(r[3], 16) == deger]
    # bölge başlangıcı bul: her aday için CRC(statik[aday..son)) == deger
    bulundu = None
    for r in reversed(adaylar[-24:]):  # son 24 aday
        basl = int(r[3], 16)
        if basl >= son_adr:
            continue
        blok = oku(basl, son_adr - basl)
        if len(blok) == son_adr - basl and crc32_aile(blok) == deger:
            bulundu = (basl, r[0], r[1], r[4])
            break
    if bulundu:
        basarili += 1
    if erken:
        beklenen_gomulu += 1
    rapor.append({
        'bolge': i + 1, 'insn': insn_w, 'crc': w[4], 'son': w[5],
        'bas': hex(bulundu[0]) if bulundu else None,
        'boyut': (son_adr - bulundu[0]) if bulundu else None,
        'beklenen_erken_yazim': [(r[0], r[1], r[2], r[4]) for r in erken[:3]],
    })
    if i < 6 or i in (82, 83, 195, 196):
        print(f'  bölge-{i+1}: #={insn_w:,} crc={w[4]} son={w[5]} '
              f'baş={hex(bulundu[0]) if bulundu else "BULUNAMADI"} '
              f'boyut={bulundu and (son_adr-bulundu[0]):,} erken-beklenen={len(erken)}')

print(f'\n=== SONUÇ ===')
print(f'bölge başlangıcı statik-CRC ile KANITLI: {basarili}/197')
print(f'gömülü beklenen-CRC erken yazımı: {beklenen_gomulu}/197')
json.dump(rapor, open('/home/z/my-project/work/v393/v411_2a_bolge_envanter.json', 'w'),
          indent=1, default=str)
print('→ v411_2a_bolge_envanter.json')

# boyut dağılımı
boyutlar = [r['boyut'] for r in rapor if r['boyut']]
if boyutlar:
    print(f'bölge boyutları: min={min(boyutlar):,} ort={sum(boyutlar)//len(boyutlar):,} '
          f'maks={max(boyutlar):,} · toplam={sum(boyutlar):,} bayt')
    buyuk = sorted([(r['bolge'], r['boyut']) for r in rapor if r['boyut']],
                   key=lambda x: -x[1])[:5]
    print('en büyük 5 bölge:', buyuk)
