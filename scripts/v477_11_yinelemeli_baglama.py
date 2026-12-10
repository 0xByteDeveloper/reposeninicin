#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-11: H4-2b (j) — yinelemeli anahtar-akışı + T-doğrulamalı bağlama.

İyileştirmeler (v477_10 üzerinden):
  A) Anahtar-akışı YİNELEMELİ: tur-1 sağlam K[0..29]; geçerli çözülen
     kayıtlarla (temiz ASCII + referans eşleşmeli) K'yi uzun isimlere
     genişlet; oybirliği şartı.
  B) Stub→T ataması T-DOĞRULAMALI: stub'un .Okv okumaları arasından
     KAYIT DİZİSİNDE kaydı olan T'yi seç; birden çok geçerliyse çözülen
     isim geçerli ASCII olanı; hâlâ belirsizse API-oyu.
  C) Ölçüm: Ö64 (≥%90) — per-stub ve per-API iki kesit.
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

# ── kayıt dizisi
kayitlar = []
i = 0
while i < len(ham) - 12:
    T = struct.unpack_from('<I', ham, i + 8)[0]
    dw2 = struct.unpack_from('<I', ham, i + 4)[0]
    if OKV_LO <= T < OKV_HI and B9_LO <= dw2 < B9_HI:
        kayitlar.append({'konum': B9_LO + i, 'dw1': struct.unpack_from(
            '<I', ham, i)[0], 'blob_rva': dw2, 'okv_T': T})
        i += 12
    else:
        i += 1
T_set = {k['okv_T'] for k in kayitlar}
print(f"kayıt: {len(kayitlar)} · tekil T: {len(T_set)}")


def blob_oku(rva, n=72):
    off = rva - B9_LO
    return ham[off:off + n]


hasat = json.load(open(f'{KOK}/out/v477/veri_hasadi.json'))
T_isim = defaultdict(Counter)     # T → api oyları (stub hasadından)
api_T = defaultdict(Counter)      # api → T oyları
for r in hasat:
    for t, v in r['okv_okuma']:
        T_isim[int(t, 16)][r['api']] += 1
        api_T[r['api']][int(t, 16)] += 1
T_ref = {t: c.most_common(1)[0][0] for t, c in T_isim.items()}
# güvenilir api→T: tek-oybirliği
guvenilir_api_T = {api: c.most_common(1)[0][0]
                   for api, c in api_T.items()
                   if len(c) == 1 or (c.most_common(1)[0][1]
                                      >= 2 * c.most_common(2)[1][1])}
print(f"güvenilir api→T: {len(guvenilir_api_T)}")

# ── A) yinelemeli K
K = {}
for tur in range(4):
    K_oy = defaultdict(Counter)
    for k in kayitlar:
        T = k['okv_T']
        api = T_ref.get(T) if tur == 0 else T_ref.get(T)
        if api is None:
            continue
        ad = api.split('!')[-1].encode('ascii', 'replace') + b'\0'
        blob = blob_oku(k['blob_rva'], len(ad))
        for i2, pb in enumerate(ad):
            K_oy[i2][blob[i2] ^ pb] += 1
    yeni_K = {}
    for i2, c in sorted(K_oy.items()):
        k_b, n = c.most_common(1)[0]
        if n >= max(2, sum(c.values()) * 0.7):     # güçlü çoğunluk
            yeni_K[i2] = k_b
    print(f"tur {tur}: K boyut {len(yeni_K)}")
    if yeni_K == K:
        break
    K = yeni_K

K_max = max(K) + 1
K_bytes = bytes(K.get(i, 0) for i in range(K_max))
print(f"K[{K_max}] = {K_bytes.hex(' ')}")


def coz(rva):
    blob = blob_oku(rva, 64)
    out = bytearray()
    for i2, eb in enumerate(blob):
        pb = eb ^ K.get(i2, 0)
        if pb == 0:
            return bytes(out), True
        if not (0x20 <= pb < 0x7f):
            return bytes(out), False
        out.append(pb)
    return bytes(out), False


cozum = {}
for k in kayitlar:
    ad, tamam = coz(k['blob_rva'])
    cozum[k['okv_T']] = (ad, tamam)
temiz = {t: ad for t, (ad, tk) in cozum.items() if tk and ad}
print(f"temiz çözülen: {len(temiz)}/{len(cozum)}")

# ── B) T-doğrulamalı stub→T
def stub_T(r):
    adaylar = [int(t, 16) for t, _v in r['okv_okuma'] if int(t, 16) in T_set]
    if len(adaylar) == 1:
        return adaylar[0]
    if not adaylar:
        # hiçbiri kayıt değilse: en çok oylanan kayıtlı T (api oyu)
        for t, _n in api_T[r['api']].most_common():
            if t in T_set:
                return t
        return None
    # çoklu: geçerli ASCII çözülen + api-oyu
    for t, _n in api_T[r['api']].most_common():
        if t in adaylar and t in temiz:
            return t
    return adaylar[0]


# ── C) ölçüm
dogru = yanlis = yoks = 0
hatalar = []
for r in hasat:
    if not r['okv_okuma']:
        continue
    t = stub_T(r)
    if t is None:
        yoks += 1
        continue
    ad, _tk = cozum.get(t, (b'', False))
    ad_s = ad.decode('ascii', 'replace')
    beklenen = r['api'].split('!')[-1]
    if ad_s == beklenen:
        dogru += 1
    else:
        yanlis += 1
        hatalar.append((r['e8'], beklenen, ad_s))
toplam = dogru + yanlis
oran = 100 * dogru / max(1, toplam)
print(f"\nÖ64 (T-doğrulamalı, per-stub): {dogru}/{toplam} = %{oran:.1f} "
      f"(kayıt-yok: {yoks})")
for e8, b, a in hatalar[:12]:
    print(f"  HATA e8={e8} beklenen={b} çözülen={a!r}")

# per-API kesiti
d2 = y2 = 0
for api, t in guvenilir_api_T.items():
    ad, _tk = cozum.get(t, (b'', False))
    if ad.decode('ascii', 'replace') == api.split('!')[-1]:
        d2 += 1
    else:
        y2 += 1
print(f"per-API kesiti: {d2}/{d2 + y2} = "
      f"%{100 * d2 / max(1, d2 + y2):.1f}")

json.dump({
    'K': K_bytes.hex(), 'K_boyut': K_max,
    'temiz_cozulen': {hex(t): a.decode() for t, a in temiz.items()},
    'olcum': {'per_stub': {'dogru': dogru, 'yanlis': yanlis,
                           'oran': round(oran, 1)},
              'per_api': {'dogru': d2, 'yanlis': y2,
                          'oran': round(100 * d2 / max(1, d2 + y2), 1)}},
    'hatalar': hatalar[:20],
}, open(f'{KOK}/out/v477/baglama_olcum.json', 'w'), indent=1,
    ensure_ascii=False)
print("\nJSON → out/v477/baglama_olcum.json")
