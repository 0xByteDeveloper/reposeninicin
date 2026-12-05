#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-0c: v410k3 halkası (son 120k talimat #127.99M-128.12M) + kaskad-fazı
yazma olaylarından motor-2/3 yapısının çıkarımı.
Amaçlar:
 (1) M2 döngüsü talimat kümesi + tablo/okuyucu/yazım adresleri
 (2) M3 döngüsü (tablo 0x10572628, geri-sayaç) talimat kümesi
 (3) döngü-içi YAZIM talimatları = sonuç-yazım adayları (CRCWRITE2)
 (4) 0x2f7b58 (CRC sonuç halkası) kaskad-fazı yazımları
 (5) döngü çıkış yolları (sonraki faz)
"""
import json
import re
import collections

RING = '/home/z/my-project/work/v392/v410k3_olay_ring.txt'
YAZ = '/home/z/my-project/work/v392/v410k3_olay_yazma.json'

satirlar = []
for ln in open(RING, errors='replace'):
    m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', ln)
    if m:
        satirlar.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
print(f'halka: {len(satirlar)} talimat  [{satirlar[0][0]:,} .. {satirlar[-1][0]:,}]')

# ---- talimat sınıflandırma: döngü EIP frekansı
eip_say = collections.Counter(e for _, e, _ in satirlar)
print(f'benzersiz EIP: {len(eip_say)}')

# ---- M2 işaretçileri: 0x10780a9c (tablo), 0x3c791347 (maske), 0x10b77b24 (okuyucu)
m2_satir = [s for s in satirlar if '10780a9c' in s[2] or '3c791347' in s[2] or s[1] == 0x10b77b24]
print(f'\nM2 işaretli satır: {len(m2_satir)}')
m2_eip = collections.Counter(e for _, e, _ in m2_satir)
print('M2 işaret EIP\'leri:', [(hex(e), c) for e, c in m2_eip.most_common(10)])

# ---- M3 işaretçileri: 0x10572628 (tablo), 0x6426319e (maske), 0x105824db (okuyucu)
m3_satir = [s for s in satirlar if '10572628' in s[2] or '6426319e' in s[2] or s[1] == 0x105824db]
print(f'\nM3 işaretli satır: {len(m3_satir)}')
for s in m3_satir[:8]:
    print(f'  #{s[0]:,} {hex(s[1])}: {s[2]}')

# ---- hangi EIP'ler döngü çekirdeği? (en sık 25)
print('\nEn sık 25 EIP:')
for e, c in eip_say.most_common(25):
    ornek = next(t for _, ee, t in satirlar if ee == e)
    print(f'  {hex(e)} × {c}: {ornek}')

# ---- döngü-içi YAZIM talimatları (mov [..], reg / mov dword ptr [..], imm)
yazim_satir = [s for s in satirlar if re.match(r'mov\s+(dword|word|byte)?\s*ptr\s*\[', s[2]) or
               re.match(r'mov\s+\[', s[2])]
print(f'\nhalkada yazım talimatı: {len(yazim_satir)}')
for s in yazim_satir[:20]:
    print(f'  #{s[0]:,} {hex(s[1])}: {s[2]}')

# ---- 0x105824db çevresi: M3 okuyucu talimat tam metni
m3_okuyucu = [s for s in satirlar if s[1] in (0x105824db, 0x105824dc, 0x105824e0)]
if m3_okuyucu:
    print('\nM3 okuyucu tam metin:', m3_okuyucu[0][2])

# ---- kaskad-fazı yığın yazımları: 0x2f7b58 ve komşuları
yaz = json.load(open(YAZ))
print(f'\nolay_yazma: {len(yaz)} kayıt  [#{yaz[0][0]:,} .. #{yaz[-1][0]:,}]')
hedef = [y for y in yaz if y[1] in ('0x2f7b58', '0x2f7b2c', '0x2f7b5c')]
print(f'0x2f7b58/0x2f7b2c yazımı: {len(hedef)}')
for y in hedef[:15]:
    print(f'  #{y[0]:,} [{y[1]}] ← {y[3]} (eip {y[4]})')
# yazım adresi frekansı (kaskad fazında en çok yazılan yığın slotları)
adet = collections.Counter(y[1] for y in yaz)
print('\nkaskad-fazında en çok yazılan 15 yığın adresi:')
for a, c in adet.most_common(15):
    eipler = collections.Counter(y[4] for y in yaz if y[1] == a).most_common(3)
    print(f'  {a} × {c}  eip: {eipler}')
