#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-0d: k2 SNAP anlık görüntülerinden dev-bölge işaretçisinin çıkarımı.
32 anlık görüntü (#29.3M-44.8M, 500k adım) × 8KB yığın [0x2f6000, 0x2f8000).
Yöntem: her anlık görüntüde dword'leri karşılaştır; ~33k bayt/500k-talimat
(≈15 insn/bayt) düzgün artan slot = M1 veri işaretçisi → #29.32M'ye geri
ekstrapolasyon = dev bölge BAŞLANGIÇ adayı.
"""
import json
import struct

SNAP = '/home/z/my-project/work/v392/v410k2_snap.bin'
IDX = '/home/z/my-project/work/v392/v410k2_snap_idx.json'
TABAN = 0x2f6000

idx = json.load(open(IDX))
snap = open(SNAP, 'rb').read()
print(f'snap {len(snap):,} B · {len(idx)} anlık görüntü')

goruntuler = []
for insn, of, sz in idx:
    goruntuler.append((insn, snap[of:of + sz]))

# dword slotları: [0x2f7a00, 0x2f7c00) aralığı — çerçeve bölgesi
LO, HI = 0x2f7900, 0x2f7c00
adresler = list(range(LO, HI, 4))
seri = {a: [] for a in adresler}
for insn, g in goruntuler:
    for a in adresler:
        seri[a].append(struct.unpack_from('<I', g, a - TABAN)[0])

# artan-slot taraması: monoton artan + ~30-40k/adım
print('\nMonoton artan slotlar (adım büyüklüğü ile):')
adaylar = []
for a in adresler:
    d = seri[a]
    if all(x < y for x, y in zip(d, d[1:])) and d[0] != d[-1]:
        ort = (d[-1] - d[0]) / (len(d) - 1)
        if 5000 < ort < 200000:
            adaylar.append((a, d, ort))
for a, d, ort in adaylar:
    print(f'  [{hex(a)}] ort {ort:,.0f}/adım  ilk={hex(d[0])} son={hex(d[-1])}')

# güçlü aday: 33k/adım civarı
if adaylar:
    eniyi = min(adaylar, key=lambda x: abs(x[2] - 33333))
    a, d, ort = eniyi
    ilk_insn = goruntuler[0][0]
    print(f'\nEN İYİ ADAY [{hex(a)}]:')
    for (insn, _), v in zip(goruntuler, d):
        print(f'  #{insn:,}: {hex(v)}')
    # geri ekstrapolasyon: #29.32M'deki değer
    hedef_insn = 29_322_267 + 1
    t = (hedef_insn - ilk_insn) / 500000
    bas = d[0] + (d[1] - d[0]) * t if len(d) > 1 else d[0]
    print(f'  ekstrapole başlangıç (#29.32M) ≈ {hex(int(bas))}')
    # ileri ekstrapolasyon #91.94M:
    t2 = (91_935_894 - ilk_insn) / 500000
    son = d[0] + (d[1] - d[0]) * t2
    print(f'  ekstrapole son (#91.94M) ≈ {hex(int(son))}  (eax@#84 = 0x10b4501e)')
    print(f'  boyut tahmini ≈ {int(son)-int(bas):,} bayt (~4.17M beklenir)')
else:
    print('  aday yok — aralığı genişlet')
    # tüm değişen slotları listele
    for a in adresler:
        d = seri[a]
        if len(set(d)) > 3:
            print(f'  [{hex(a)}] {len(set(d))} farklı değer: ilk={hex(d[0])} son={hex(d[-1])}')
