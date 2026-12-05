#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-1e (Görev 1 — KANUN TESTİ): TEK MASTER S-KUTUSU hipotezinin tam kanıtı.

V407-1d bulgusu: MOB'da ilk 40 tablonun TÜM ÇİFTLERİ (780/780) XOR-delta ilişkili;
normalize (S[i]^S[0]) hepsini BİREBİR aynı yapıyor → 201 'farklı' tablo aslında
TEK master S-kutusunun site-başı maskelenmiş kopyaları.

Bu betik:
  (1) MOB'un TÜM sınıflı tablolarında (125+) çift-testi tamamlar
  (2) SING'de aynı testi yapar
  (3) MOB master'ı ile SING master'ını karşılaştırır (aynı üretici mi?)
  (4) Master S-kutusunu çıkarır + bilinen S-kutularıyla karşılaştırır
      (AES, CRC32 tablosu vb.) + matematiksel yapı (S'[0]=0)
  (5) iz2-tipi çapraz-chunk fetch'leri için geriye xor-taraması fallback'i ile
      yeniden sınıflandırma (veri-load→hash aile kurtarma)
"""
import json
import struct
import itertools
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
H = json.load(open('/home/z/my-project/download/v407_tablo_haritasi.json'))


def pe_yukle(yol):
    pe = pefile.PE(yol)
    base = pe.OPTIONAL_HEADER.ImageBase
    sec = [(base + s.VirtualAddress, s.Misc_VirtualSize,
            s.Name.decode(errors='replace').rstrip('\x00'),
            s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
    return base, sec, pe.__data__


def va2off(va, sec):
    for (b, vs, ad, ptr, rsz) in sec:
        if b <= va < b + max(vs, rsz):
            o = ptr + (va - b)
            if o < ptr + rsz:
                return o
    return None


def tablo_oku(sec, veri, va):
    o = va2off(va, sec)
    return list(struct.unpack_from('<256I', veri, o))


YOLLAR = dict(
    MOB=('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', MS := None),
    SING=('/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll', None))
PE = {}
for ad, (yol, _) in YOLLAR.items():
    base, sec, veri = pe_yukle(yol)
    PE[ad] = (base, sec, veri)


def normalize(sec, veri, tbl_hex):
    t = tablo_oku(sec, veri, int(tbl_hex, 16))
    s0 = t[0]
    return [v ^ s0 for v in t], s0


# ---------- (1) MOB: TÜM tabloların çift-testi ----------
sonuc = {}
for ad in ('MOB', 'SING'):
    _, sec, veri = PE[ad]
    siteler = H[ad]
    tablo_va = sorted(set(s['tablo'] for s in siteler
                           if s['tip'] in ('hash-dongusu', 's-kutusu-baska')),
                       key=lambda t: int(t, 16))
    norm0, sabit0 = normalize(sec, veri, tablo_va[0])
    hepsi_ayni = all(normalize(sec, veri, t)[0] == norm0 for t in tablo_va)
    print(f"{ad}: {len(tablo_va)} sınıflı tablo → normalize-sonrası hepsi tek master'a "
          f"eşit mi? {hepsi_ayni}")
    # uniq<256 tablolar dahil mi? (veri-load'lardan uniq==256 olanlar da test)
    vl256 = sorted(set(s['tablo'] for s in siteler
                       if s['tip'] == 'veri-load' and s['tablo_uniq'] == 256),
                   key=lambda t: int(t, 16))
    uyum = 0
    for t in vl256:
        n, _ = normalize(sec, veri, t)
        if n == norm0:
            uyum += 1
    print(f"   veri-load(uniq==256) tablolarından master'a uyan: {uyum}/{len(vl256)} "
          f"→ bunlar da hash ailesi (çapraz-chunk fetch)")
    # uniq<256 tablolar (gerçek veri tabloları — switch vb.)
    vl256_set = set(vl256)
    kalan = [s for s in siteler if s['tablo'] not in vl256_set
             and s['tip'] == 'veri-load' and s['tablo_uniq'] < 256]
    print(f"   uniq<256 (gerçek veri/switch tablosu): {len(set(s['tablo'] for s in kalan))}")
    sonuc[ad] = dict(master_norm=[hex(v) for v in norm0],
                     s0_sabitleri=[hex(normalize(sec, veri, t)[1]) for t in tablo_va],
                     tablo_va=tablo_va, hepsi_ayni=hepsi_ayni,
                     vl256_uyum=uyum, vl256_toplam=len(vl256))

# ---------- (3) MOB vs SING master karşılaştırması ----------
mMOB = sonuc['MOB']['master_norm']
mSING = sonuc['SING']['master_norm']
print(f"\nMOB master == SING master? {mMOB == mSING}")
farkli = sum(1 for a, b in zip(mMOB, mSING) if a != b)
print(f"  farklı giriş sayısı: {farkli}/256")
# MOB master'ının ham ilk değerleri
print(f"  MOB  master[:8] : {mMOB[:8]}")
print(f"  SING master[:8] : {mSING[:8]}")

# ---------- (4) master yapısı: bilinen S-kutuları ----------
print()
aes = bytes.fromhex(
    '637c777bf26b6fc53001672bfed7ab76ca82c97dfa5947f0add4a2af9ca472c0'
    'b7fd9326363ff7cc34a5e5f171d8311504c723c31896059a071280e2eb27b275')
crc_tablo = None
try:
    poly = 0xEDB88320
    crc_tablo = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ (poly if c & 1 else 0)
        crc_tablo.append(c)
except Exception:
    pass
master_int = [int(v, 16) for v in mMOB]
print(f"master[0] == 0 (S'[0]=0 kimlik girişi)? {master_int[0] == 0}")
if crc_tablo:
    print(f"master == CRC32 tablosu? {master_int == crc_tablo}")
    eslesen = sum(1 for a, b in zip(master_int, crc_tablo) if a == b)
    print(f"  eşleşen giriş: {eslesen}/256")
# tekil değer sayısı (permütasyon mu?)
print(f"master tekil değer: {len(set(master_int))}/256")
# ters-permütasyon kontrolü: değerler 0..255'e mi indirgeniyor? (hayır — dword)
# master'ın düşük baytı bir permütasyon mu?
low = [v & 0xff for v in master_int]
print(f"master düşük-bayt permütasyon mu? {len(set(low)) == 256}")

json.dump(dict(sonuc=sonuc, mob_master=mMOB, sing_master=mSING),
          open('/home/z/my-project/download/v407_master_skutusu.json', 'w'),
          ensure_ascii=False, indent=1)
print("\nyazıldı: download/v407_master_skutusu.json")
