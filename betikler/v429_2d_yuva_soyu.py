#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-2 AŞAMA-4: BELLEK-YUVASI SOYAĞACI — üretici F'nin veri yolu.
AŞAMA-3 bulgusu: üç çıkış penceresine girişte yazmaçlar özdeş → ayrışan
değerler bellek yuvalarında (VM-yığın [EBP]/[ESP+EAX] makinesi).
Bu betik:
  1) GAP-1/GAP-2 bellek yazma+okuma olaylarını ayıklar (satır hizalı:
     iki GAP'in olayları aynı insn-offset dizisinde mi?),
  2) yazma DEĞERLERİNİN fark ettiği yuvaları bulur (ayrışma noktaları),
  3) girdi crc değerinin (0xc47251fc / 0x66daaff7) yazıldığı yuvalar,
     çıktı değerlerinin (crc[n+1]/taban-RVA/boyut) okunduğu yuvalar,
  4) yuva → yuva zincirini kurar (yazılan değer daha sonra nereden okunuyor).
Çıktı: v429_2d_yuva_soyu.json
"""
import json

W = '/home/z/my-project/work/v393'
GAP1 = (100248576, 100288070)
GAP2 = (100506091, 100545585)
GIRDI = {1: 0xc47251fc, 2: 0x66daaff7}
CIKTI = {1: {'crc': 0x66daaff7, 'taban_rva': 0x7763e3, 'boyut': 0x353a},
          2: {'crc': 0x1de9e7e4, 'taban_rva': 0x5bf081, 'boyut': 0x7940}}

yazma = json.load(open(f'{W}/v428u1_olay_yazma.json'))
okuma = json.load(open(f'{W}/v428u1_olay_okuma.json'))

def ayikla(kayit, lo, hi):
    return [r for r in kayit if lo <= r[0] < hi]

y1, y2 = ayikla(yazma, *GAP1), ayikla(yazma, *GAP2)
o1, o2 = ayikla(okuma, *GAP1), ayikla(okuma, *GAP2)
print(f'GAP-1: {len(y1)} yazma · {len(o1)} okuma')
print(f'GAP-2: {len(y2)} yazma · {len(o2)} okuma')
print(f'olay sayısı özdeş mi: yazma {len(y1)==len(y2)} · okuma {len(o1)==len(o2)}')

# ---- 1) olay dizisi izomorfizması: (adres, boyut) / (adres) dizileri ----
yazma_adres_ayni = sum(1 for a, b in zip(y1, y2)
                       if a[1] == b[1] and a[2] == b[2])
okuma_adres_ayni = sum(1 for a, b in zip(o1, o2) if a[1] == b[1])
print(f'adres dizisi özdeş: yazma {yazma_adres_ayni}/{len(y1)} · '
      f'okuma {okuma_adres_ayni}/{len(o1)}')

# ---- 2) değer ayrışma noktaları (yazma) ----
fark_yazma = [i for i, (a, b) in enumerate(zip(y1, y2)) if a[3] != b[3]]
print(f'değeri farklı yazma: {len(fark_yazma)}/{len(y1)}')

# ---- 3) girdi crc ve çıktı değerlerinin bellek görünümleri ----
def deger_olaylari(kayit, deger, tip):
    return [r for r in kayit if int(r[3] if tip == 'y' else r[2], 16) == deger]

sonuc = {'gap_olay': {'gap1_yazma': len(y1), 'gap2_yazma': len(y2),
                      'gap1_okuma': len(o1), 'gap2_okuma': len(o2),
                      'adres_dizisi_ozdes': {'yazma': yazma_adres_ayni == len(y1),
                                             'okuma': okuma_adres_ayni == len(o1)},
                      'degeri_farkli_yazma': len(fark_yazma)}}

for gn, (yz, ok, lo) in ((1, (y1, o1, GAP1[0])), (2, (y2, o2, GAP2[0]))):
    gir = GIRDI[gn]
    kayit = {'girdi_crc_yazildigi_yuvalar': [
                 {'insn': r[0] - lo, 'adres': r[1], 'deger': r[3], 'eip': r[4]}
                 for r in yz if int(r[3], 16) == gir][:40],
             'girdi_crc_okundugu_yuvalar': [
                 {'insn': r[0] - lo, 'adres': r[1], 'deger': r[2], 'eip': r[3]}
                 for r in ok if int(r[2], 16) == gir][:60]}
    for ad, dv in CIKTI[gn].items():
        kayit[f'{ad}_yazma'] = [{'insn': r[0] - lo, 'adres': r[1],
                                 'eip': r[4]} for r in yz if int(r[3], 16) == dv][:30]
        kayit[f'{ad}_okuma'] = [{'insn': r[0] - lo, 'adres': r[1],
                                 'eip': r[3]} for r in ok if int(r[2], 16) == dv][:30]
    sonuc[f'GAP{gn}'] = kayit
    print(f'--- GAP{gn}: girdi {hex(gir)} → '
          f'{len(kayit["girdi_crc_yazildigi_yuvalar"])} yazma / '
          f'{len(kayit["girdi_crc_okundugu_yuvalar"])} okuma')
    for ad in CIKTI[gn]:
        print(f"    {ad}: {len(kayit[f'{ad}_yazma'])} yazma · "
              f"{len(kayit[f'{ad}_okuma'])} okuma — ilk okuma insn-idx "
              f"{kayit[f'{ad}_okuma'][0]['insn'] if kayit[f'{ad}_okuma'] else 'YOK'}")

json.dump(sonuc, open(f'{W}/v429_2d_yuva_soyu.json', 'w'), indent=1)
print('→ v429_2d_yuva_soyu.json')
