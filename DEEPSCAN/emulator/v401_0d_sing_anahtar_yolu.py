#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-0d: SING ANAHTARININ (EBX) SÜPÜRME-SONU KADERİ.
Süpürme-çıkışı VIP anahtarı EBX'de (mov ecx,[esi]; xor ecx,ebx). Süpürme sonu
(~#131.9M) → fail yolu arasında EBX'in uzun-sabit dönemleri ve taşındığı yer.
MOB deseni: hash2 fazında EBX sabit, verdict'te kullanılıyor."""
import json

kl = json.load(open('/home/z/my-project/work/v379/v396a_keylog.json'))
kl.sort()
# uzun sabit dönemler: ardışık kayıtlar arasında büyük insn boşlukları
print("uzun-sabit EBX dönemleri (>=200K talimat sabit):")
bolumler = []
onceki_insn = None
for i in range(len(kl) - 1):
    n1, n2 = kl[i][0], kl[i+1][0]
    if n2 - n1 >= 200_000 and 130_000_000 <= n1 <= 141_320_000:
        bolumler.append((n1, n2, kl[i][2], kl[i+1][2], kl[i+1][1]))
for n1, n2, ebx1, ebx2, yazici in bolumler[-25:]:
    print(f"  #{n1:,}→#{n2:,} ({n2-n1:,}) EBX=0x{ebx1:08x} → 0x{ebx2:08x} (yazıcı 0x{yazici:08x})")

# süpürme sonu civarı (#131.5M-132.5M) EBX
print("\n#131.5M-132.5M arası EBX değişimleri (ilk 20):")
for r in kl:
    if 131_500_000 <= r[0] <= 132_500_000:
        print(f"  #{r[0]:,} yazıcı=0x{r[1]:08x} EBX=0x{r[2]:08x} ESI=0x{r[3]:08x}")
