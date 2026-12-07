#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-2 AŞAMA-2: DEĞER SOYAĞACI — girdi crc → çıktı tanımlayıcı akış izleme.
Her iki GAP'te:
  - girdi crc'nin (ECX adım-0) son görüldüğü satır,
  - çıktı crc[n+1]/taban[n+1]/boyut[n+1] değerlerinin İLK görüldüğü satır ve yazmaç,
  - bu satırların hangi fark penceresine düştüğü.
Amaç: kapalı-formun kritik hesap pencerelerini belirlemek.
Çıktı: v429_2b_soy_agaci.json
"""
import gzip
import json

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v428u1_tamiz.txt.gz'

GAPLAR = {
    'GAP1': (100248576, 100288070, 0xc47251fc,   # girdi crc=b117
             {'crc': 0x66daaff7, 'taban': 0x107763e3, 'boyut': 0x353a}),
    'GAP2': (100506091, 100545585, 0x66daaff7,   # girdi crc=b118
             {'crc': 0x1de9e7e4, 'taban': 0x105bf081, 'boyut': 0x7940}),
}
REG_ADLARI = ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'ESP', 'EBP']

sonuc = {}
for ad, (lo, hi, girdi_crc, ciktilar) in GAPLAR.items():
    satirlar = []
    with gzip.open(IZ, 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n < lo:
                continue
            if n >= hi:
                break
            if len(p) < 10:
                continue
            regs = [int(p[k], 16) for k in range(2, 10)]
            satirlar.append((n, int(p[1], 16), regs))

    # girdi crc'nin görüldüğü satırlar (EAX/ECX/EDX kolonları 0,2,3)
    girdi_satirlar = [i for i, (n, eip, r) in enumerate(satirlar)
                      if girdi_crc in (r[0], r[2], r[3])]
    kayit = {'girdi_crc': hex(girdi_crc),
             'girdi_gorulme': len(girdi_satirlar),
             'girdi_ilk': satirlar[girdi_satirlar[0]][0] if girdi_satirlar else None,
             'girdi_son': satirlar[girdi_satirlar[-1]][0] if girdi_satirlar else None,
             'ciktilar': {}}
    for cad, cval in ciktilar.items():
        ilk = None
        for i, (n, eip, r) in enumerate(satirlar):
            if cval in (r[0], r[2], r[3]):      # EAX/ECX/EDX
                hangi = [REG_ADLARI[k] for k in (0, 2, 3) if r[k] == cval]
                ilk = {'satir': i, 'insn': n, 'eip': hex(eip),
                       'yazmaclar': hangi}
                break
        kayit['ciktilar'][cad] = {'deger': hex(cval), 'ilk_gorunum': ilk}
    sonuc[ad] = kayit
    print(f'--- {ad}: girdi {hex(girdi_crc)} ({len(girdi_satirlar)} kez, '
          f'{satirlar[girdi_satirlar[0]][0]:,}–{satirlar[girdi_satirlar[-1]][0]:,})')
    for cad, bilgi in kayit['ciktilar'].items():
        g = bilgi['ilk_gorunum']
        if g:
            print(f"    {cad} {bilgi['deger']}: ilk @satır {g['satir']} #{g['insn']} "
                  f"eip={g['eip']} {g['yazmaclar']}")
        else:
            print(f"    {cad} {bilgi['deger']}: İZDE YOK (bellekte üretildi)")

# ---- pencere eşlemesi (AŞAMA-1 envanteriyle) ----
env = json.load(open(f'{W}/v429_2_kapali_form.json'))['pencere_envanteri']
print('\n--- kritik pencereler:')
for ad in GAPLAR:
    k = sonuc[ad]
    noktalar = []
    if k['girdi_son']:
        noktalar.append(('girdi_son', k['girdi_son']))
    for cad, bilgi in k['ciktilar'].items():
        g = bilgi['ilk_gorunum']
        if g:
            noktalar.append((cad + '_ilk', g['insn']))
    for etiket, insn in noktalar:
        # hangi pencerede? (gap bazlı satır indeksi gerek — GAP2 için offset)
        lo = GAPLAR[ad][0]
        satir_idx = insn - lo
        pw = next(((a, b) for a, b in ((e['bas'], e['son']) for e in env)
                   if a <= satir_idx <= b), None)
        print(f'  {ad} {etiket}: #{insn} satır-idx {satir_idx} → pencere {pw}')

json.dump(sonuc, open(f'{W}/v429_2b_soy_agaci.json', 'w'), indent=1)
print('\n→ v429_2b_soy_agaci.json')
