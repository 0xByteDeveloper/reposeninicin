#!/usr/bin/env python3
"""V380 Analiz D2: ilerleyen yazmanın kimliği + 38 hücrenin tam haritası.
"""
import json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
yw = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))

CEV = 33_488
sf = [r for r in kl if 126_650_000 <= r[0] <= 127_200_000]
periyot = 1096
cevler = []
i = 0
while i + periyot < len(sf):
    cevler.append((sf[i][0], sf[i + periyot][0]))
    i += periyot

# 3 çevrimi birden incele: ilerleme hızı doğrulaması
for k in range(len(cevler) - 3, len(cevler)):
    a, b = cevler[k]
    yy = [(insn, int(ad, 16), sz, eip, int(v, 16)) for insn, ad, sz, eip, v in yw if a <= insn < b]
    # ilerleyen yazma: son yazmalar arasında adresi 0x2f72xx olan
    ozel = [r for r in yy if 0x2f7200 <= r[1] <= 0x2f7210]
    print(f"çevrim #{a:,}-{b:,}: toplam {len(yy):,} yazma, 0x2f72xx yazmaları: {len(ozel)}")
    for r in ozel[:6]:
        print(f"   #{r[0]:,} addr={r[1]:#x} sz={r[2]} eip={r[3]} değer={r[4]:#x}")

# 38 hücrenin tam dökümü (bir çevrimde)
a, b = cevler[-1]
yy = [(insn, int(ad, 16), sz, eip, int(v, 16)) for insn, ad, sz, eip, v in yw if a <= insn < b]
ad_sayac = Counter()
ad_deger = defaultdict(Counter)
ad_sz = defaultdict(Counter)
ad_eip = defaultdict(Counter)
for insn, ad, sz, eip, v in yy:
    ad_sayac[ad] += 1
    ad_deger[ad][v] += 1
    ad_sz[ad][sz] += 1
    ad_eip[ad][eip] += 1
print(f"\n=== ÇEVRİM HÜCRE HARİTASI ({len(ad_sayac)} benzersiz adres) ===")
for ad in sorted(ad_sayac):
    degerler = ad_deger[ad].most_common(3)
    dz = f"{list(ad_sz[ad].items())}"
    print(f"  {ad:#x}: {ad_sayac[ad]:4d}× sz={dz} değerler={[f'{v:#x}×{c}' for v, c in degerler]} eip={ad_eip[ad].most_common(2)}")

# yazma sırası: ilk 30 yazma (çevrim başı) — VM yığın makinesi kalıbı
print(f"\n=== ÇEVRİM İLK 30 YAZMA ===")
for r in yy[:30]:
    print(f"   #{r[0]:,} addr={r[1]:#x} sz={r[2]} değer={r[4]:#x} eip={r[3]}")
