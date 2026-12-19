#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-2 AŞAMA-4: TABAN DEĞERİNİN İLK ORTAYA ÇIKIŞI — iz-geriye tarama.
v428u1 izinde GAP-1 sonu (insn 100287799 civarı) geriye doğru:
taban 0x107763e3 değeri HANGİ yazmaçta ilk kez görülür? O talimatın
EIP'si = tabanın hesaplandığı/okunduğu yer. GAP-2 (0x105bf081) ile
çapraz — aynı göreli konumda mı?
Çıktı: v430_2d_taban_ilk.json
"""
import gzip
import json

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF

def tara(dosya, lo, hi, hedef, pencere=3000):
    """[lo, hi) iz satırlarını oku; hedef değerin ilk göründüğü satırı
    (geriye doğru: en erken insn) döndür."""
    satirlar = []
    with gzip.open(f'{W}/{dosya}', 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n < lo:
                continue
            if n >= hi:
                break
            satirlar.append((n, int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))
    # ilk görünüm (ileri yönde ilk)
    for i, (n, eip, r) in enumerate(satirlar):
        if hedef in r:                      # herhangi bir yazmaçta
            hangi = ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'ESP', 'EBP'][r.index(hedef)]
            return {'insn': n, 'eip': hex(eip), 'yazmac': hangi,
                    'satir_idx': i, 'regs': [hex(x) for x in r]}
    return None


# GAP-1: taban 0x107763e3 · pencere [100284000, 100288070)
# GAP-2: taban 0x105bf081 · pencere [100541800, 100545585)
testler = [
    ('GAP1', 'v428u1_tamiz.txt.gz', 100284000, 100288070, 0x107763e3),
    ('GAP2', 'v428u1_tamiz.txt.gz', 100541800, 100545585, 0x105bf081),
]
sonuc = {}
for ad, dosya, lo, hi, hedef in testler:
    r = tara(dosya, lo, hi, hedef)
    sonuc[ad] = r
    print(f'--- {ad}: taban {hex(hedef)} ilk görünüm:')
    if r:
        print(f"  insn #{r['insn']:,} · eip {r['eip']} · yazmaç {r['yazmac']}")
        print(f"  regs: EAX={r['regs'][0]} EBX={r['regs'][1]} ECX={r['regs'][2]} "
              f"EDX={r['regs'][3]}")
    else:
        print('  pencere içinde YOK')

# göreli konum karşılaştırması (gap başlangıcından ofset)
GAP1_BAS, GAP2_BAS = 100248576, 100506091
if sonuc['GAP1'] and sonuc['GAP2']:
    o1 = sonuc['GAP1']['insn'] - GAP1_BAS
    o2 = sonuc['GAP2']['insn'] - GAP2_BAS
    print(f'\nofset-1: {o1:,} · ofset-2: {o2:,} · özdeş: {o1 == o2}')
    print(f"eip özdeş: {sonuc['GAP1']['eip'] == sonuc['GAP2']['eip']} · "
          f"yazmaç özdeş: {sonuc['GAP1']['yazmac'] == sonuc['GAP2']['yazmac']}")

json.dump(sonuc, open(f'{W}/v430_2d_taban_ilk.json', 'w'), indent=1)
print('→ v430_2d_taban_ilk.json')
