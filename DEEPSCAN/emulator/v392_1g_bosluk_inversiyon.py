#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V392-1g: BOŞLUK-BÖLGESİ İNVERSİYONU — terminal tablo okumalarıyla korele
blob adreslerinin (isim blob'larından uzak boşluklar) çevresinde:
  1) MOB-SEED taraması (kontrol — eskiden de taranmıştı, boş çıkmalı)
  2) SÖZLÜK İNVERSİYONU: her ofset × her isim → tutarlı SEED var mı?
     (KDF altında HERHANGİ bir tohumla gerçek isim çözülüyorsa burada
      ikinci-mekanizma isimleri var demektir)
  3) 16-bit mini-dispatch KDF varyantı (D1-D5 ailesi) denemesi
"""
import json, struct, re
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
BASE = 0x10000000
M32 = 0xFFFFFFFF

def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        r1_off, r1_sz, r1_rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress

def va2off(va):
    return r1_off + (va - BASE - r1_rva)

# sözlük
gurultu_isimleri = set()
isimler = []
for satir in open('/home/z/my-project/download/mob_sifreli_isim_tablosu_cozuldu.txt'):
    if satir.startswith('0x'):
        p = satir.split()
        isimler.append((p[0], p[1]))
        if 'GÜRÜLTÜ' in satir:
            gurultu_isimleri.add(p[1])
sozluk = set(nm for _, nm in isimler if nm not in gurultu_isimleri)
sozluk.update(json.load(open('/home/z/my-project/download/sing_import_manifesti.json'))
              .get('manifest', {}).get('(başlangıç/loader)', []) if False else [])
# el listesi ekle
for ek in ('Sleep GetDC MessageBoxA MessageBoxW GetLastError SetLastError rand srand time'
           ' malloc free memcpy strlen ExitProcess GetTickCount').split():
    sozluk.add(ek)
sozluk = sorted(s for s in sozluk if 3 <= len(s) <= 60)
print(f"sözlük: {len(sozluk)}")

def seed_tersine_coz(enc, plain):
    L = len(plain)
    bits = {}
    for i in range(L + 1):
        p = plain[i] if i < L else 0
        if i >= len(enc):
            return None, 32
        k = ((p ^ enc[i]) - i) & 0xFF
        r = i % 32
        for b in range(8):
            bitno = (b - r) % 32
            v = (k >> b) & 1
            if bitno in bits:
                if bits[bitno] != v:
                    return None, 32
            else:
                bits[bitno] = v
    return sum(v << j for j, v in bits.items()), 32 - len(bits)

# hedef boşluk merkezleri (tablo okumalarıyla korele)
MERKEZLER = [0x10615620, 0x10747430, 0x10ba7fc0]
YARIPENCERE = 384

print("\n=== 1) MOB-SEED kontrol taraması (pencere içi) ===")
KEY = bytes(((rol32(SEED, i) & 0xFF) + i) & 0xFF for i in range(280))
for m in MERKEZLER:
    o0 = va2off(m - YARIPENCERE)
    pencere = data[o0:va2off(m + YARIPENCERE)]
    hit = 0
    for off in range(len(pencere) - 8):
        out = bytearray()
        ok = True
        for i in range(64):
            d = KEY[i] ^ pencere[off + i]
            if d == 0:
                break
            if not (0x20 < d < 0x7f):
                ok = False
                break
            out.append(d)
        if ok and len(out) >= 4:
            hit += 1
    print(f"  {hex(m)}: {hit} aday (beklenen: gürültü ~1-3)")

print("\n=== 2) SÖZLÜK İNVERSİYONU (her ofset × her isim) ===")
toplam_isabet = []
for m in MERKEZLER:
    o0 = va2off(m - YARIPENCERE)
    pencere = data[o0:va2off(m + YARIPENCERE)]
    isabet = []
    for off in range(len(pencere) - 16):
        enc = pencere[off:off + 64]
        for ad in sozluk:
            if len(ad) + 1 > len(enc):
                continue
            s, serbest = seed_tersine_coz(enc, ad.encode())
            if s is None:
                continue
            # tam doğrulama
            d_list = bytearray()
            bozuk = False
            for i in range(63):
                d = (((rol32(s, i) & 0xFF) + i) & 0xFF) ^ enc[i]
                if d == 0:
                    break
                if not (0x20 < d < 0x7f):
                    bozuk = True
                    break
                d_list.append(d)
            if not bozuk and d_list and bytes(d_list).decode('latin-1') == ad:
                isabet.append((hex(m - YARIPENCERE + off), ad, hex(s), serbest))
    print(f"  {hex(m)}: {len(isabet)} isabet")
    for x in isabet[:10]:
        print(f"     {x[0]} → {x[1]!r} SEED={x[2]} (serbest {x[3]} bit)")
    toplam_isabet.extend(isabet)

print(f"\nTOPLAM inversiyon isabeti: {len(toplam_isabet)}")
if toplam_isabet:
    print("SEED dağılımı:", Counter(x[2] for x in toplam_isabet).most_common(8))

# ---- 3) boşluk bölgelerinin yapısal analizi ----
print("\n=== 3) BOŞLUK BÖLGELERİ YAPI ===")
for m in MERKEZLER:
    o0 = va2off(m - 64)
    parca = data[o0:o0 + 128]
    print(f"  {hex(m)} çevresi:")
    for i in range(0, 128, 32):
        print(f"    {hex(m - 64 + i)}: " + ' '.join(f'{b:02x}' for b in parca[i:i+32]))
    # 00-önek yapı sayısı
    n0 = sum(1 for i in range(1, 128) if parca[i-1] == 0)
    print(f"    00-önekli konum sayısı: {n0}/127")

json.dump({'v392_1g': {'inversiyon_isabet': toplam_isabet,
                       'pencere_merkezleri': [hex(m) for m in MERKEZLER]}},
          open('/home/z/my-project/work/v380/v392_1g_sonuc.json', 'w'), ensure_ascii=False, indent=1)
print("\n→ work/v380/v392_1g_sonuc.json")
