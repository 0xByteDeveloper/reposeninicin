#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-12: H4-2b (k) — terminal-delta ayırt edici: stub'un GERÇEK T'si.

Prensip (v477_3 duyarlılığından): terminal = V_gerçek + K_junk. Aday T
belleği SENTİNEL ile yamanırsa:
  - T gerçekse:  terminal_delta == (SENTİNEL - V)
  - T junk'sa:   terminal değişmez (ya da alakasız değişir)
Yöntem tümüyle referanssızdır — referans yalnız ölçümde.
"""
import json
import random
import sys
import types

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import (referanssız_envanter, vm_bolumu_bul,
                                 kocan_envanteri)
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
oku32_gercek = Bellek_turu.oku32
b.oku32 = types.MethodType(
    lambda self, va: (OKUMA.append((va, 4, oku32_gercek(self, va)))
                      or OKUMA[-1][2]), b)

girisler, _ = referanssız_envanter(pak_pe, akislar)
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

# kayıt T kümesi
import struct
b9 = [x for x in pak_pe.bolumler if x.ad == '.]9M'][0]
ham = pak_veri[b9.ham:b9.ham + b9.rsz]
T_kumesi = set()
i = 0
while i < len(ham) - 12:
    T = struct.unpack_from('<I', ham, i + 8)[0]
    dw2 = struct.unpack_from('<I', ham, i + 4)[0]
    if 0xe8000 <= T < 0xe8000 + 0x9e5cdc and b9.va <= dw2 < b9.va + b9.rsz:
        T_kumesi.add(T)
        i += 12
    else:
        i += 1
print(f"kayıt T kümesi: {len(T_kumesi)}")

SENTINEL = 0xDEADBEEF


def kos(e8_rva, vm_rva, tohum):
    """Tek koşu — deterministik tohum; okuma günlüğü dolu döner."""
    OKUMA.clear()
    rng = random.Random(tohum)
    e = Emulator(b, IB + vm_rva, IB + e8_rva + 5, butce=25000,
                 arguman=rng.getrandbits(32))
    e.kod_alani = kod_alani
    for k in (0, 1, 2, 3, 5, 6, 7):
        e.r[k] = rng.getrandbits(32)
    b.rastgele_doldur(rng)
    try:
        r = e.calis()
    except Exception:
        r = {'durum': 'py'}
    okumalar = set(OKUMA)
    return r, okumalar


hasat = json.load(open(f'{KOK}/out/v477/veri_hasadi.json'))
kt = [h for h in hasat if h['okv_okuma']]
print(f"ölçülecek stub: {len(kt)}")

sonuclar = []
for n, r in enumerate(kt):
    e8 = int(r['e8'], 16)
    g = None
    for gg in girisler:
        if gg['e8_rva'] == e8:
            g = gg
            break
    if g is None:
        continue
    tohum = 0x1234 + e8
    r0, ok0 = kos(e8, g['vm_rva'], tohum)
    if r0['durum'] != 'ret':
        sonuclar.append({'e8': r['e8'], 'api': r['api'], 'yontem': 'ret-degil',
                         'durum': r0['durum'], 'T': None})
        continue
    term0 = r0['eip']
    # adaylar: bu stub'ın okuduğu, kayıt kümesindeki T'ler
    adaylar = sorted({va - IB for (va, boy, v) in ok0
                      if boy == 4 and va - IB in T_kumesi})
    # ayrıca hasattaki okumalar
    for t, v in r['okv_okuma']:
        if int(t, 16) in T_kumesi:
            adaylar.append(int(t, 16))
    adaylar = sorted(set(adaylar))
    gercek_T = None
    for T in adaylar:
        V_eski = b.oku32(IB + T)
        b.yaz32(IB + T, SENTINEL)
        r1, _ = kos(e8, g['vm_rva'], tohum)
        b.yaz32(IB + T, V_eski)
        if r1['durum'] != 'ret':
            continue
        delta = (r1['eip'] - term0) & 0xFFFFFFFF
        beklenen = (SENTINEL - V_eski) & 0xFFFFFFFF
        if delta == beklenen:
            gercek_T = T
            gercek_V = V_eski
            break
    sonuclar.append({'e8': r['e8'], 'api': r['api'],
                     'durum': r0['durum'], 'T': hex(gercek_T) if gercek_T else None,
                     'aday': len(adaylar)})
    if n % 25 == 0:
        print(f"  {n}/{len(kt)} · son: T={hex(gercek_T) if gercek_T else '-'} "
              f"aday={len(adaylar)}")

json.dump(sonuclar, open(f'{KOK}/out/v477/terminal_delta.json', 'w'),
          indent=1, ensure_ascii=False)
bulunan = sum(1 for s in sonuclar if s['T'])
print(f"\nT bulunan: {bulunan}/{len(sonuclar)}")
print("JSON → out/v477/terminal_delta.json")
