#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V449-3: YÜRÜYÜŞ-SONU 1B/4B TARAMA ZİNCİRİ (b197 sonrası 120,52M).

V448-3 bulgusu: yürüyüş-sonu insn 120,52M'de 1B/4B dönüşümlü 26 okuma
@0x106c01bb+ (her okuma FARKLI eip'den — talimat-başına tek okuma zinciri).
v448s1 penceresi [0x106bff00, 0x106c0200) idi — zincir pencere dışına
taşıyorsa kesilmiştir. BU ANALİZ: kurtarılan v445u1 TAM olay-okuma günlüğü
(561.972 olay, adres-sınırsız) üzerinden:
  1) 120,4M-121,0M bölgesinin TAM okuma envanteri (adres dağılımı);
  2) 1B/4B dönüşümlü zincirin tam uzunluğu + okuduğu adres aralığı;
  3) zincir EIP'leri (talimat-başına tek okuma teyidi);
  4) bölge-sonu geçişinin veri kaynağı: bu okumaların DEĞERLERİ.
Çıktı: v449_3_yuruyus_sonu_tarama.json
"""
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()

d = json.load(open(f'{W}/v445u1_olay_okuma.json'))
LO, HI = 120_400_000, 121_000_000
b = [r for r in d if LO <= r[0] <= HI]
print(f'[{LO:,}, {HI:,}] bölgesi: {len(b):,} okuma olayı')

# 1) adres dağılımı (bölge bazlı)
bolge = Counter()
for r in b:
    a = int(r[1], 16)
    if a < 0x100000:
        bolge['yığın <0x100000'] += 1
    elif a < 0x10500000:
        bolge['boşluk'] += 1
    elif a < 0x10600000:
        bolge['imaj 105-106M'] += 1
    elif a < 0x10700000:
        bolge['sayaç-orta 106c-107M'] += 1
    elif a < 0x10800000:
        bolge['tur-tabanı 107M'] += 1
    elif a < 0x10c00000:
        bolge['imaj 108-10cM'] += 1
    else:
        bolge['imaj ≥10cM'] += 1
for k, v in bolge.most_common():
    print(f'  {k:22s}: {v:,}')

# 2) 0x106b0000-0x10710000 okumalarının insn dağılımı (zincir yapısı)
hedef = [r for r in b if 0x106b0000 <= int(r[1], 16) < 0x10710000]
print(f'\nsayaç+taban bölgesi [106b0000,10710000): {len(hedef)} okuma')
if hedef:
    insn_aralik = [hedef[0][0], hedef[-1][0]]
    print(f'  insn aralığı: {insn_aralik[0]:,} → {insn_aralik[1]:,}')
    # boyut dağılımı olay formatında yok — ama değer genişliğinden tahmin
    # (v373 olay-okuma: [insn, addr(hex), value(hex), eip(hex)])
    boyut_tahmin = Counter()
    for r in hedef:
        v = int(r[2], 16)
        boyut_tahmin['1B (v<0x100)' if v < 0x100 else
                     ('4B (v≥0x10000)' if v >= 0x10000 else '2B')] += 1
    print(f'  değer genişliği: {dict(boyut_tahmin)}')
    # zincirin kesintisizliği: ardışık insn'ler
    adimlar = [hedef[i+1][0] - hedef[i][0] for i in range(len(hedef)-1)]
    print(f'  insn adımları: ilk 15 = {adimlar[:15]}')
    print(f'  en sık adım: {Counter(adimlar).most_common(3)}')
    # adresler artan mı?
    adr = [int(r[1], 16) for r in hedef]
    artan = sum(1 for i in range(len(adr)-1) if adr[i+1] > adr[i])
    print(f'  artan adres oranı: {artan}/{len(adr)-1}')
    print(f'  adres aralığı: {hex(min(adr))} → {hex(max(adr))}')
    # eip benzersizliği
    eip = Counter(r[3] for r in hedef)
    print(f'  tekil EIP: {len(eip)} (en sık: {eip.most_common(3)})')

# 3) değerler — bölge-sonu geçişinin verisi
print('\nregion okuma değerleri (ilk 20 / son 10):')
for r in hedef[:20]:
    print(f'  #{r[0]:,} [{r[1]}] = {r[2]} @eip {r[3]}')
print('  ...')
for r in hedef[-10:]:
    print(f'  #{r[0]:,} [{r[1]}] = {r[2]} @eip {r[3]}')

# 4) 1B/4B dönüşüm deseni (değer genişliği sırasıyla)
desen = ''.join('B' if int(r[2], 16) < 0x100 else 'W'
                for r in hedef[:60])
print(f'\ndeğer-genişlik deseni (ilk 60): {desen}')

SONUC = {
 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
 'bölge_okuma': dict(bolge),
 'hedef_bolge_okuma_sayisi': len(hedef),
 'hedef_insn_aralik': insn_aralik if hedef else None,
 'hedef_adres_aralik': [hex(min(adr)), hex(max(adr))] if hedef else None,
 'artan_adres_orani': f'{artan}/{len(adr)-1}' if hedef else None,
 'tekil_eip': len(eip) if hedef else None,
 'ilk_20': hedef[:20], 'son_10': hedef[-10:],
 'genislik_deseni_60': desen,
}
json.dump(SONUC, open(f'{W}/v449_3_yuruyus_sonu_tarama.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\ntamam ({time.time()-t0:.0f} sn)')
