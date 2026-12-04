#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-4b: T-tablosu sondası — genişletilmiş kaynaklarla İKİNCİ DALGA.
Yeni kaynaklar:
  (a) YUKARI akış: [ESI+4] = doğum slotu 0x33bfb47d, [ESI+8..+32] (dosyadan)
  (b) İŞ-LİSTESİ: [EDI], [EDI+4], [EDI+8] — v402c olay yığını dökümünden
     (crash ANINDA döküldü = el-sıkışma durumu!)
  (c) YIĞIN: [ESP+4], [ESP+8] — aynı dökümden
Hedef: v388'in boş bıraktığı köşe — host akışı YUKARI mı tüketiyor /
iş-listesiyle mi sürüyor?"""
import json
import struct
from collections import Counter

M32 = 0xFFFFFFFF
IMG_LO, IMG_HI = 0x10000000, 0x10c03000
EBX_HS, ECX_HS, EDX_HS = 0x8ab6b572, 0xf36f0eea, 0x28381adf
ESI_HS, EBP_HS, EDI_HS, ESP_HS = 0x10615b63, 0x042bb869, 0x2f7104, 0x2f705c

# ---- v389 boru kataloğu (299 tekil) ----
_t = json.load(open('/home/z/my-project/work/v380/v389_site_boru_tablosu.json'))['tablo']
_boru_say = Counter()
for v in _t.values():
    _boru_say[tuple((op, arg if arg is None else int(arg)) for op, arg in v['boru'])] += 1
KATALOG = sorted(_boru_say.items(), key=lambda kv: -kv[1])

def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x
def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x
def boru_uygula(x, boru):
    for op, arg in boru:
        if op == 'sub':   x = (x - arg) & M32
        elif op == 'add': x = (x + arg) & M32
        elif op == 'xor': x = (x ^ arg) & M32
        elif op == 'rol': x = rol(x, arg)
        elif op == 'ror': x = ror(x, arg)
        elif op == 'not': x = (~x) & M32
        elif op == 'neg': x = (-x) & M32
        elif op == 'dec': x = (x - 1) & M32
        elif op == 'inc': x = (x + 1) & M32
    return x

# ---- site evrenleri ----
SITE_EVRENI = set(int(k.split('|')[0], 16) for k in _t)
vip_say = Counter()
for satir in open('/home/z/my-project/work/v378/v402c_olay_ring.txt'):
    if satir.startswith('#') and ' 0x' in satir:
        try:
            vip_say[int(satir.split()[1].rstrip(':'), 16)] += 1
        except (ValueError, IndexError):
            pass
RING_EVRENI = set(vip_say)

# ---- yeni kaynaklar ----
# (a) yukarı akış — PACKED dosyadan [ESI+4k], k=1..8
PACKED = open('/home/z/my-project/work/binaries/metin2-mobware-v3.dll', 'rb').read()
BASE = 0x10000000
def dosya_dword(va):
    rva = va - BASE
    off = 0x400 + (rva - 0x550000)   # .retard1 RAW=0x400, VA=0x550000
    return struct.unpack('<I', PACKED[off:off+4])[0]

KAYNAKLAR = {}
for k in range(1, 9):
    va = ESI_HS + 4 * k
    KAYNAKLAR[f'[ESI+{4*k}](dosya)'] = dosya_dword(va)

# (b) iş-listesi + (c) yığın — v402c olay yığını dökümü
DUMP = open('/home/z/my-project/work/v378/v402c_olay_yigin.bin', 'rb').read()
DUMP_BASE = 0x2f6000
def yigin_dword(va):
    return struct.unpack('<I', DUMP[va - DUMP_BASE:va - DUMP_BASE + 4])[0]

for k in range(0, 6):
    va = EDI_HS + 4 * k
    KAYNAKLAR[f'[EDI+{4*k}]'] = yigin_dword(va)
for k in range(1, 5):
    va = ESP_HS + 4 * k
    KAYNAKLAR[f'[ESP+{4*k}]'] = yigin_dword(va)

print("=== YENİ KAYNAKLAR ===")
for ad, v in KAYNAKLAR.items():
    print(f"  {ad:18s} = 0x{v:08x}")

# ---- tarama ----
ANAHTARLAR = {
    'xor_EBX': lambda s: s ^ EBX_HS,
    'xor_EBX_xor_d': lambda s: (s ^ EBX_HS ^ ECX_HS) & M32,
    'duz': lambda s: s,
}
TABANLAR = {'EBP': EBP_HS, 'ESI': ESI_HS, 'EBX': EBX_HS, 'EDX': EDX_HS, 'mutlak': None}

adaylar, gorulen = [], set()
for kad, src in KAYNAKLAR.items():
    for aad, afn in ANAHTARLAR.items():
        ham = afn(src)
        for boru, sayi in [(None, 0)] + KATALOG:
            delta = ham if boru is None else boru_uygula(ham, boru)
            for tad, taban in TABANLAR.items():
                inis = delta if taban is None else (taban + delta) & M32
                if not (IMG_LO <= inis < IMG_HI):
                    continue
                kilit = (inis, kad, aad, tad)
                if kilit in gorulen:
                    continue
                gorulen.add(kilit)
                puan = (2 if inis in SITE_EVRENI else 0) + (1 if inis in RING_EVRENI else 0)
                adaylar.append(dict(kaynak=kad, anahtar_mod=aad,
                                    boru=str(list(boru)) if boru else 'yok',
                                    taban=tad, inis=f'0x{inis:08x}',
                                    delta=f'0x{delta:08x}', puan=puan))

print(f"\ntoplam imaj-içi aday (2. dalga): {len(adaylar)}")
puanli = [a for a in adaylar if a['puan'] > 0]
print(f"site-evreni isabetli: {len(puanli)}")
for a in sorted(puanli, key=lambda x: -x['puan'])[:25]:
    print(f"  ★{a['puan']} {a['kaynak']:18s} {a['anahtar_mod']:14s} boru={a['boru'][:40]:40s} taban={a['taban']:5s} → {a['inis']}")

# kaynak bazında isabet özeti
print("\nkaynak bazında aday:", Counter(a['kaynak'] for a in adaylar))
if puanli:
    print("kaynak bazında isabet:", Counter(a['kaynak'] for a in puanli))

json.dump(dict(dalga=2, kaynaklar={k: f'0x{v:08x}' for k, v in KAYNAKLAR.items()},
               toplam=len(adaylar), puanli=len(puanli), adaylar=adaylar),
          open('/home/z/my-project/work/v380/v403_ttablo_dalga2.json', 'w'), indent=1)
print("→ work/v380/v403_ttablo_dalga2.json")
