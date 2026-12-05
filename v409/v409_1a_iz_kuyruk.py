#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-1a: MOB SVM izinin KUYRUK analizi — SVM programı bittikten sonra
(insn 424.8k-430k) ne olur? 16 slot'ın tüketicileri izde görünüyor mu?

İz kayıt formatı: [insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp]
(talimat-ÖNCESİ yazmaçlar; X talimatının etkisi X+1. satırda).
"""
import json
from collections import Counter

iz = json.load(open('/home/z/my-project/work/v387/v408k2_izp_iz.json'))
tet = json.load(open('/home/z/my-project/work/v387/v408k2_izp_tetik.json'))
print(f'iz: {len(iz)} kayıt · tetik: {len(tet)}')

def r(x):
    return int(x, 16) if isinstance(x, str) else x

# insn aralıkları
insns = [q[0] for q in iz]
print(f'insn aralığı: {min(insns):,} - {max(insns):,}')
son_adim = 424815  # v408 rekonstrüksiyonunun son dword'u
kuyruk = [q for q in iz if q[0] > son_adim + 20]
print(f'SVM-sonrası iz kaydı: {len(kuyruk)}')

# tetiklerin insn dağılımı (SVM sonrası OKP okuma var mı?)
tet_sonra = [t for t in tet if t[0] > son_adim + 20]
print(f'SVM-sonrası OKP tetiği: {len(tet_sonra)}')
for t in tet_sonra[:10]:
    print(f'  #{t[0]:,} addr=0x{int(t[1],16):08x} size={t[2]}')

# kuyruktaki EIP dağılımı
eipc = Counter(q[1] for q in kuyruk)
print('\nkuyruk EIP dağılımı (ilk 15):')
for e, c in eipc.most_common(15):
    print(f'  {e} ×{c}')

# slot bölgesi okuma/yazma: esp=0x2f7a64, slotlar [esp+0..64)
# kuyrukta esp'ye göre bellek erişimi görünmez (iz sadece yazmaç) —
# ama EBP/ESP değerleri ve EIP zinciri SVM-sonrası akışı gösterir
print('\nkuyruk ilk 40 talimat (insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp):')
for q in kuyruk[:40]:
    print(f'#{q[0]:>7} {q[1]} eax={q[2]} ebx={q[3]} ecx={q[4]} edx={q[5]} esi={q[6]} edi={q[7]} ebp={q[8]} esp={q[9]}')

# EBP değerlerinin evrimi kuyrukta
ebps = [(q[0], q[8]) for q in kuyruk]
degisim = [(i, a, b) for (i, a), (j, b) in zip(ebps, ebps[1:]) if a != b]
print(f'\nkuyrukta EBP değişimi: {len(degisim)}')
for i, a, b in degisim[:20]:
    print(f'  #{i:,} {a} → {b}')
