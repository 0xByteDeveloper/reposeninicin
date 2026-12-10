#!/usr/bin/env python3
# v475_3_saflik_olcumu.py — H4 kabul ölçümü: terminal küme saflığı vs referans
# Hipotez: deterministik tek-yol emülasyonun terminal ret-hedefi (ya da
# duruş imzası) koçan-başına sabit → aynı API'nin koçanları aynı kümede.
# Ölçüm: küme saflığı + ayrışması, referans eşlemesine karşı.
import sys, os, struct, json
from collections import Counter, defaultdict
sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import (referanssız_envanter, vm_bolumu_bul,
                                 kocan_envanteri)
from vmp394.emulatu import bellek_gorseli, Emulator

KOK = '/home/z/my-project'
pak_veri = open(os.path.join(KOK, 'work/vmpliproje/ImguimDemo.vmp.exe'), 'rb').read()
orj_veri = open(os.path.join(KOK, 'work/vmpliproje/ImguimDemo.exe'), 'rb').read()
pak_pe = PE32(pak_veri)
orj_pe = PE32(orj_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)

# referans eşlemesi: koçan → API (V473 yöntemi)
mt_o = orj_pe.metin_bolumu()
text_o = orj_veri[mt_o.ham:mt_o.ham + mt_o.rsz]
mt_p = pak_pe.metin_bolumu()
text_p = akislar[mt_p.va]
kocanlar, ozet = kocan_envanteri(text_p, text_o, orj_pe, pak_pe)
print(f"referans koçan: {ozet['gecerli_slotlu']} · VM-yönelen: {ozet['vm_yonlenen']}")

# e8_rva → API eşlemesi (referanslı)
ref = {}
for k in kocanlar:
    if k['paketli_ayni'] or not k['vm_girisleri']:
        continue
    for v in k['vm_girisleri']:
        ref[v['e8_rva']] = k['api']
print(f"e8→API referans satırı: {len(ref)}")

girisler, _ = referanssız_envanter(pak_pe, akislar)
vm = vm_bolumu_bul(pak_pe, akislar)
b, IB = bellek_gorseli(pak_pe, akislar)
kod_alani = (IB + vm.va, IB + vm.va + vm.vsz)

# deterministik tek-koşu: her koçan girişi (referanslı listedekiler)
hedefler = {}
kt = [g for g in girisler if g['kocan_tarzi'] and g['e8_rva'] in ref]
print(f"koçan-tarzı + referanslı: {len(kt)}")

for n, g in enumerate(kt):
    e = Emulator(b, IB + g['vm_rva'], IB + g['e8_rva'] + 5, butce=8000,
                 arguman=0x210000)
    e.kod_alani = kod_alani
    for k in (0, 1, 2, 3, 5, 6, 7):
        e.r[k] = 0x210000
    try:
        r = e.calis()
    except Exception as ex:
        r = {'durum': 'python', 'vip_aday': None, 'vip_slot': None,
             'kimlik_yazmaclar': [], 'hata': repr(ex), 'adim': 0}
    if r['durum'] in ('dolaylı-call', 'dolaylı-jmp'):
        imza = ('dolaylı', r['vip_slot'], r['vip_aday'])
    elif r['durum'] == 'ret':
        imza = ('ret', e.eip, None)
    else:
        imza = (r['durum'], r.get('hata'), None)
    hedefler[g['e8_rva']] = {'imza': imza, 'durum': r['durum'],
                             'adim': r['adim'],
                             'kimlik': r.get('kimlik_yazmaclar', [])}

# küme saflığı: imza → API dağılımı
kume = defaultdict(Counter)
for e8, h in hedefler.items():
    kume[str(h['imza'])][ref[e8]] += 1

toplam = sum(sum(c.values()) for c in kume.values())
dogru_kume = {}   # imza → en çok API
saf_uyum = 0
for imza, c in kume.items():
    api, sayi = c.most_common(1)[0]
    dogru_kume[imza] = api
    saf_uyum += sayi
print(f"\n=== KÜME SAFLIĞI ===")
print(f"koçan: {toplam} · küme: {len(kume)}")
print(f"çoğunluk-atamasıyla eşleşen koçan: {saf_uyum}/{toplam} = "
      f"%{100*saf_uyum/toplam:.1f}")

# ayrışma: aynı API farklı kümede mi?
api_kume = defaultdict(set)
for e8, h in hedefler.items():
    api_kume[ref[e8]].add(str(h['imza']))
tek_kumeli = sum(1 for a, s in api_kume.items() if len(s) == 1)
print(f"API sayısı: {len(api_kume)} · tek kümede toplanan API: {tek_kumeli}")

print("\n=== EN BÜYÜK 15 KÜME ===")
for imza, c in sorted(kume.items(), key=lambda x: -sum(x[1].values()))[:15]:
    print(f"  {sum(c.values()):>3} koçan → {c.most_common(3)}")

json.dump({'saflik': saf_uyum / max(1, toplam), 'kume_sayisi': len(kume),
           'kocan': toplam, 'api_sayisi': len(api_kume),
           'tek_kumeli_api': tek_kumeli,
           'kumeler': {k: dict(v) for k, v in kume.items()}},
          open(os.path.join(KOK, 'out/v475/saflik_olcumu.json'), 'w'),
          ensure_ascii=False, indent=1)
print("\nJSON → out/v475/saflik_olcumu.json")
