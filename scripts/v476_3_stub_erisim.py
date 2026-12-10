#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V476-3: H4-adım-2 — stub gerçek-yol izleme, tam bellek erişim günlüğü.

Soru: her koçan stub'u ÇALIŞMA-ZAMANINDA hangi bellek alanını okuyor?
  - .idata (0xe4000-0xe6000): IAT yuvası kanalı?
  - .x'    (0xace000-0xace2b4): kalıcı-IAT kanalı?
  - .]9M   (0xacf000+): gizli tablo?
Yöntem: Bellek sınıfına okuma-günlüğü (read hook) — her oku8/16/32 kayıt
altında; koçan başına erişim listesi + terminal formu + kimlik yazmaçlar.
"""
import json
import os
import struct
import sys
from collections import Counter

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import referanssız_envanter, vm_bolumu_bul
from vmp394 import emulatu
from vmp394.emulatu import bellek_gorseli, Emulator

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
pak_pe = PE32(pak_veri)
orj_pe = PE32(orj_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)
IB = 0x400000

girisler, ozet = referanssız_envanter(pak_pe, akislar)
vm = vm_bolumu_bul(pak_pe, akislar)
b, _IB2 = bellek_gorseli(pak_pe, akislar, IB)
kod_alani = (IB + vm.va, IB + vm.va + vm.vsz)

# ── okuma günlüğü: Bellek.oku32 monkeypatch ───────────────────────────
OKUMA_LOG = []


def oku32_log(self, va):
    v = self._oku32_gercek(va)
    OKUMA_LOG.append((va, 4, v, self.eip_simdiki if hasattr(self, 'eip_simdiki') else 0))
    return v


def oku8_log(self, va):
    v = self._oku8_gercek(va)
    OKUMA_LOG.append((va, 1, v, 0))
    return v


b._oku32_gercek = b.oku32.__get__(b, type(b))
b._oku8_gercek = b.oku8.__get__(b, type(b))
import types
b.oku32 = types.MethodType(oku32_log, b)
b.oku8 = types.MethodType(oku8_log, b)

# ── koçan seçimi: ilk 12 koçan-tarzı ──────────────────────────────────
kt = [g for g in girisler if g['kocan_tarzi']]
print(f"koçan-tarzı: {len(kt)} · izlenecek: 12")

# özgün .text koçan eşlemesi (KABUL ölçümü için — yöntem okumaz)
from vmp394.asama_devirt import kocan_envanteri
mt_o = orj_pe.metin_bolumu()
text_o = orj_veri[mt_o.ham:mt_o.ham + mt_o.rsz]
mt_p = pak_pe.metin_bolumu()
text_p = akislar[mt_p.va]
kocanlar, _ = kocan_envanteri(text_p, text_o, orj_pe, pak_pe)
ref = {}
for k in kocanlar:
    if k['paketli_ayni'] or not k['vm_girisleri']:
        continue
    for v in k['vm_girisleri']:
        ref[v['e8_rva']] = k['api']

ALANLAR = [(0xe4000, 0xe6000, '.idata'), (0xace000, 0xace2b4, ".x'"),
           (0xacf000, 0x1cd5d50, '.]9M'), (0xe8000, 0xacdcdc, '.Okv'),
           (0x1000, 0xb9000, '.text'), (0xb9000, 0xdc000, '.rdata'),
           (0xdc000, 0xe4000, '.data')]


def alan_adi(va):
    for lo, hi, ad in ALANLAR:
        if lo <= va - IB < hi:
            return ad
    return '?'


sonuclar = []
for g in kt[:12]:
    OKUMA_LOG.clear()
    e = Emulator(b, IB + g['vm_rva'], IB + g['e8_rva'] + 5, butce=20000)
    e.kod_alani = kod_alani
    try:
        r = e.calis()
    except Exception as ex:
        r = {'durum': 'py', 'hata': repr(ex)}
    # erişimleri sınıfla
    erisim = Counter()
    ornek = {}
    for va, boy, v, _ in OKUMA_LOG:
        ad = alan_adi(va)
        erisim[ad] += 1
        ornek.setdefault(ad, []).append((hex(va - IB), hex(v)))
    s = {'e8': hex(g['e8_rva']), 'vm': hex(g['vm_rva']),
         'api': ref.get(g['e8_rva']),
         'durum': r.get('durum'), 'adim': r.get('adim'),
         'vip': hex(r['vip_aday']) if r.get('vip_aday') is not None else None,
         'vip_slot': hex(r['vip_slot']) if r.get('vip_slot') else None,
         'kimlik': [(a, hex(v), lk) for a, v, lk in r.get('kimlik_yazmaclar', [])],
         'erisim': dict(erisim), 'ornek': {k: v[:6] for k, v in ornek.items()}}
    sonuclar.append(s)
    print(f"\n== e8={hex(g['e8_rva'])} vm={hex(g['vm_rva'])} API={ref.get(g['e8_rva'])} ==")
    print(f"   durum={r.get('durum')} adım={r.get('adim')} vip={s['vip']} slot={s['vip_slot']}")
    print(f"   erisim: {dict(erisim)}")
    for ad, ornekler in ornek.items():
        if ad in ('.idata', ".x'", '.]9M'):
            print(f"   {ad} okuma: {ornekler[:8]}")
    if s['kimlik']:
        print(f"   kimlik: {s['kimlik'][:4]}")

os.makedirs(f'{KOK}/out/v476', exist_ok=True)
json.dump(sonuclar, open(f'{KOK}/out/v476/stub_erisim.json', 'w'),
          indent=1, ensure_ascii=False)
print("\nJSON → out/v476/stub_erisim.json")
