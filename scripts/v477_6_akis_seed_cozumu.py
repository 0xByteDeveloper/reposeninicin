#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-6: H4-2b (e) — .idata sürekli akışı = Y66-şifreli isim zinciri mi?

Ö70: decode .idata IAT-dizisi bölgesi TEK SÜREKLİ bayt akışı (16B
pencereler 4'er kaymalı örtüşür). Hipotez: akış = yuva sırasıyla
birleştirilmiş API isimlerinin (NUL sonlu) Y66 anahtar-akışıyla
şifrelenmesi. SEED çözümü:
  - aday-A: i = isim-içi konum (KDF her isimde baştan)
  - aday-B: i = akış-içi global konum
Bilinen-düzmetin (referans isimler — yalnız KDF kırma ölçümü) ile SEED
baytları türetilir; çapraz-tutarlılık skorlanır.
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

idat_p = [b for b in pak_pe.bolumler if b.ad == '.idata'][0]
ic = akislar.get(idat_p.va)
idak_p = bytes(ic[:idat_p.vsz])

# ── özgün descriptor dizisinden SIRALI isim listesi (IAT/OFT yuva sırası)
idat_o = [b for b in orj_pe.bolumler if b.ad == '.idata'][0]
ham_o = orj_veri[idat_o.ham:idat_o.ham + idat_o.rsz]
base = idat_o.va


def rva_oku(rva):
    o = rva - base
    if not (0 <= o <= len(ham_o) - 4):
        return None
    v = struct.unpack_from('<I', ham_o, o)[0]
    # geçerli nameRVA mı (hint/name bölgesine düşüyor) — değilse dur
    return v


# descriptor bul
desc = None
for i in range(0, len(ham_o) - 20, 4):
    oft, ts, fc, nrva, iatrva = struct.unpack_from('<5I', ham_o, i)
    if oft == 0 and nrva == 0:
        continue
    o = nrva - base
    if 0 <= o < len(ham_o) - 12 and b'.dll' in ham_o[o:o + 40]:
        desc = i
        break
print(f"özgün descriptor @ofset {desc}")

isimler = []           # (slot_rva, dll, api)
j = 0
while j < 80:
    oft, ts, fc, nrva, iatrva = struct.unpack_from('<5I', ham_o, desc + j * 20)
    if oft == 0 and nrva == 0 and iatrva == 0:
        break
    o = nrva - base
    dll = b''
    while 0 <= o < len(ham_o) and ham_o[o]:
        dll += ham_o[o:o + 1]
        o += 1
    dll = dll.decode('ascii', 'replace')
    for thunk in (oft, iatrva):
        if not thunk:
            continue
        k = 0
        while True:
            val = rva_oku(thunk + k * 4)
            if not val:
                break
            if not (val & 0x80000000) and not (base < val < base + len(ham_o)):
                break          # geçersiz nameRVA — dizi bitti
            slot = thunk + k * 4
            if val & 0x80000000:
                api = f'#{val & 0xFFFF}'
            else:
                ih = val - base
                api = b''
                while 0 <= ih < len(ham_o) - 3 and ham_o[ih + 2]:
                    api += ham_o[ih + 2:ih + 3]
                    ih += 1
                api = api.decode('ascii', 'replace')
            isimler.append((slot, dll, api))
            k += 1
        if thunk == iatrva:
            break
    j += 1
print(f"sıralı isim: {len(isimler)} · ilk 8: {[x[2] for x in isimler[:8]]}")

# ── OFT dizisinin paketli karşılığı: akış başlangıcı
# Ö65: IAT+OFT dizileri özgün yuva-RVA'larında. OFT ilk dizinin slot'ları.
oft_baslangic = None
j = 0
while True:
    oft, ts, fc, nrva, iatrva = struct.unpack_from('<5I', ham_o, desc + j * 20)
    if oft == 0 and nrva == 0 and iatrva == 0:
        break
    if oft:
        oft_baslangic = oft
        break
    j += 1
print(f"OFT dizisi başlangıcı: {hex(oft_baslangic)} (paketli decode .idata ofseti "
      f"{hex(oft_baslangic - idat_p.va)})")


def rol32(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF


# ── aday-A: isim-içi i (KDF isim başında başlar)
# düzmetin: isimler sırayla; her isim \0 ile
duz = b''.join(api.encode('ascii', 'replace') + b'\0'
               for _s, _d, api in isimler if not api.startswith('#'))
enc = idak_p[oft_baslangic - idat_p.va:
             oft_baslangic - idat_p.va + len(duz)]
print(f"\ndüzmetin {len(duz)} bayt · akış karşılığı {len(enc)} bayt")

# SEED çözümü — aday-A: her isim i=0'dan başlar
seed_bit_oy = {}       # bit konumu → {0: n, 1: n}
cakisma = 0
toplam = 0
for n, (_s, _d, api) in enumerate(isimler):
    if api.startswith('#'):
        continue
    isim = api.encode('ascii', 'replace') + b'\0'
    konum = sum(len(isimler[m][2]) + 1 for m in range(n)
                if not isimler[m][2].startswith('#'))
    for i, pb in enumerate(isim):
        if konum + i >= len(enc):
            break
        eb = enc[konum + i]
        kdf = (eb ^ pb) - i & 0xFF         # = rol32(SEED,i)&0xFF
        # kdf'nin verdiği SEED bit kısıtları
        for b in range(8):
            bit = (i + b) & 31
            deger = (kdf >> b) & 1
            oy = seed_bit_oy.setdefault(bit, {0: 0, 1: 0})
            oy[deger] += 1
        toplam += 1
# tutarlılık: her bit için oybirliği oranı
seed_bits = {}
tutarli = 0
for bit in range(32):
    oy = seed_bit_oy.get(bit, {0: 0, 1: 0})
    toplam_bit = oy[0] + oy[1]
    if toplam_bit:
        seed_bits[bit] = max(oy, key=oy.get)
        if min(oy.values()) == 0:
            tutarli += 1
print(f"aday-A (isim-içi i): {toplam} kısıt · 32 bitten {tutarli}'i çelişkisiz")
seed_a = 0
for bit, v in seed_bits.items():
    seed_a |= v << bit
print(f"  çoğunluk SEED = {hex(seed_a)}")

# doğrulama: aday-A SEED ile tüm akışı çöz
coz = bytearray()
for n, (_s, _d, api) in enumerate(isimler):
    if api.startswith('#'):
        continue
    isim = api.encode('ascii', 'replace') + b'\0'
    konum = sum(len(isimler[m][2]) + 1 for m in range(n)
                if not isimler[m][2].startswith('#'))
    parca = bytes(enc[konum + i] ^ (((rol32(seed_a, i % 32) & 0xFF) + i) & 0xFF)
                  for i in range(len(isim)))
    coz += parca
eslesen = sum(1 for a, b in zip(coz, duz) if a == b)
print(f"  aday-A doğrulama: {eslenen if False else eslesen}/{len(duz)} bayt isabet")

# ── aday-B: global i
seed_bit_oy = {}
for konum in range(len(duz)):
    pb, eb = duz[konum], enc[konum]
    kdf = (eb ^ pb) - konum & 0xFF
    for b in range(8):
        bit = (konum + b) & 31
        oy = seed_bit_oy.setdefault(bit, {0: 0, 1: 0})
        oy[(kdf >> b) & 1] += 1
seed_b = 0
caki_b = 0
for bit in range(32):
    oy = seed_bit_oy.get(bit, {0: 0, 1: 0})
    if oy[0] and oy[1]:
        caki_b += 1
    seed_b |= max(oy, key=oy.get) << bit
print(f"aday-B (global i): çelişkili bit {caki_b}/32 · SEED={hex(seed_b)}")
coz_b = bytes(enc[i] ^ (((rol32(seed_b, i % 32) & 0xFF) + i) & 0xFF)
              for i in range(len(duz)))
es_b = sum(1 for a, b in zip(coz_b, duz) if a == b)
print(f"  aday-B doğrulama: {es_b}/{len(duz)} bayt isabet")

json.dump({'isim_sira': [[hex(s), d, a] for s, d, a in isimler],
           'seed_a': hex(seed_a), 'seed_b': hex(seed_b),
           'isabet_a': eslesen, 'isabet_b': es_b, 'toplam': len(duz)},
          open(f'{KOK}/out/v477/idata_akis_seed.json', 'w'), indent=1)
print("\nJSON → out/v477/idata_akis_seed.json")
