#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V449-2b: TUR YAZIM DEĞER-DÜZLEMİ — iki-düzlem testinin bellek uzantısı.

V448-1b: yazmaç düzleminde ECX/EAX/EDX sayaç-bağımlı, EBX/ESI/EDI/EBP sabit.
V449-2: tur yazımları tam-uniform (1.423/tur · 38 sabit adres).
BURADA: aynı (adres, yazım-sırası) konumundaki DEĞERLER tur-0 ↔ tur-1 ↔ tur-125
karşılaştırması:
  1) 38 adresin kimliği (yazım adedi + tur-başlangıç değeri);
  2) tur-0 ↔ tur-1 değer dizisi farkı: hangi adresler SABİT düzlem (tüm
     değerler özdeş) hangileri VERİ düzlemi (değerler farklı);
  3) tur-SONU son-yazım değerleri: 126 tur boyunca değişen hücre var mı
     (digest birikim adayı);
  4) 0x2f7058'in 624'lük değer dizisi: tur-içi evrim (ilk↔son).
Çıktı: v449_2b_tur_deger_duzlemi.json
"""
import json
import time
from collections import defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()

yz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
TUR_BAS = 123231316
ADIM = 33488
N_TUR = 126

# tur → adres → [değerler yazım sırasıyla]
tur_ad = defaultdict(lambda: defaultdict(list))
for r in yz:
    n = r[0]
    if n < TUR_BAS:
        continue
    t = (n - TUR_BAS) // ADIM
    if t >= N_TUR:
        break
    tur_ad[t][int(r[1], 16)].append((n, int(r[3], 16)))

t0_, t1_, tS = tur_ad[0], tur_ad[1], tur_ad[125]
print(f'turlar: 0 ({sum(len(v) for v in t0_.values())} yazım) · '
      f'1 ({sum(len(v) for v in t1_.values())}) · '
      f'125 ({sum(len(v) for v in tS.values())})')

# 1) adres kimlik tablosu
adresler = sorted(t0_.keys())
BOS = [(0, 0)]
kimlik = {}
for a in adresler:
    d0 = t0_.get(a, BOS)
    d1 = t1_.get(a, BOS)
    dS = tS.get(a, BOS)
    kimlik[hex(a)] = {
        'yazim_adedi': len(d0),
        'tur0_ilk': hex(d0[0][1]),
        'tur0_son': hex(d0[-1][1]),
        'tur1_ilk': hex(d1[0][1]),
        'tur1_son': hex(d1[-1][1]),
        'tur125_ilk': hex(dS[0][1]),
        'tur125_son': hex(dS[-1][1]),
    }
print(f'\n38 adresin kimliği (ilk/son değerler tur-0/1/125):')
for a, k in kimlik.items():
    print(f"  {a}: {k['yazim_adedi']:4d} yazım · "
          f"t0[{k['tur0_ilk']}→{k['tur0_son']}] "
          f"t1[{k['tur1_ilk']}→{k['tur1_son']}] "
          f"t125[{k['tur125_ilk']}→{k['tur125_son']}]")

# 2) tur-0 ↔ tur-1 değer dizisi farkı (adres, sıra) bazında
sabit_duzlem, veri_duzlemi = [], []
for a in adresler:
    v0 = [v for _n, v in t0_[a]]
    v1 = [v for _n, v in t1_[a]]
    ortak = min(len(v0), len(v1))
    farkli = sum(1 for i in range(ortak) if v0[i] != v1[i])
    oran = farkli / ortak if ortak else 0
    (sabit_duzlem if farkli == 0 else veri_duzlemi).append(
        (hex(a), ortak, farkli, round(oran, 4)))
print(f'\ntur-0 ↔ tur-1 değer dizisi:')
print(f'  SABİT düzlem (tüm değerler özdeş): {len(sabit_duzlem)} adres')
print(f'  VERİ düzlemi (≥1 farklı değer)   : {len(veri_duzlemi)} adres')
for a, ortak, farkli, oran in sorted(veri_duzlemi, key=lambda x: -x[2]):
    print(f'    {a}: {farkli}/{ortak} farklı (%{oran*100:.1f})')

# 3) tur-SONU değerlerinin 126 tur evrimi (son-yazım değeri turdan tura)
print('\ntur-sonu son-yazım değeri 126 turda değişen hücreler:')
evrim_kayit = {}
for a in adresler:
    sonlar = []
    for t in range(N_TUR):
        d = tur_ad.get(t)
        if d and a in d and len(d[a]) > 0:
            sonlar.append(d[a][-1][1])
    if len(sonlar) < N_TUR:
        continue   # 126 turun hepsinde yazılmayan hücre — evrim analizi dışı
    tekil = sorted(set(sonlar))
    if len(tekil) > 1:
        evrim_kayit[hex(a)] = {
            'tekil_son_deger': len(tekil),
            'tum_degerler': [hex(x) for x in sonlar],
            'ascii_tum': ''.join(chr(x) if 32 <= x < 127 else '.'
                                 for x in sonlar),
        }
        print(f"  {hex(a)}: {len(tekil)} tekil son-değer · "
              f"ascii: {evrim_kayit[hex(a)]['ascii_tum'][:60]!r}")
if not evrim_kayit:
    print('  (yok — tüm hücrelerin tur-sonu değeri 126 turda SABİT)')

# 4) 0x2f7058 624'lük dizinin tur-içi evrimi + tur-0↔1↔125 karşılaştırma
MERKEZ = 0x2f7058
v0 = [v for _n, v in t0_[MERKEZ]]
v1 = [v for _n, v in t1_[MERKEZ]]
vS = [v for _n, v in tS[MERKEZ]]
fark01 = [i for i in range(min(len(v0), len(v1))) if v0[i] != v1[i]]
fark0S = [i for i in range(min(len(v0), len(vS))) if v0[i] != vS[i]]
print(f'\n0x2f7058 (624 yazım/tur):')
print(f'  tur-0↔1: {len(fark01)} farklı konum '
      f'(ilk farklar: {fark01[:8]})')
print(f'  tur-0↔125: {len(fark0S)} farklı konum '
      f'(ilk farklar: {fark0S[:8]})')
print(f'  tur-0 ilk10: {[hex(x) for x in v0[:10]]}')
print(f'  tur-0 son10: {[hex(x) for x in v0[-10:]]}')
print(f'  tur-1 son10: {[hex(x) for x in v1[-10:]]}')

SONUC = {
 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
 'uniform_yazim': {'tur_basi': 1423, 'tur_sayisi': 126,
                   'tekil_adres': len(adresler)},
 'adres_kimligi': kimlik,
 'iki_duzlem_sonuclar': {
  'sabit_duzlem_adresleri': [a for a, _o, _f, _r in sabit_duzlem],
  'veri_duzlemi_adresleri': [
   {'adres': a, 'konum': o, 'farkli': f, 'oran': r}
   for a, o, f, r in veri_duzlemi]},
 'tur_sonu_evrimi': evrim_kayit,
 'merkez_0x2f7058': {
  'tur0_tur1_fark_konum': fark01[:50],
  'tur0_tur1_fark_sayi': len(fark01),
  'tur0_tur125_fark_sayi': len(fark0S),
  'tur0_ilk10': [hex(x) for x in v0[:10]],
  'tur0_son10': [hex(x) for x in v0[-10:]],
  'tur1_son10': [hex(x) for x in v1[-10:]]},
}
json.dump(SONUC, open(f'{W}/v449_2b_tur_deger_duzlemi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\ntamam ({time.time()-t0:.0f} sn)')
