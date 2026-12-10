#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-8: H4-2b (g) — TAM veri hasadı: (API, V-stub, IAT-4B, OFT-4B)
üçlüsü.

  1) 162 koçan-tarzı stub koşulur (3 rastgele-koşu determinizm filtresi)
     → her stub'ın .Okv tablo okuması (adres T, değer V).
  2) Paketli decode .idata: IAT-dizisi ve OFT-dizisi yuvalarındaki
     4-bayt değerler.
  3) Referans isimler (yalnız ÖLÇÜM) ekle → analiz seti.
Çıktı: out/v477/veri_hasadi.json
"""
import json
import random
import struct
import sys
import types
from collections import Counter

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import (referanssız_envanter, vm_bolumu_bul,
                                 kocan_envanteri, iat_slot_tablosu)
from vmp394.emulatu import bellek_gorseli, Emulator, Bellek as Bellek_turu

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
pak_pe = PE32(pak_veri)
orj_pe = PE32(orj_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)
IB = 0x400000
vm = vm_bolumu_bul(pak_pe, akislar)
b, _ = bellek_gorseli(pak_pe, akislar, IB)
kod_alani = (IB + vm.va, IB + vm.va + vm.vsz)
OKV_LO, OKV_HI = IB + vm.va, IB + vm.va + vm.vsz

OKUMA = []
oku8_gercek = Bellek_turu.oku8
oku16_gercek = Bellek_turu.oku16
oku32_gercek = Bellek_turu.oku32
b.oku32 = types.MethodType(
    lambda self, va: (OKUMA.append((va, 4, oku32_gercek(self, va))) or OKUMA[-1][2]), b)
b.oku16 = types.MethodType(
    lambda self, va: (OKUMA.append((va, 2, oku16_gercek(self, va))) or OKUMA[-1][2]), b)
b.oku8 = types.MethodType(
    lambda self, va: (OKUMA.append((va, 1, oku8_gercek(self, va))) or OKUMA[-1][2]), b)

# referans eşleme (ÖLÇÜM)
mt_o = orj_pe.metin_bolumu()
text_o = orj_veri[mt_o.ham:mt_o.ham + mt_o.rsz]
mt_p = pak_pe.metin_bolumu()
text_p = akislar[mt_p.va]
kocanlar, _ko = kocan_envanteri(text_p, text_o, orj_pe, pak_pe)
ref = {}
for k in kocanlar:
    if k['paketli_ayni'] or not k['vm_girisleri']:
        continue
    for v in k['vm_girisleri']:
        ref[v['e8_rva']] = k['api']

girisler, _ = referanssız_envanter(pak_pe, akislar)
kt = [g for g in girisler if g['kocan_tarzi'] and g['e8_rva'] in ref]
print(f"koçan-tarzı + referanslı: {len(kt)}")

V_KAYIT = {}
for n, g in enumerate(kt):
    koşu = []
    for run in range(3):
        rng = random.Random(0xFEED + run * 613 + g['e8_rva'])
        OKUMA.clear()
        e = Emulator(b, IB + g['vm_rva'], IB + g['e8_rva'] + 5,
                     butce=25000, arguman=rng.getrandbits(32))
        e.kod_alani = kod_alani
        for k2 in (0, 1, 2, 3, 5, 6, 7):
            e.r[k2] = rng.getrandbits(32)
        b.rastgele_doldur(rng)
        try:
            e.calis()
        except Exception:
            pass
        koşu.append(set(OKUMA))
    kes = set.intersection(*koşu) if koşu else set()
    okv_kes = sorted((va, boy, v) for (va, boy, v) in kes
                     if OKV_LO <= va < OKV_HI)
    # en sık değerli .Okv okuması
    V_KAYIT[g['e8_rva']] = {
        'api': ref[g['e8_rva']], 'vm': g['vm_rva'],
        'okv': [(va - IB, v) for va, boy, v in okv_kes],
    }
    if n % 20 == 0:
        print(f"  {n}/{len(kt)} …")

# .idata değerleri (IAT + OFT dizileri)
idat_p = [b2 for b2 in pak_pe.bolumler if b2.ad == '.idata'][0]
ic = akislar[idat_p.va]
idak = bytes(ic[:idat_p.vsz])
IAT = iat_slot_tablosu(orj_pe)          # slot_rva → isim (OFT+IAT karışık)
idat_o = [b2 for b2 in orj_pe.bolumler if b2.ad == '.idata'][0]
ham_o = orj_veri[idat_o.ham:idat_o.ham + idat_o.rsz]
base_o = idat_o.va

# IAT-dizisi slotları ve OFT-dizisi slotları ayrı ayrı (özgün DD[1]'den)
pe_off = struct.unpack_from('<I', orj_veri, 0x3c)[0]
dd1_rva = struct.unpack_from('<I', orj_veri, pe_off + 0x18 + 0x68)[0]
desc = dd1_rva - base_o
print(f"özgün DD[1] descriptor @ofset {desc} (RVA {hex(dd1_rva)})")
iat_slotlar, oft_slotlar = {}, {}
j = 0
while True:
    oft, ts, fc, nrva, iatrva = struct.unpack_from('<5I', ham_o, desc + j * 20)
    if oft == 0 and nrva == 0 and iatrva == 0:
        break
    for dizi, hedef in ((oft_slotlar, oft), (iat_slotlar, iatrva)):
        k2 = 0
        while True:
            rva = hedef + k2 * 4
            o = rva - base_o
            if not (0 <= o <= len(ham_o) - 4):
                break
            val = struct.unpack_from('<I', ham_o, o)[0]
            if val == 0:
                break
            dizi[rva] = val
            k2 += 1
    j += 1
print(f"\nözgün IAT-dizisi yuvası: {len(iat_slotlar)} · OFT: {len(oft_slotlar)}")

kayit = []
for e8, bilgi in V_KAYIT.items():
    ad = bilgi['api']
    satir = {'e8': hex(e8), 'api': ad, 'vm': hex(bilgi['vm']),
             'okv_okuma': [[hex(t), hex(v)] for t, v in bilgi['okv']]}
    # IAT/OFT değerleri: isimden slot bul (OFT dizisinde ara)
    for dizi_ad, dizi in (('oft', oft_slotlar), ('iat', iat_slotlar)):
        eslesen = [r for r, val in dizi.items()
                   if r in IAT and IAT[r] == ad]
        for r in eslesen[:1]:
            off = r - idat_p.va
            satir[f'{dizi_ad}_slot'] = hex(r)
            satir[f'{dizi_ad}_deger'] = hex(struct.unpack_from('<I', idak, off)[0])
    kayit.append(satir)

json.dump(kayit, open(f'{KOK}/out/v477/veri_hasadi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f"\n{len(kayit)} kayıt → out/v477/veri_hasadi.json")
dolu_v = sum(1 for r in kayit if r['okv_okuma'])
dolu_oft = sum(1 for r in kayit if 'oft_deger' in r)
dolu_iat = sum(1 for r in kayit if 'iat_deger' in r)
print(f"V'si olan: {dolu_v} · OFT değeri olan: {dolu_oft} · IAT: {dolu_iat}")
