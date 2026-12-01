#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V373 — olay dökümü analizi: karşılaştırma noktasını bul.
Yöntem: 'File corrupted' string inşası yığın YAZMALARINDA bulunur;
karşılaştırma = string inşasından hemen önceki yığın OKUMALARI içindedir.
Ayrıca: son 200k okuma içinde aynı EIP'nin okuduğu farklı slotlar (CMP çiftleri).
"""
import json, sys, struct
from collections import defaultdict

D = '/home/z/my-project/work/v373'

def analize(tag):
    print(f'{"=" * 70}\n### {tag}')
    oku = json.load(open(f'{D}/{tag}_olay_okuma.json'))   # [insn, addr, value, eip]
    yaz = json.load(open(f'{D}/{tag}_olay_yazma.json'))   # [insn, addr, size, value]
    print(f'okuma kaydı: {len(oku):,} (aralık #{int(oku[0][0]):,}..#{int(oku[-1][0]):,})')
    print(f'yazma kaydı: {len(yaz):,} (aralık #{int(yaz[0][0]):,}..#{int(yaz[-1][0]):,})')

    # 1) 'File corrupted' UTF-16 dword'leri: "Fi"=0x00690046, "le"=0x0065006c
    hedef = (0x00690046, 0x0065006c)
    ilk_string_insn = None
    for n, a, s, v in yaz:
        val = int(v, 16)
        if val == hedef[0]:
            # sonraki yazma "le" mi?
            ilk_string_insn = int(n)
            break
    print(f'"Fi" (UTF-16 File...) ilk yığın yazması: @insn#{ilk_string_insn:,}' if ilk_string_insn
          else '"Fi" yazması BULUNAMADI (string başka bölgede?)')

    # 2) son 200k okumada EIP → okunan farklı adresler (çift okuma = CMP adayı)
    eip_adr = defaultdict(list)
    for n, a, v, e in oku:
        eip_adr[e].append((int(n), int(a, 16), int(v, 16)))

    # string inşasından önceki pencere
    pencere_lo = (ilk_string_insn or int(oku[-1][0])) - 400000
    ciftler = []
    for e, lst in eip_adr.items():
        adrset = {a for _, a, _ in lst}
        if len(adrset) >= 2:
            # pencere içi ve string öncesi olanlar
            oncesi = [(n, a, v) for n, a, v in lst if pencere_lo <= n <= (ilk_string_insn or 0)]
            if len({a for _, a, _ in oncesi}) >= 2:
                ciftler.append((e, oncesi))
    ciftler.sort(key=lambda x: -len(x[1]))
    print(f'\nÇİFT-OKUMA adayları (aynı EIP ≥2 farklı yığın slotu, string öncesi): {len(ciftler)}')
    for e, oncesi in ciftler[:12]:
        ornek = oncesi[-6:]
        print(f'  EIP=0x{int(e, 16):08x}: {len(oncesi)} okuma — son: '
              + ', '.join(f'[0x{a:08x}]=0x{v:08x}@#{n:,}' for n, a, v in ornek))

    # 3) string inşasından önceki SON 30 yığın okuması (ham)
    if ilk_string_insn:
        oncesi_oku = [r for r in oku if int(r[0]) < ilk_string_insn]
        print(f'\nString öncesi SON 25 yığın okuması:')
        for n, a, v, e in oncesi_oku[-25:]:
            print(f'  #{int(n):,} [0x{a}] = 0x{v} (EIP=0x{e})')
    return ilk_string_insn

if __name__ == '__main__':
    for tag in sys.argv[1:]:
        analize(tag)
