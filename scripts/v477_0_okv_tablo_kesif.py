#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-0: H4-2b (a) — .Okv çözümleyici tablosunun deterministik okuma
kestirimi.

Soru: koçan stub'ları .Okv içindeki HANGİ adresleri deterministik olarak
okuyor? (Ö67 tek örnek: 0x445b9f → 0x82a3848d)

Yöntem (determinizm filtresi):
  Her stub 4 kez koşulur — çağıran yazmaçları/yumuşak sayfalar her koşuda
  FARKLI rastgele. Junk okumaları çağıran-yazmaç-aritmetiğinden türediği
  için koşular arası DEĞİŞİR; gerçek yol okumaları (sabit tablo) koşular
  arası TEKRARLANIR → kesişim kümesi = deterministik okuma seti.
  Ardından .Okv okumaları stub'lar arası KÜMELENİR → paylaşılan tablo
  bölgesi; bölge içi yapı (adım/yerleşim) ölçülür.
  Ölçüm-değil-üretim ilkesi (Y458): referans eşleme yalnız kabul
  ölçümünde; keşif yalnız paketli dosyadan okur.
"""
import json
import os
import random
import struct
import sys
import types
from collections import Counter, defaultdict

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import (referanssız_envanter, vm_bolumu_bul,
                                 kocan_envanteri)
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
b, _ = bellek_gorseli(pak_pe, akislar, IB)
kod_alani = (IB + vm.va, IB + vm.va + vm.vsz)
OKV_LO, OKV_HI = IB + vm.va, IB + vm.va + vm.vsz

# ── okuma günlüğü (monkeypatch) ───────────────────────────────────────
OKUMA = []


def _sar(bellek):
    for ad in ('oku8', 'oku16', 'oku32'):
        boy = {'oku8': 1, 'oku16': 2, 'oku32': 4}[ad]
        gercek = getattr(bellek, '_g_' + ad, None)
        if gercek is None:
            gercek = getattr(Bellek_turu, ad)
            setattr(bellek, '_g_' + ad, gercek)

        def uret(gercek=gercek, boy=boy):
            def fn(self, va):
                v = gercek(self, va)
                OKUMA.append((va, boy, v))
                return v
            return fn
        setattr(bellek, ad, types.MethodType(uret(), bellek))


from vmp394.emulatu import Bellek as Bellek_turu  # noqa: E402
_sar(b)

# ── referans eşleme (yalnız KABUL ölçümü) ─────────────────────────────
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

kt = [g for g in girisler if g['kocan_tarzi'] and g['e8_rva'] in ref]
print(f"koçan-tarzı + referanslı: {len(kt)} · izlenecek: 40")

# ── determinizm filtresi: 4 koşu × rastgele çağıran ──────────────────
STUB_SAYI = 40
KOSU = 4
sonuclar = []
t0 = time.time() if (time := __import__('time')) else 0
for g in kt[:STUB_SAYI]:
    koşu_okuma = []
    kosu_durum = []
    for n in range(KOSU):
        rng = random.Random(0xC0FFEE + n * 7919 + g['e8_rva'])
        OKUMA.clear()
        e = Emulator(b, IB + g['vm_rva'], IB + g['e8_rva'] + 5,
                     butce=25000, arguman=rng.getrandbits(32))
        e.kod_alani = kod_alani
        for k in (0, 1, 2, 3, 5, 6, 7):
            e.r[k] = rng.getrandbits(32)
        b.rastgele_doldur(rng)
        try:
            r = e.calis()
        except Exception as ex:
            r = {'durum': 'py', 'hata': repr(ex), 'adim': 0}
        koşu_okuma.append(set(OKUMA))
        kosu_durum.append(r['durum'])
    kes = set.intersection(*koşu_okuma) if koşu_okuma else set()
    okv_kes = sorted((va, boy, v) for (va, boy, v) in kes
                     if OKV_LO <= va < OKV_HI)
    sonuclar.append({
        'e8': hex(g['e8_rva']), 'vm': hex(g['vm_rva']), 'api': ref[g['e8_rva']],
        'durumlar': kosu_durum,
        'det_okuma_toplam': len(kes),
        'okv_okuma': [(hex(va - IB), boy, hex(v)) for va, boy, v in okv_kes],
    })
    print(f"e8={hex(g['e8_rva'])} {ref[g['e8_rva']][:44]:<44} "
          f"durum={kosu_durum[0][:12]:<12} det={len(kes):>4} "
          f".Okv={len(okv_kes)}")

# ── kümeleme: .Okv okuma adresleri stub'lar arası ─────────────────────
ad_sayim = Counter()
ad_deger = defaultdict(Counter)
for s in sonuclar:
    for va, boy, v in s['okv_okuma']:
        ad_sayim[va] += 1
        ad_deger[va][v] += 1
paylasilan = {a: c for a, c in ad_sayim.items() if c >= 2}
print(f"\n.Okv deterministik okuma adresi: {len(ad_sayim)} · "
      f"≥2 stub'ta: {len(paylasilan)}")

bolgeler = []
if ad_sayim:
    sirali = sorted(int(a, 16) for a in ad_sayim)
    bas = once = sirali[0]
    for x in sirali[1:]:
        if x - once > 64:
            bolgeler.append((bas, once))
            bas = x
        once = x
    bolgeler.append((bas, once))
    for lo, hi in bolgeler:
        icinde = [a for a in ad_sayim if lo <= int(a, 16) <= hi]
        print(f"  bölge {hex(lo)}-{hex(hi)}: {len(icinde)} adres")

os.makedirs(f'{KOK}/out/v477', exist_ok=True)
json.dump({
    'stab_sayisi': len(sonuclar),
    'kosu': KOSU,
    'okv_ad_sayim': {a: c for a, c in ad_sayim.items()},
    'okv_ad_deger': {a: dict(v) for a, v in ad_deger.items()},
    'bolgeler': [[hex(lo), hex(hi)] for lo, hi in bolgeler],
    'stublar': sonuclar,
}, open(f'{KOK}/out/v477/okv_deterministik.json', 'w'),
    indent=1, ensure_ascii=False)
print(f"\nJSON → out/v477/okv_deterministik.json")
