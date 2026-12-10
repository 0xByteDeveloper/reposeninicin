#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-10: H4-2b (i) — ÇÖZÜCÜ: kayıt dizisi + konumsal-XOR anahtar-akışı
+ isim çözümü + koçan↔API bağlama ölçümü (Ö75/Ö76 kapanışı).

Zincir:
  1) .]9M'de kayıt dizisi: her .Okv-RVA (T) çapası için [dw2 = isim-blob
     RVA @T-4][dw3 = T]; 12-bayt adım grid'i.
  2) Anahtar-akışı K(i): referans isimlerle (ÖLÇÜM) blob'lardan türet —
     çapraz tutarlılık doğrulanır.
  3) TÜM blob'lar çözülür → isim listesi.
  4) Stub hasadı (Ö69): e8 → T → kayıt → isim. Referans karşılaştırma
     (Ö64 kabulü: ≥%90).
"""
import json
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
pak_pe = PE32(pak_veri)
b9 = [x for x in pak_pe.bolumler if x.ad == '.]9M'][0]
ham = pak_veri[b9.ham:b9.ham + b9.rsz]
B9_LO, B9_HI = b9.va, b9.va + b9.rsz
OKV_LO, OKV_HI = 0xe8000, 0xe8000 + 0x9e5cdc

# ── 1) kayıt dizisi: geçerli (dw2, T) çiftleri — 12-bayt grid taraması
kayitlar = []
i = 0
while i < len(ham) - 12:
    T = struct.unpack_from('<I', ham, i + 8)[0]
    dw2 = struct.unpack_from('<I', ham, i + 4)[0]
    if OKV_LO <= T < OKV_HI and B9_LO <= dw2 < B9_HI:
        dw1 = struct.unpack_from('<I', ham, i)[0]
        kayitlar.append({'konum': B9_LO + i, 'dw1': dw1, 'blob_rva': dw2,
                         'okv_T': T})
        i += 12                      # grid içinde ilerle
    else:
        i += 1
print(f"kayıt (dw2 geçerli + T geçerli): {len(kayitlar)}")
tekil_T = {k['okv_T'] for k in kayitlar}
print(f"tekil T: {len(tekil_T)}")


def blob_oku(rva, n=64):
    off = rva - B9_LO
    return ham[off:off + n]


# ── 2) anahtar-akışı türetimi (referans isimlerle — ÖLÇÜM)
hasat = json.load(open(f'{KOK}/out/v477/veri_hasadi.json'))
T_isim = {}          # T → referans API (çoğunluk)
oy = defaultdict(Counter)
for r in hasat:
    for t, v in r['okv_okuma']:
        oy[t][r['api']] += 1
for t, c in oy.items():
    T_isim[int(t, 16)] = c.most_common(1)[0][0]
print(f"referanslı T: {len(T_isim)}")

K_oy = defaultdict(Counter)      # konum → {anahtar_bayt: oy}
for k in kayitlar:
    api = T_isim.get(k['okv_T'])
    if not api:
        continue
    ad = api.split('!')[-1].encode('ascii', 'replace') + b'\0'
    blob = blob_oku(k['blob_rva'], len(ad))
    for i, pb in enumerate(ad):
        K_oy[i][blob[i] ^ pb] += 1
K = {}
for i, c in K_oy.items():
    k_b, oy_n = c.most_common(1)[0]
    K[i] = k_b
    if len(c) > 1:
        print(f"  UYARI konum {i}: {dict(c)}")
print(f"anahtar-akışı: {len(K)} konum → "
      f"{bytes(K[i] for i in range(len(K))).hex(' ')}")

# tutarlılık: tüm anahtar konumları oybirliği ile mi geldi?
oybirligi = all(len(c) == 1 for c in K_oy.values())
print(f"anahtar oybirliği: {'TAM' if oybirligi else 'KISMİ'}")

# ── 3) TÜM blob'ları çöz
def coz(blob):
    out = bytearray()
    for i, eb in enumerate(blob):
        pb = eb ^ K.get(i, 0x00)
        if pb == 0:
            break
        out.append(pb)
    return bytes(out)


cozulen = {}
for k in kayitlar:
    ad = coz(blob_oku(k['blob_rva'], 64))
    cozulen[k['okv_T']] = ad
gecerli = {t: a for t, a in cozulen.items()
           if a and all(0x20 <= c < 0x7f for c in a) and 2 <= len(a) <= 48}
print(f"\nçözülen isim: {len(gecerli)}/{len(cozulen)} geçerli ASCII")
orn = list(gecerli.items())[:20]
for t, a in orn:
    print(f"  T={hex(t)} → {a.decode()}")

# ── 4) bağlama ölçümü (Ö64)
dogru = yanlis = yok = 0
baglama = []
for r in hasat:
    if not r['okv_okuma']:
        continue
    t = int(r['okv_okuma'][0][0], 16)
    api = r['api']
    ad = cozulen.get(t)
    if ad is None:
        yok += 1
        continue
    ad_s = ad.decode('ascii', 'replace')
    beklenen = api.split('!')[-1]
    if ad_s == beklenen:
        dogru += 1
    else:
        yanlis += 1
        baglama.append((r['e8'], beklenen, ad_s))
toplam = dogru + yanlis
oran = 100 * dogru / max(1, toplam)
print(f"\nÖ64 BAĞLAMA ÖLÇÜMÜ: {dogru}/{toplam} doğru = %{oran:.1f}")
if baglama:
    print("yanlışlar (ilk 10):")
    for e8, b, a in baglama[:10]:
        print(f"  e8={e8} beklenen={b} çözülen={a}")

json.dump({
    'kayit_sayisi': len(kayitlar),
    'anahtar_akisi': bytes(K[i] for i in range(len(K))).hex(),
    'anahtar_oybirligi': oybirligi,
    'cozulen_isimler': {hex(t): a.decode('ascii', 'replace')
                        for t, a in gecerli.items()},
    'baglama': {'dogru': dogru, 'yanlis': yanlis, 'yok': yok,
                'oran': round(oran, 1)},
}, open(f'{KOK}/out/v477/kayit_coZum.json', 'w'), indent=1,
    ensure_ascii=False)
print("\nJSON → out/v477/kayit_cozum.json")
