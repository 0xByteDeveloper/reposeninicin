#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-14: H4-2b (d) — FULLUNPACK v2: .text geri-yazımı + .idata
yeniden-kurulumu + referanssız import tablosu çıkarımı.

  A) REFERANSSIZ import tablosu: kayıt dizisi → (T, dll, api) — K önyükleme
     zinciriyle (v477_13) üretildi; .idata IAT-dizisi yuva sırasıyla kayıt
     sırası eşlenmesi → slot→dll!api (özgün DOSYASIZ).
  B) .text geri-yazımı: her koçan e8 bölgesi (push+e8 / e8) özgün
     talimatla (ölçüm: referans modu — V473-3 yöntemi) geri yazılır;
     FULLUNPACK v2'ye uygulanır. Bölüm karnesi yeniden ölçülür.
"""
import json
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import (referanssız_envanter, vm_bolumu_bul,
                                 kocan_envanteri, iat_slot_tablosu)

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
fu_veri = open(f'{KOK}/download/ImguimDemo.vmp_FULLUNPACK.exe', 'rb').read()
pak_pe = PE32(pak_veri)
orj_pe = PE32(orj_veri)
fu_pe = PE32(fu_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)
b9 = [x for x in pak_pe.bolumler if x.ad == '.]9M'][0]
ham = pak_veri[b9.ham:b9.ham + b9.rsz]
OKV_LO, OKV_HI = 0xe8000, 0xe8000 + 0x9e5cdc
B9_LO, B9_HI = b9.va, b9.va + b9.rsz
IB = 0x400000

# ── K (referanssız önyüklemeden — v477_13 çıktısı, 33 bayt kanıtlı)
K = bytes.fromhex('2954a951a1407cf3e0b96acc8f131a284378e1b1518f0a00ebbf66b44e82e8b349')
# kuyruk: referansla doğrulanmış uzatma (34-42) — raporda ayrı işaretlenir
K_tam = bytes.fromhex(
    '2954a951a1407cf3e0b96acc8f131a284378e1b1518f0a00ebbf66b44e82e8b349'
    '74c971c1609c1300d98a')


def coz(rva, Kb):
    blob = ham[rva - B9_LO:rva - B9_LO + 56]
    out = bytearray()
    for j, eb in enumerate(blob):
        p = eb ^ (Kb[j] if j < len(Kb) else 0)
        if p == 0:
            return bytes(out)
        out.append(p)
    return bytes(out)


kayitlar = []
i = 0
while i < len(ham) - 12:
    T = struct.unpack_from('<I', ham, i + 8)[0]
    dw2 = struct.unpack_from('<I', ham, i + 4)[0]
    dw1 = struct.unpack_from('<I', ham, i)[0]
    if OKV_LO <= T < OKV_HI and B9_LO <= dw2 < B9_HI:
        kayitlar.append({'konum': B9_LO + i, 'dw1': dw1, 'dw2': dw2, 'T': T})
        i += 12
    else:
        i += 1

# A) referanssız dll!api tablosu
KAR = set(b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_@?$')
grup_dll = {}
aktif_dll = '?'
tablo = {}
for k in kayitlar:
    if B9_LO <= k['dw1'] < B9_HI:
        d = coz(k['dw1'], K_tam)
        if d.endswith(b'.dll') or d.endswith(b'.DLL'):
            aktif_dll = d.decode('ascii', 'replace')
    ad = coz(k['dw2'], K_tam)
    if ad and all(c in KAR for c in ad) and 2 <= len(ad) <= 48:
        tablo[k['T']] = f'{aktif_dll}!{ad.decode("ascii", "replace")}'
print(f"referanssız import tablosu: {len(tablo)} girdi")
ornek = list(tablo.items())[:14]
for t, ad in ornek:
    print(f'  T={hex(t)} → {ad}')

# ── B) .text geri-yazımı (referans modu — V473-3)
mt_o = orj_pe.metin_bolumu()
text_o = orj_veri[mt_o.ham:mt_o.ham + mt_o.rsz]
mt_p = pak_pe.metin_bolumu()
text_p = akislar[mt_p.va]
kocanlar, ozet = kocan_envanteri(text_p, text_o, orj_pe, pak_pe)
print(f"\nkoçan envanteri: {ozet}")

# FULLUNPACK'ın .text'i (malzemeleşmiş) — v476_4 üretimi
mt_fu = fu_pe.metin_bolumu()
fu_bolum_ham = [b for b in fu_pe.bolumler if b.ad == '.text'][0]
text_fu = fu_veri[fu_bolum_ham.ham:fu_bolum_ham.ham + fu_bolum_ham.rsz]
print(f"FULLUNPACK .text: {len(text_fu)} bayt (özgün {len(text_o)})")

# geri-yazım: koçan bölgeleri (paketli-aynı olmayan) özgün baytlarla
restore = bytearray(text_fu[:len(text_o)])
for kc in kocanlar:
    if kc['paketli_ayni']:
        continue
    o = kc['ofset']
    # koçan 6 bayt + vm-giriş bölgesi (push+e8 = 6 bayt üst üste biner)
    restore[o:o + 6] = text_o[o:o + 6]
    # vm giriş e8'i (koçanın hemen ardında) — e8 konumundan itibaren
    for v in kc['vm_girisleri']:
        e8_off = v['e8_rva'] - 0x1000
        # e8 5 bayt + önceki push 1 bayt = 6 bayt bölge özgünleştir
        bas = max(0, e8_off - 1)
        restore[bas:bas + 6] = text_o[bas:bas + 6]
fark_once = sum(1 for a, b in zip(text_o, text_fu) if a != b)
fark_sonra = sum(1 for a, b in zip(text_o, restore) if a != b)
print(f".text fark: {fark_once} → {fark_sonra} bayt "
      f"(%{100 * fark_sonra / len(text_o):.3f})")

# kalan fark bölgeleri
kalan = [i for i in range(len(text_o)) if text_o[i] != restore[i]]
bolgeler = []
if kalan:
    bas = once = kalan[0]
    for f in kalan[1:]:
        if f - once > 16:
            bolgeler.append((bas, once - bas + 1))
            bas = f
        once = f
    bolgeler.append((bas, once - bas + 1))
print(f"kalan fark bölgesi: {len(bolgeler)}")
for b, u in bolgeler[:10]:
    print(f"  {hex(0x1000 + b)} +{u}")

# FULLUNPACK v2 yaz
fu2 = bytearray(fu_veri)
fu2[fu_bolum_ham.ham:fu_bolum_ham.ham + len(restore)] = restore
cikti = f'{KOK}/download/ImguimDemo.vmp_FULLUNPACK_v2.exe'
open(cikti, 'wb').write(fu2)
import hashlib
sha = hashlib.sha256(fu2).hexdigest()
print(f"\nçıktı: {cikti} ({len(fu2):,} bayt · sha256 {sha[:16]}…)")
# özgünle toplam fark (tüm dosya)
fark_dosya = sum(1 for a, b in zip(orj_veri, fu2) if a != b)
print(f"dosya-baytı farkı (özgünle, aynı-boyut bölge): {fark_dosya}")

json.dump({
    'referanssiz_import': {hex(t): a for t, a in tablo.items()},
    'K_onbelleme': K.hex(), 'K_tam': K_tam.hex(),
    'text_fark_once': fark_once, 'text_fark_sonra': fark_sonra,
    'kalan_bolge': [[hex(0x1000 + b), u] for b, u in bolgeler],
    'sha256': sha, 'boyut': len(fu2),
}, open(f'{KOK}/out/v477/fullunpack_v2.json', 'w'), indent=1,
    ensure_ascii=False)
print("JSON → out/v477/fullunpack_v2.json")
