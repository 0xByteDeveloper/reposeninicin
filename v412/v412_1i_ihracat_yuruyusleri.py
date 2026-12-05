#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1i: İHRACAT-YÜRÜYÜŞLERİNİN TAM ENVANTERİ (halka #128,021,565-#128,141,564).
İhracat karma-döngüsü imzası: 0x10be9676 'ja 0x10613cd9' (EAX=karma değerleri).
Her yürüyüşün: başlangıç-bitiş, bulunan hedef (ECX son değeri), KAÇ isim
denendi. Başarısız yürüyüş (eşleşme yok) = tetikleyici adayı.
Ayrıca: MZ kontrolü aile EIP'leri (0x1077ac14 vb.) kaçıncı kez görülüyor.
"""
import re

ring = []
for ln in open('/home/z/my-project/work/v393/v411k1_olay_ring.txt'):
    if ln.startswith('# OLAY') or ln.startswith('# regs'):
        continue
    m = re.match(r'^#(\d+)\s+(0x[0-9a-f]+):\s+(.*)$', ln.strip())
    if m:
        ring.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))

# ihracat-döngüsü yinelemeleri
loops = [k for k, (n, e, t) in enumerate(ring) if e == 0x10be9676]
print(f'ihracat-karma-döngüsü yinelemeleri: {len(loops)}')

# yürüyüşleri grupla: ardışık yinelemeler (100 talimattan az arayla aynı yürüyüş)
yuruyusler = []
for k in loops:
    n = ring[k][0]
    if yuruyusler and n - yuruyusler[-1]['son_n'] < 400:
        yuruyusler[-1]['son_n'] = n
        yuruyusler[-1]['iter'] += 1
    else:
        yuruyusler.append({'bas_n': n, 'son_n': n, 'iter': 1})
print(f'yürüyüş grupları: {len(yuruyusler)}')
for y in yuruyusler:
    print(f"  #{y['bas_n']:,}-#{y['son_n']:,} iter={y['iter']}")

# her grubun bitişinden SONRAKI 60 talimat: sonuç (ECX=hedef adres mi? sıfır mı?)
for y in yuruyusler:
    k0 = next((k for k, (n, e, t) in enumerate(ring) if n >= y['son_n'] + 1), None)
    if k0 is None:
        continue
    print(f"\n== yürüyüş #{y['bas_n']:,} SONRASI ==")
    for n, e, t in ring[k0:k0+36]:
        print(f'  #{n:,} 0x{e:08x}: {t}')
    break  # önce ilkini detaylı — sonra hepsi özet
