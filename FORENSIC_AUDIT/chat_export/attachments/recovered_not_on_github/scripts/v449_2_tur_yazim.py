#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V449-2: TUR YAZIM ANALİZİ — digest birikim hücresi kimliği.

Tur yapısı (V448): program sabit, anahtar düzlemi tur-döngüsel, veri
düzlemi sayaç-bağımlı, sonuç REGİSTERLARDAN çıkmıyor (tur başı/başı
özdeş) → sonuç BELLEĞE yazılıyor. BU BETİK:
  1) tur pencereleri [baş_t, baş_t+33.488) içindeki yazma olayları;
  2) yazım adresi dağılımı: sabit hücreler (her turda aynı adres) vs
     değişken;
  3) TURLARARASI birikim: aynı adrese turdan tura yazılan değerler —
     birikim hücresi (accumulator) deseni;
  4) tur-0 yazım değerleri ile tur-1 farkı: sayaç etkisi yazımda nasıl
     görünüyor.
Çıktı: v449_2_tur_yazim.json
"""
import json
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()

yz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
TUR_BAS = 123231316
ADIM = 33488
N_TUR = 126

tur_yaz = defaultdict(list)      # tur → [(adres, boyut, deger, insn)]
for r in yz:
    n = r[0]
    if n < TUR_BAS:
        continue
    t = (n - TUR_BAS) // ADIM
    if t >= N_TUR:
        break
    tur_yaz[t].append((int(r[1], 16), r[2], int(r[3], 16), n))

print(f'tur pencerelerinde yazma: {sum(len(v) for v in tur_yaz.values()):,} '
      f'({len(tur_yaz)} tur)')

# tur başına yazım sayısı profili
sayilar = {t: len(v) for t, v in tur_yaz.items()}
print(f'tur başına yazım: ilk {sayilar.get(0)} · ort '
      f'{sum(sayilar.values())//max(1,len(sayilar))} · son {sayilar.get(125)}')

# adres dağılımı: her turda aynı adresler mi?
tur0 = tur_yaz.get(0, [])
adres0 = Counter(a for a, _s, _v, _n in tur0)
print(f'tur-0: {len(tur0)} yazım · {len(adres0)} tekil adres · '
      f'en sık: {[(hex(a), c) for a, c in adres0.most_common(6)]}')

# turlar arası adres kümesi kararlılığı
tum_adres = Counter()
for t, v in tur_yaz.items():
    for a, _s, _val, _n in v:
        tum_adres[a] += 1
ortak = [a for a, c in tum_adres.items() if c >= 100]
print(f'>=100 turda yazılan adres: {len(ortak)} · '
      f'{[(hex(a), tum_adres[a]) for a in sorted(ortak)[:10]]}')

# birikim testi: en sık adresin turdan tura değerleri
if ortak:
    birikim_adr = tum_adres.most_common(1)[0][0]
    degerler = {}
    for t, v in tur_yaz.items():
        for a, s, val, n in v:
            if a == birikim_adr:
                degerler.setdefault(t, []).append((n, val))
    print(f'\nBİRİKİM ADRESİ {hex(birikim_adr)}: {len(degerler)} turda yazım')
    for t in sorted(degerler)[:6]:
        print(f'  tur {t}: {[(n, hex(v)) for n, v in degerler[t][:3]]}')
    # XOR birikim testi: tur değerleri arasında delta
    turlar = sorted(degerler)
    if len(turlar) > 3:
        v0 = degerler[turlar[0]][0][1]
        v1 = degerler[turlar[1]][0][1]
        print(f'  tur0={v0:#x} · tur1={v1:#x} · xor={v0^v1:#x}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'tur_bas': TUR_BAS, 'adim': ADIM,
    'toplam_yazim': sum(len(v) for v in tur_yaz.values()),
    'tur_basina_yazim': {str(t): len(v) for t, v in list(tur_yaz.items())[:8]},
    'tur0_tekil_adres': len(adres0),
    'tur0_adres_en_sik': [[hex(a), c] for a, c in adres0.most_common(12)],
    'yuz_tur_arti_adres': [[hex(a), c] for a, c in tum_adres.most_common(12)],
}
if ortak:
    SONUC['birikim_adresi'] = hex(birikim_adr)
    SONUC['birikim_degerler'] = {
        str(t): [[n, hex(v)] for n, v in degerler[t][:4]]
        for t in sorted(degerler)[:10]}
json.dump(SONUC, open(f'{W}/v449_2_tur_yazim.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn)')
