#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1k: 10 ERKEN YÜRÜYÜŞ (#128,037,349-#128,056,225) İÇERİK ANALİZİ.
0x10be9676 döngüsü neyi hashediyor? Modül bölgesi okumuyor (mod_reads boş)
→ BELLEK-İÇİ ad tablosu (IAT çözümlemesi .data'daki isim tablosundan?) veya
VM bayt-kod yürüyüşü. Ring'den: yürüyüş gövdesindeki okuma adresleri + sonu.
"""
import re

ring = []
for ln in open('/home/z/my-project/work/v393/v411k1_olay_ring.txt'):
    if ln.startswith('# OLAY') or ln.startswith('# regs'):
        continue
    m = re.match(r'^#(\d+)\s+(0x[0-9a-f]+):\s+(.*)$', ln.strip())
    if m:
        ring.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))
ringd = {n: (e, t) for n, e, t in ring}

# yürüyüş-1 gövdesi: #128,037,349-#128,037,517 (4 yineleme)
print('== ERKEN YÜRÜYÜŞ-1 GÖVDESİ #128,037,349-#128,037,560 ==')
for n, e, t in ring:
    if 128_037_349 <= n <= 128_037_560:
        print(f'  #{n:,} 0x{e:08x}: {t}')

# GetUserObjectInformationW çağrısı çevresi (#128,042,713) — yürüyüş-5 içinde mi?
print('\n== GUOI ÇAĞRISI ÇEVRESİ #128,042,690-#128,042,760 ==')
for n, e, t in ring:
    if 128_042_690 <= n <= 128_042_760:
        print(f'  #{n:,} 0x{e:08x}: {t}')
