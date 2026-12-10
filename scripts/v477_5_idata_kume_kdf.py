#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-5: H4-2b (d) — .idata 16-bayt kümeleri × Y66 isim-KDF testi.

Hipotez: paketli .idata'daki kümeler (özgün IAT yuva RVA'larında) Y66
formülüyle şifrelenmiş API isimleri: enc[i] = dec[i] ^ ((rol32(SEED,i)&0xFF)+i).
Referans isimlerle (ölçüm) SEED bayt-0/bayt-1 tutarlılığı test edilir:
  SEED[0] = enc[0] ^ dec[0]  (i=0)
  SEED[1] = (enc[8] ^ dec[8]) - 8  (uzun isimlerde i=8)
Tutarlıysa SEED[2..3] 2^16 tarama + ASCII geçerliliğiyle kapatılır.
"""
import json
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import iat_slot_tablosu

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
pak_pe = PE32(pak_veri)
orj_pe = PE32(orj_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)

# paketli decode .idata içeriği
idat_p = [b for b in pak_pe.bolumler if b.ad == '.idata'][0]
ic = akislar.get(idat_p.va)
idak_p = bytes(ic[:idat_p.vsz]) if ic and len(ic) >= idat_p.vsz else \
    bytes(ic or b'') + b'\x00' * (idat_p.vsz - len(ic or b''))
print(f"decode .idata: {len(idak_p)} bayt")

# özgün IAT yuva tablosu (ölçüm): slot_rva → dll!api
IAT = iat_slot_tablosu(orj_pe)
print(f"özgün IAT yuvası: {len(IAT)}")


def rol32(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF


def kdf_bayt(seed, i):
    return ((rol32(seed, i % 32) & 0xFF) + i) & 0xFF


# her yuva: paketli küme içeriği + özgün isim (ölçüm)
ornek = []
for slot_rva, ad in sorted(IAT.items()):
    off = slot_rva - idat_p.va
    if not (0 <= off <= len(idak_p) - 16):
        continue
    kume = idak_p[off:off + 16]
    api = ad.split('!')[-1]
    ornek.append((slot_rva, ad, api, kume))

print(f"16+ bayt ölçülebilir yuva: {len(ornek)}\n")
print("yuva     API (ölçüm)                        küme[0:16]")
seed0_aday, seed1_aday = {}, {}
for slot_rva, ad, api, kume in ornek[:40]:
    print(f"{hex(slot_rva):>8} {ad:<38} {kume.hex(' ')}")
    # SEED bayt testi — isim NUL'suz ASCII, küme i=0 ve i=8
    if len(api) >= 1 and api[0].isalpha():
        s0 = (kume[0] ^ ord(api[0])) & 0xFF
        seed0_aday[s0] = seed0_aday.get(s0, 0) + 1
    if len(api) >= 9 and api[8].isalpha():
        s1 = ((kume[8] ^ ord(api[8])) - 8) & 0xFF
        seed1_aday[s1] = seed1_aday.get(s1, 0) + 1

print("\nSEED[0] adayları (i=0 tutarlılığı):",
      sorted(seed0_aday.items(), key=lambda x: -x[1])[:6])
print("SEED[1] adayları (i=8 tutarlılığı):",
      sorted(seed1_aday.items(), key=lambda x: -x[1])[:6])

# Tam-küre tarama: TÜM kümelerde i=0 için isim-başlangıç baytı [A-Za-z_]
# beklentisiyle SEED[0] oylaması (referanssız yaklaşımın habercisi)
oy = {}
for slot_rva, ad, api, kume in ornek:
    for c in range(0x41, 0x5B) | range(0x61, 0x7B) | {0x5F}:
        s0 = (kume[0] ^ c) & 0xFF
        oy[s0] = oy.get(s0, 0) + 1
print("\nreferanssız i=0 oy dağılımı (en yüksek 8):",
      sorted(oy.items(), key=lambda x: -x[1])[:8])

json.dump({'yuva_sayisi': len(ornek),
           'ornek': [[hex(s), a, k.hex()] for s, a, _p, k in ornek[:60]],
           'seed0_oy': seed0_aday, 'seed1_oy': seed1_aday},
          open(f'{KOK}/out/v477/idata_kume_testi.json', 'w'), indent=1)
