#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V422-2: BÖLGE TİLİNG ANALİZİ — 28 bölgenin imaj üzerindeki örtüşme/
bitişiklik haritası (V422 önerisi madde 4).

Kaynaklar: v421_4a_bolge_boyut.json (bölge 1-16 · CRC yürüyüşaraması +
tam-sayı zamanlama yasası 39.499+16×boyut) · v421_7b_bolge17_28_ham.json
(bölge 17-28 · 8M iz + değer-kanıtı 12/12).

Çıktı: sıralı aralık haritası · örtüşen çiftler · bitişik/boşluk çiftleri ·
imaj kapsama istatistiği · commit insn sırası ↔ taban sırası tutarlılığı.
"""
import json

W = '/home/z/my-project/work/v393'

b16 = json.load(open(f'{W}/v421_4a_bolge_boyut.json'))
b28 = json.load(open(f'{W}/v421_7b_bolge17_28_ham.json'))

bolgeler = []
for b in b16:
    bolgeler.append({'bolge': b['bolge'], 'taban': int(b['taban'], 16),
                     'boyut': b['boyut'], 'crc': b['crc'],
                     'kaynak': 'V421-4a (yürüyüşaraması+yasa)'})
for b in b28:
    bolgeler.append({'bolge': b['bolge'], 'taban': int(b['taban'], 16),
                     'boyut': b['boyut'], 'crc': b['crc'],
                     'kaynak': 'V421-7b (8M iz + değer-kanıtı)'})

bolgeler.sort(key=lambda x: x['taban'])
print(f'=== BÖLGE TİLİNG HARİTASI ({len(bolgeler)} bölge, taban sırasıyla) ===')
print(f'{"#":>3} {"bölge":>5} {"taban":>10} {"son":>10} {"boyut":>7}  crc')
for i, b in enumerate(bolgeler):
    son = b['taban'] + b['boyut'] - 1
    print(f'{i:>3} {b["bolge"]:>5} {b["taban"]:#10x} {son:#10x} '
          f'{b["boyut"]:>7,}  {b["crc"]}')

# ---- çift analizi: örtüşme / bitişiklik / boşluk ----
print('\n=== KOMŞULUK ANALİZİ (taban sıralı komşu çiftleri) ===')
ortusme, bitisik, bosluklar = [], [], []
for i in range(len(bolgeler) - 1):
    a, c = bolgeler[i], bolgeler[i + 1]
    a_son = a['taban'] + a['boyut']          # ilk-kapsayan üst sınır
    fark = c['taban'] - a_son
    etiket = (f'b{a["bolge"]}(+{a_son:#x}) → b{c["bolge"]}'
              f'({c["taban"]:#x})')
    if fark < 0:
        ortusme.append((a['bolge'], c['bolge'], -fark, etiket))
        print(f'  ÖRTÜŞME {etiket}: {-fark} bayt')
    elif fark == 0:
        bitisik.append((a['bolge'], c['bolge'], etiket))
        print(f'  BİTİŞİK {etiket} (tam ardışık)')
    else:
        bosluklar.append((a['bolge'], c['bolge'], fark, etiket))
        print(f'  boşluk  {etiket}: {fark} bayt')

# ---- birleşim kapsaması ----
birlesim = []
for b in bolgeler:
    lo, hi = b['taban'], b['taban'] + b['boyut']
    if birlesim and lo <= birlesim[-1][1]:
        birlesim[-1][1] = max(birlesim[-1][1], hi)
    else:
        birlesim.append([lo, hi])
toplam_union = sum(hi - lo for lo, hi in birlesim)
toplam_ayri = sum(b['boyut'] for b in bolgeler)
print(f'\n=== KAPSAMA ===')
print(f'bölge başına toplam (ayrı): {toplam_ayri:,} bayt')
print(f'birleşim (örtüşmesiz):      {toplam_union:,} bayt')
print(f'örtüşen bayt:               {toplam_ayri - toplam_union:,}')
print(f'örtüşen çift: {len(ortusme)} · bitişik çift: {len(bitisik)} · '
      f'boşluklu çift: {len(bosluklar)}')

# ---- imaj sınırları içinde mi ----
import sys
sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm
IMJ_LO, IMJ_HI = 0x10000000, 0x10000000 + 0xbf8200
disari = [b for b in bolgeler if b['taban'] < IMJ_LO
          or b['taban'] + b['boyut'] > IMJ_HI]
print(f'imaj penceresi [{IMJ_LO:#x}, {IMJ_HI:#x}) · dışına taşan: '
      f'{len(disari)}')
for b in disari:
    print(f'  b{b["bolge"]} {b["taban"]:#x}+{b["boyut"]}')

# ---- commit sırası ↔ taban sırası tutarlılığı (17-28) ----
print('\n=== COMMIT SIRASI ↔ TABAN SIRASI (bölge 17-28) ===')
sira_crc = sorted(b28, key=lambda x: x['crc_yazim_insn'])
sira_taban = sorted(b28, key=lambda x: int(x['taban'], 16))
ayni = [a['bolge'] for a in sira_crc] == [a['bolge'] for a in sira_taban]
print('crc-yazım sırası == taban sırası:', ayni)
if not ayni:
    print('  crc sırası :', [a['bolge'] for a in sira_crc])
    print('  taban sırası:', [a['bolge'] for a in sira_taban])

# ---- bölüm dağılımı ----
print('\n=== BÖLÜM DAĞILIMI (vm.SEC) ===')
for b in bolgeler:
    rva = b['taban'] - 0x10000000
    bolum = '?'
    for va, vs, ra, rs in vm.SEC:
        if va <= rva < va + max(vs, rs):
            bolum = f'RVA {va:#x} (+{rva-va:#x})'
            break
    print(f'  b{b["bolge"]:>2} {b["taban"]:#x} → {bolum}')

json.dump({'bolgeler_sirali': [{'bolge': b['bolge'], 'taban': hex(b['taban']),
                                'boyut': b['boyut'], 'crc': b['crc']}
                               for b in bolgeler],
           'ortusme': ortusme, 'bitisik': bitisik, 'bosluklar': bosluklar,
           'toplam_ayri': toplam_ayri, 'toplam_union': toplam_union,
           'commit_sira_taban_ayni': ayni},
          open(f'{W}/v422_2a_bolge_tiling.json', 'w'), indent=1)
print(f'\n→ v422_2a_bolge_tiling.json')
