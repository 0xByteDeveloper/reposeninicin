#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-4: MİNİ-HOST T-TABLOSU SONDASI — statik genişletilmiş filtre.
v388'in test ettiği: [ESI-4/-8/-12] ⊕ EBX × 67 boru × (EBP+δ) → 1 imaj-içi aday.
V403 genişletmeleri:
  (a) kaynak: [ESI±k] k=0..8 (YUKARI tüketim dahil — [ESI]=w-slot, [ESI+4..])
  (b) anahtar modları: ⊕EBX (el-sıkışma anahtarı) · ⊕EBX^δ · anahtar YOK
  (c) tabanlar: EBP · ESI · EBX · EDX · mutlak (boru çıktısı)
  (d) önceliklendirme: iniş ∈ 2.822 boru-tablosu sitesi (yükleme-site evreni)
      VEYA ring VIP frekans evreni
El-sıkışma sözleşmesi (v402c): EIP=0x042bb869 · EBX=0x8ab6b572 ·
  ECX=0xf36f0eea (δ) · EDX=0x28381adf (hash2) · ESI=0x10615b63 · EDI=0x2f7104."""
import json
from collections import Counter

M32 = 0xFFFFFFFF
IMG_LO, IMG_HI = 0x10000000, 0x10c03000

# ---- el-sıkışma durumu ----
EBX_HS = 0x8ab6b572
ECX_HS = 0xf36f0eea
EDX_HS = 0x28381adf
ESI_HS = 0x10615b63
EBP_HS = 0x042bb869

# delta akışı (v388 dökümünden: [ESI] ve çevresi)
akis_hex = ['0xe4af1223', '0x2521ef12', '0x7d8d040c', '0xa81766f0', '0xe7b256e1',
            '0xcca10834', '0xde6265e6', '0xc7a7deb1', '0xf9aa25d9', '0x62e17372',
            '0x727b8fde', '0xb223f44f', '0x2699adf7', '0x4b5fb291', '0x6e19762b',
            '0x8e8265b0', '0xe3b4f02e']
AKIS = [int(h, 16) for h in akis_hex]
# kaynak yorumu: akis[0]=[ESI-4] (v388 kuralı: ham_next=akis[1]^EBX → akis[1]=[ESI-8]??)
# DÜZELTME: v388'de akis[i] = [ESI-4*(i+1)] olacak şekilde indekslenmiş;
# [ESI] = w-slot 0xe4af1223 olarak ayrıca biliniyor. Burada hem [ESI] hem
# akışın tamamını kaynak olarak tarıyoruz (k konumu belirsizliğine karşı).
KAYNAKLAR = {}
KAYNAKLAR['[ESI](w-slot)'] = 0xe4af1223
for i, v in enumerate(AKIS):
    KAYNAKLAR[f'akis[{i}]=0x{v:08x}'] = v

# ---- boru kataloğu: TAM 67 tekil (v389 site-boru tablosundan türet) ----
_t = json.load(open('/home/z/my-project/work/v380/v389_site_boru_tablosu.json'))['tablo']
from collections import Counter as _C
_boru_say = _C()
for v in _t.values():
    _boru_say[tuple((op, arg if arg is None else int(arg)) for op, arg in v['boru'])] += 1
KATALOG = sorted(_boru_say.items(), key=lambda kv: -kv[1])
print(f"boru kataloğu: {len(KATALOG)} tekil boru (v389 tablosundan)")

def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x
def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x

def boru_uygula(x, boru):
    for op, arg in boru:
        if op == 'sub':
            x = (x - arg) & M32
        elif op == 'add':
            x = (x + arg) & M32
        elif op == 'xor':
            x = (x ^ arg) & M32
        elif op == 'rol':
            x = rol(x, arg)
        elif op == 'ror':
            x = ror(x, arg)
        elif op == 'not':
            x = (~x) & M32
        elif op == 'neg':
            x = (-x) & M32
        elif op == 'dec':
            x = (x - 1) & M32
        elif op == 'inc':
            x = (x + 1) & M32
    return x

# ---- site evrenleri (önceliklendirme) ----
tablo = json.load(open('/home/z/my-project/work/v380/v389_site_boru_tablosu.json'))['tablo']
SITE_EVRENI = set(int(k.split('|')[0], 16) for k in tablo)
print(f"boru-tablosu site evreni: {len(SITE_EVRENI)}")

# ring VIP evreni (v402c ring — son 120K talimatın EIP'leri)
vip_say = Counter()
try:
    for satir in open('/home/z/my-project/work/v378/v402c_olay_ring.txt'):
        if satir.startswith('#') and ' 0x' in satir:
            parca = satir.split()
            try:
                vip_say[int(parca[1].rstrip(':'), 16)] += 1
            except (ValueError, IndexError):
                pass
except FileNotFoundError:
    pass
RING_EVRENI = set(vip_say)
print(f"ring VIP evreni (v402c): {len(RING_EVRENI)} site")

# ---- TAM MATRİS TARAMASI ----
ANAHTARLAR = {
    'xor_EBX': lambda s: s ^ EBX_HS,
    'xor_EBX_xor_d': lambda s: (s ^ EBX_HS ^ ECX_HS) & M32,
    'duz': lambda s: s,
}
TABANLAR = {
    'EBP': EBP_HS,
    'ESI': ESI_HS,
    'EBX': EBX_HS,
    'EDX': EDX_HS,
    'mutlak': None,   # iniş = boru çıktısı
}

adaylar = []
gorulen = set()
for kad, src in KAYNAKLAR.items():
    for aad, afn in ANAHTARLAR.items():
        ham = afn(src)
        # düz (boru yok) + katalog
        for boru, sayi in [(None, 0)] + KATALOG:
            delta = ham if boru is None else boru_uygula(ham, boru)
            for tad, taban in TABANLAR.items():
                inis = delta if taban is None else (taban + delta) & M32
                if not (IMG_LO <= inis < IMG_HI):
                    continue
                anahtar_b = (kad, aad, boru, tad)
                if (inis, anahtar_b) in gorulen:
                    continue
                gorulen.add((inis, anahtar_b))
                # öncelik: site evrenlerinde mi?
                puan = 0
                if inis in SITE_EVRENI:
                    puan += 2
                if inis in RING_EVRENI:
                    puan += 1
                adaylar.append(dict(kaynak=kad, anahtar_mod=aad,
                                    boru=str(list(boru)) if boru else 'yok',
                                    taban=tad, inis=f'0x{inis:08x}',
                                    delta=f'0x{delta:08x}', puan=puan))

print(f"\ntoplam imaj-içi aday: {len(adaylar)}")
puanli = [a for a in adaylar if a['puan'] > 0]
print(f"site-evreni isabetli (öncelikli): {len(puanli)}")
for a in sorted(puanli, key=lambda x: -x['puan'])[:30]:
    print(f"  ★{a['puan']} {a['kaynak']:26s} {a['anahtar_mod']:14s} boru={a['boru'][:44]:44s} taban={a['taban']:5s} → iniş {a['inis']}")

# istatistik: taban/anahtar dağılımı
print("\ntaban dağılımı:", Counter(a['taban'] for a in adaylar))
print("anahtar dağılımı:", Counter(a['anahtar_mod'] for a in adaylar))

# ---- canlı senaryo listesi: en iyi adaylar → v388 sürücüsü formatı ----
canli = []
for a in sorted(puanli, key=lambda x: -x['puan'])[:12]:
    inis = int(a['inis'], 16)
    delta = int(a['delta'], 16)
    canli.append(dict(ad=f"T403-{a['kaynak'][:10]}-{a['anahtar_mod']}-{a['taban']}",
                      vip=a['inis'], delta=a['delta'],
                      anahtar_sonraki=f'0x{(EBX_HS ^ delta) & M32:08x}',
                      not_=f"boru={a['boru']} kaynak={a['kaynak']} anahtar={a['anahtar_mod']} puan={a['puan']}"))
json.dump(dict(statistik=dict(toplam=len(adaylar), puanli=len(puanli)),
               adaylar=adaylar, canli_oneri=canli),
          open('/home/z/my-project/work/v380/v403_ttablo_sonuc.json', 'w'), indent=1)
print(f"\n→ work/v380/v403_ttablo_sonuc.json ({len(canli)} canlı öneri)")
