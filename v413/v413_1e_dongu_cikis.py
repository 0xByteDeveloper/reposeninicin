#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1e: SABİT DÖNGÜNÜN ÇIKIŞI + HÜKÜM TÜKETİMİ (#127.2M-#127.5M).
Soru: ~127-iterasyonlu döngü ne zaman/how biter? Çıkış anındaki yuva durumu?
Yöntem: yaz_pencere [#127.0M, #127.5M] yazım envanteri + son okuma halkası
  + KEYLOG son kayıtları + GMFN#2'ye giden yol.
"""
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
yaz = json.load(open(f'{W}/v413k1_yaz_pencere.json'))
print(f'yaz_pencere: {len(yaz):,} kayıt #{yaz[0][0]:,}-#{yaz[-1][0]:,}')

# döngü çıkışı penceresi
son = [r for r in yaz if 127_200_000 <= r[0] <= 127_500_000]
print(f'[#127.2M, #127.5M] yazım: {len(son):,}')
slot = Counter(r[1] for r in son)
print('en çok yazılan yuvalar:')
for s, c in slot.most_common(14):
    print(f'  [{s}]: {c:,}')

# her sıcak yuvanın DEĞER aralığı ve zaman yapısı
print('\nsıcak yuvaların değer/yapı özeti:')
for s, c in slot.most_common(8):
    deger = [int(r[3], 16) for r in son if r[1] == s]
    benzersiz = len(set(deger))
    ornek = [hex(v) for v in deger[:6]]
    print(f'  [{s}] {c:,} yazım · benzersiz {benzersiz} · ilk değerler {ornek}')

# 0x2f7100-0x2f7110 (M2/M3 alanı) yazımlarının zaman dizisi (döngü sonunda)
print('\n[0x2f7100-0x2f7110] yazımları #127.2M+:')
for r in son:
    a = int(r[1], 16)
    if 0x2f7100 <= a <= 0x2f7110:
        print(f'  #{r[0]:,} [{r[1]}] = {r[3]} @EIP {r[4]}')

# KEYLOG son 10
kl = json.load(open(f'{W}/v413k1_keylog.json'))
print('\nKEYLOG son 6 (insn, yazanEIP, EBX, ESI, EBP):')
for r in kl[-6:]:
    print(f'  #{r[0]:,} 0x{r[1]:08x} EBX=0x{r[2]:08x} ESI=0x{r[3]:08x} EBP=0x{r[4]:08x}')

# KEYLOG zaman dağılımı — döngü kaç kez EBX döngüsü yapar
kb = Counter((r[0] // 250_000) * 250_000 for r in kl)
print('\nKEYLOG EBX-değişimi / 250k kova (son 10):')
for k in sorted(kb)[-10:]:
    print(f'  #{k:,}: {kb[k]:,}')
