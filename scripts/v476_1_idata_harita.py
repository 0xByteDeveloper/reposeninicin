#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V476-1: .idata tam haritası — paketli-decode vs özgün yapı.

Sorular:
  H1) özgün yapı dizilerinin (descriptor/OFT/hint-name/IAT) paketli
      karşılığı plaintext mi, şifreli mi, aynı mı?
  H2) paketli-decode .idata'da ASCII isim var mı? (referanssız isim kaynağı)
  H3) şifreli akışın sınırları nerede (bölge haritası)?
  H4) IAT yuvası düzeni: özgün yuva RVAsı ↔ akış konumu örtüşmesi.
Çıktı: out/v476/idata_harita.json + konsol özeti.
"""
import json
import os
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
pak_pe = PE32(pak_veri)
orj_pe = PE32(orj_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)


def idata_icerik(pe, akislar):
    for b in pe.bolumler:
        if b.ad == '.idata':
            ic = akislar.get(b.va)
            if ic is None:
                ic = pe.veri[b.ham:b.ham + b.rsz]
            ic = bytes(ic)
            if len(ic) < b.vsz:
                ic += b'\x00' * (b.vsz - len(ic))
            return ic, b.va
    raise RuntimeError('.idata yok')


idak_p, va_p = idata_icerik(pak_pe, akislar)
idak_o = orj_veri[0xdb400:0xdb400 + 0x2000]   # özgün .idata ham (rsz 0x2000)
va_o = 0xe4000
print(f"paketli-decode .idata: {len(idak_p)} bayt · özgün: {len(idak_o)} bayt")

# ── H1: özgün yapı dizilerinin paketli karşılığı ─────────────────────
# özgün import dizini (0xe4620) + OFT + IAT + hint/name konumları
d = orj_veri
imp_ham = 0xdba20
descs = []
p = imp_ham
while True:
    oft, ts, fc, nrva, iat_rva, boy = struct.unpack_from('<6I', d, p)
    if nrva == 0 and iat_rva == 0:
        break
    nh = 0xdb400 + (nrva - 0xe4000)
    dll = d[nh:d.index(b'\x00', nh)].decode('ascii', 'replace')
    descs.append((dll, oft, iat_rva, nrva))
    p += 20

print("\nH1: yapı dizileri — özgün içerik vs paketli-decode içerik")
print(f"{'DLL':<28} {'IAT(özgün 12B)':<36} {'IAT(paketli 12B)':<36} aynı?")
toplam_ayni_iat = 0
for dll, oft, iat, nrva in descs:
    off_iat = iat - va_o
    off_oft = oft - va_o
    o_iat = idak_o[off_iat:off_iat + 12]
    p_iat = idak_p[off_iat:off_iat + 12] if off_iat + 12 <= len(idak_p) else b''
    ayni = o_iat == p_iat
    toplam_ayni_iat += 1 if ayni else 0
    print(f"  {dll:<28} {o_iat.hex():<36} {p_iat.hex():<36} {'E' if ayni else 'H'}")

# OFT dizileri: plaintext RVA dizisi mi?
print("\nH1b: OFT dizileri (özgün: isim-RVA'ları; paketli: ?)")
for dll, oft, iat, nrva in descs[:6]:
    off_oft = oft - va_o
    n = 0
    o_vals, p_vals = [], []
    while True:
        t_o = struct.unpack_from('<I', idak_o, off_oft + n * 4)[0]
        t_p = struct.unpack_from('<I', idak_p, off_oft + n * 4)[0] if off_oft + n * 4 + 4 <= len(idak_p) else 0
        if t_o == 0:
            break
        o_vals.append(hex(t_o))
        p_vals.append(hex(t_p))
        n += 1
        if n > 8:
            break
    print(f"  {dll:<28} özgün OFT: {o_vals[:5]} → paketli: {p_vals[:5]}")

# ── H2: ASCII isim taraması (paketli-decode .idata) ──────────────────
print("\nH2: paketli-decode .idata'da ASCII dizgiler (uzunluk≥6):")
import re
isimler = []
for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_@.]{5,40}', idak_p):
    konum = m.start()
    # dword hizalı mı + önünde 00 00 (hint) mi?
    hint = idak_p[konum - 2:konum] == b'\x00\x00' if konum >= 2 else False
    isimler.append((hex(va_p + konum), m.group(0).decode(), hint))
print(f"  toplam: {len(isimler)} · ilk 20:")
for r, s, h in isimler[:20]:
    print(f"    {r:<12} {s!r:<40} hint={h}")

# özgün .idata'daki isimler (karşılaştırma)
isimler_o = [(hex(va_o + m.start()), m.group(0).decode())
             for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_@.]{5,40}', idak_o)]
kume_o = {s for _, s in isimler_o}
kume_p = {s for _, s, _ in isimler}
print(f"  özgün isim sayısı: {len(kume_o)} · paketli-decode: {len(kume_p)}")
print(f"  paketlide olup özgünde olanlar: {len(kume_p & kume_o)}")

# ── H3: bölge haritası — sıfır / ascii / şifreli-görünümlü ────────────
print("\nH3: .idata bölge haritası (4KB ilk parça, 16-bayt sınıflandırma):")


def siniflandir(blok):
    if all(c == 0 for c in blok):
        return 'SIFIR'
    ascii_oran = sum(1 for c in blok if 0x20 <= c < 0x7f or c in (0,)) / len(blok)
    if ascii_oran > 0.8:
        return 'ASCII'
    dw = struct.unpack('<4I', blok)
    if all(x == 0 for x in dw):
        return 'SIFIR'
    if all(0xe4000 <= x < 0xe5f00 for x in dw if x) and sum(1 for x in dw if x) >= 3:
        return 'RVA-DIZI'
    return 'SIFRELI'


harita = []
for off in range(0, len(idak_p), 16):
    sinif = siniflandir(idak_p[off:off + 16])
    harita.append((va_p + off, sinif))
from collections import Counter
print(f"  {dict(Counter(s for _, s in harita))}")

# bölge listesi (ardışık aynı sınıf)
bolge = []
siniflar = [s for _, s in harita]
if siniflar:
    bas = 0
    for i in range(1, len(siniflar) + 1):
        if i == len(siniflar) or siniflar[i] != siniflar[bas]:
            bolge.append((hex(va_p + bas * 16), hex(va_p + i * 16 - 16),
                           siniflar[bas], i - bas))
            bas = i
print(f"  bölge sayısı: {len(bolge)} · ilk 30:")
for b0, b1, s, n in bolge[:30]:
    print(f"    {b0:>10}-{b1:<10} {s:<8} {n:>3} blok")

# ── H4: IAT yuva örtüşmesi ────────────────────────────────────────────
print("\nH4: özgün IAT yuvası konumlarının paketli-decode içeriği (tam liste):")
kayit = []
for dll, oft, iat, nrva in descs:
    off_iat = iat - va_o
    n = 0
    while True:
        t_o = struct.unpack_from('<I', idak_o, off_iat + n * 4)[0]
        if t_o == 0:
            break
        if t_o & 0x80000000:
            ad = f'ordinal_{t_o & 0xFFFF}'
        else:
            nh = 0xdb400 + (t_o - va_o)
            ad = d[nh + 2:d.index(b'\x00', nh + 2)].decode('ascii', 'replace')
        yuva = iat + n * 4
        off = yuva - va_p
        icerik = idak_p[off:off + 8].hex() if off + 8 <= len(idak_p) else 'TAŞMA'
        kayit.append({'dll': dll, 'ad': ad, 'yuva': hex(yuva),
                      'paketli_8b': icerik})
        n += 1
print(f"  toplam yuva: {len(kayit)}")
for k in kayit[:8]:
    print(f"    {k['dll']}!{k['ad']:<32} @{k['yuva']}: {k['paketli_8b']}")

os.makedirs(f'{KOK}/out/v476', exist_ok=True)
json.dump({'harita': [(hex(a), s) for a, s in harita],
           'bolgeler': bolge,
           'isimler_paketli': isimler[:200],
           'isim_sayisi_o': len(kume_o), 'isim_sayisi_p': len(kume_p),
           'iat_ayni': toplam_ayni_iat,
           'yat_kayit': kayit},
          open(f'{KOK}/out/v476/idata_harita.json', 'w'), indent=1)
print("\nJSON → out/v476/idata_harita.json")
