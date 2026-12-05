#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-2a: 161 CRC SONUCUNUN TÜKETİMİ — karşılaştırma noktası avı.

V407 verisi: CRCWRITE 161 yazma, hepsi [0x2f7b58] (EIP 0x106141e9).
V408 sorusu: CRC yazıldıktan sonra OKUNUP KARŞILAŞTIRILIYOR MU?
  (1) son_okuma'daki [0x2f7b58] okumaları (10.163) tara:
      crc_write[i].crc değerinin yazımdan SONRAKİ okumaları → (yazım_insn, okuma_insn, EIP)
  (2) okuyan EIP sınıflandırma: cmp/test akışına bağlanan nokta
  (3) zaman dağılımı: CRC yazımı ile okuması arasındaki insn mesafesi
"""
import json
from collections import Counter, defaultdict

cw = json.load(open('/home/z/my-project/work/v385/v407k2_crc_write.json'))
# format: (insn, eip, addr, size, value, eax..ebp)
print(f"CRC yazma: {len(cw)} kayıt")
yazma = [(int(r[0]), int(r[4], 16)) for r in cw]

so = json.load(open('/home/z/my-project/work/v385/v407k2_son_okuma.json'))
# format: (insn, addr, value, eip)
okuma = [(int(r[0]), int(r[2], 16), int(r[3], 16)) for r in so if r[1] == '0x2f7b58']
print(f"[0x2f7b58] okuma: {len(okuma)} kayıt (insn #{okuma[0][0]:,}+)")
print(f"okuma insn aralığı: #{okuma[0][0]:,} - #{okuma[-1][0]:,}")

# CRC değerlerinin yazım-sonrası okumaları
eslesme = []
for winsn, crc in yazma:
    sonraki = [(oinsn, oeip) for (oinsn, oval, oeip) in okuma
               if oinsn > winsn and oval == crc]
    if sonraki:
        eslesme.append((winsn, crc, sonraki[0]))
print(f"\nyazım-sonrası AYNI-DEĞER okuma: {len(eslesme)}/{len(yazma)}")

# her CRC için ilk okuma mesafesi
print("\n=== İLK 30 EŞLEŞME (yazım → okuma) ===")
for winsn, crc, (oinsn, oeip) in eslesme[:30]:
    print(f"  yazım #{winsn:,} CRC=0x{crc:08x} → okuma #{oinsn:,} "
          f"(+{oinsn-winsn:,} insn) @EIP 0x{oeip:08x}")

# okuyan EIP dağılımı
eip_sayac = Counter(oeip for _, _, (_, oeip) in eslesme)
print("\n=== OKUYAN EIP DAĞILIMI (ilk 15) ===")
for eip, n in eip_sayac.most_common(15):
    print(f"  0x{eip:08x}: {n}")

# mesafe dağılımı
mesafe = [o - w for w, _, (o, _) in eslesme]
if mesafe:
    print(f"\nmesafe: min={min(mesafe):,} medyan={sorted(mesafe)[len(mesafe)//2]:,} "
          f"maks={max(mesafe):,}")

# Ek analiz: okuma değerlerinin genel profili — slot ne amaçla okunuyor?
deger_profili = Counter()
for _, oval, _ in okuma:
    if 0x10000000 <= oval < 0x10c03000:
        deger_profili['imaj-adresi'] += 1
    elif oval < 0x10000:
        deger_profili['küçük(<64K)'] += 1
    elif oval == 0xffffffff:
        deger_profili['0xffffffff'] += 1
    else:
        deger_profili['diğer'] += 1
print(f"\n=== SLOT OKUMA DEĞER PROFİLİ ({len(okuma)}) ===")
for k, v in deger_profili.items():
    print(f"  {k}: {v}")

# CRC yazım anları ile okuma anlarının FAZ kesişimi:
# erken CRC yazımları (#840k-#3M) okuma penceresi (#10.8M+) öncesi — kaç CRC kapsanıyor?
kapsanan = sum(1 for w, _ in yazma if w >= okuma[0][0])
print(f"\nokuma penceresi sonrası yazılan CRC: {kapsanan}/{len(yazma)}")
