#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-2c: TOPLAYICI BELLEK KAYNAĞI — üretici baytkod bölgesi runtime
içeriği. EDI=0x106f0d55/59 · ESI=0x106f2254 imleçleri .retard1 içi
runtime-deşifre bölge (diskte YOK). Yazma dökümünden bölgeye son yazmalar
→ toplayıcı değerleri bölgede mi? Ek: okuma dökümünden bölge okumaları.
Çıktı: v431_2c_bellek_kaynak.json
"""
import json

W = '/home/z/my-project/work/v393'
BOLGE_LO, BOLGE_HI = 0x106f0d00, 0x106f2400
TOPLAYICILAR = {0x0605aa20, 0x000513f5, 0x800513f5, 0x43cb2bf6,
                0xefa086ed, 0x4ca8e712, 0x00000015}

yazma = json.load(open(f'{W}/v431u1_son_yazma.json'))
okuma = json.load(open(f'{W}/v431u1_son_okuma.json'))
print(f'yazma {len(yazma):,} · okuma {len(okuma):,} kayıt')


def ayikla(kayit):
    """[insn, addr, size, value, eip] — addr/value str veya int olabilir."""
    insn, addr = kayit[0], kayit[1]
    addr = int(addr, 16) if isinstance(addr, str) else addr
    deger = kayit[3]
    deger = int(deger, 16) if isinstance(deger, str) else deger
    return insn, addr, deger


# bölgeye yazmalar
bolge_yazma = []
for y in yazma:
    insn, addr, deger = ayikla(y)
    if BOLGE_LO <= addr < BOLGE_HI:
        bolge_yazma.append((insn, addr, deger, y))
print(f'\nbölgeye [{hex(BOLGE_LO)},{hex(BOLGE_HI)}) yazma: '
      f'{len(bolge_yazma):,}')
# toplayıcı değeri yazılan yerler
top_yazma = [(i, hex(a), hex(d)) for i, a, d, _ in bolge_yazma
             if d in TOPLAYICILAR]
print(f'toplayıcı DEĞERİ yazılan: {len(top_yazma)}')
for t in top_yazma[:12]:
    print('  ', t)

# hedef imleç adreslerine SON yazmalar (okuma anından önce)
HEDEF_ADRESLER = [0x106f0d55, 0x106f0d59, 0x106f2254]
for hedef in HEDEF_ADRESLER:
    adaylar = [(i, d) for i, a, d, _ in bolge_yazma
               if a <= hedef < a + 4 and i < 101_796_069]
    if adaylar:
        print(f'\n{hex(hedef)} son yazma (insn<101.796.069):')
        for i, d in adaylar[-4:]:
            print(f'   @#{i:,} = {hex(d)}'
                  f' {"← TOPLAYICI!" if d in TOPLAYICILAR else ""}')
    else:
        print(f'\n{hex(hedef)} için yazma YOK (deşifre erken aşamada?)')

# bölge okumaları (üretici okuma dökümü)
bolge_okuma = 0
top_okuma = []
for o in okuma:
    try:
        insn, addr, deger = ayikla(o)
    except (ValueError, IndexError):
        continue
    if BOLGE_LO <= addr < BOLGE_HI:
        bolge_okuma += 1
        if deger in TOPLAYICILAR:
            top_okuma.append((insn, hex(addr), hex(deger)))
print(f'\nbölge okuma: {bolge_okuma:,} · toplayıcı değeri okunan: '
      f'{len(top_okuma)}')
for t in top_okuma[:12]:
    print('  ', t)

# genel: toplayıcı değerleri HERHANGİ bir adresten okundu mu?
print('\n--- toplayıcı değerlerinin TÜM okuma kayıtlarında görünümü:')
for o in okuma[:200000]:
    try:
        insn, addr, deger = ayikla(o)
    except (ValueError, IndexError):
        continue
    if deger in TOPLAYICILAR and insn < 101_796_080:
        print(f'   @#{insn:,} [{hex(addr)}] = {hex(deger)}')

json.dump({'bolge_yazma_say': len(bolge_yazma),
           'toplayici_yazma': top_yazma[:50],
           'toplayici_okuma': top_okuma[:50],
           'imlec_son_yazma': {hex(h): [(i, hex(d)) for i, a, d, _ in
                                        bolge_yazma
                                        if a <= h < a + 4][-6:]
                               for h in HEDEF_ADRESLER}},
          open(f'{W}/v431_2c_bellek_kaynak.json', 'w'), indent=1)
print('\n→ v431_2c_bellek_kaynak.json')
