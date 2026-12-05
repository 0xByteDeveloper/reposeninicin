#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-1d: KASKAD HARİTASI (Görev 1 kapanışı) — v411k1 verisi.
CRCFETCH (M2 okuyucu 0x10b77b24 + tablo 0x10b77b33 · M3 okuyucu 0x105824db +
tablo 0x105824ee) → motor geçişleri, bölge aralıkları, parametreler.
YAZP (tüm yazmalar #120.4M+) → sonuç yazımları (CRCWRITE2: 0x1060b35b
[motor-3, mov [edi],edx] + 0x10700585 [motor-2, mov [esi],edx]).
Çıktı: kaskadın tam haritası — kaç bölge, hangi aralıklar, sonuçlar nereye.
"""
import json
import struct
import collections

cf = json.load(open('/home/z/my-project/work/v393/v411k1_crc_fetch.json'))
print(f'CRCFETCH: {len(cf):,} kayıt [#{cf[0][0]:,} .. #{cf[-1][0]:,}]')
eip_say = collections.Counter(r[1] for r in cf)
print('EIP dağılımı:', eip_say.most_common())

veri = {'M2': [r for r in cf if r[1] == '0x10b77b24'],
        'M3': [r for r in cf if r[1] == '0x105824db']}
tablo = {'M2': [r for r in cf if r[1] == '0x10b77b33'],
         'M3': [r for r in cf if r[1] == '0x105824ee']}

# motor geçişleri: okuyucu kayıtlarını insn sırasına koy, kesintileri bul
gecisler = []
for motor in ('M2', 'M3'):
    kay = sorted(veri[motor], key=lambda r: r[0])
    if not kay:
        continue
    # kesintisiz yürüyüş segmentleri (adres + insn sürekliliği)
    seg = []
    bas_i = kay[0][0]
    bas_a = int(kay[0][2], 16)
    once_a, once_i = bas_a, kay[0][0]
    for r in kay[1:]:
        a = int(r[2], 16)
        if a != once_a + 1:
            seg.append((motor, bas_i, once_i, bas_a, once_a + 1))
            bas_i, bas_a = r[0], a
        once_a, once_i = a, r[0]
    seg.append((motor, bas_i, once_i, bas_a, once_a + 1))
    gecisler += seg

gecisler.sort(key=lambda x: x[1])
print(f'\n{len(gecisler)} motor-geçişi (kesintisiz yürüyüş):')
for motor, bi, si, b, s in gecisler:
    print(f'  {motor} #{bi:,}-#{si:,}: [{hex(b)}, {hex(s)}) = {s-b:,} B')

# tablo okumaları: motor sınıflandırma doğrulaması
for motor in ('M2', 'M3'):
    if tablo[motor]:
        tadr = [int(r[2], 16) for r in tablo[motor]]
        print(f'\n{motor} tablo-okuma: {len(tadr):,} · aralık {hex(min(tadr))}-{hex(max(tadr))}')

# ---- sonuç yazımları (CRCWRITE2) ----
yp = json.load(open('/home/z/my-project/work/v393/v411k1_yaz_pencere.json'))
print(f'\nYAZP: {len(yp):,} kayıt')
m3_yaz = [r for r in yp if r[4] == '0x1060b35b']
m2_yaz = [r for r in yp if r[4] == '0x10700585']
print(f'M3 sonuç-yazımı (0x1060b35b mov [edi],edx): {len(m3_yaz)}')
for r in m3_yaz[:10]:
    print(f'  #{r[0]:,} [{r[1]}] ← {r[3]}')
print(f'M2 sonuç-yazımı (0x10700585 mov [esi],edx): {len(m2_yaz)}')
for r in m2_yaz[:10]:
    print(f'  #{r[0]:,} [{r[1]}] ← {r[3]}')

# motor geçişleriyle sonuç yazımlarını eşleştir: geçiş bitişi + yazım zamanı
print('\n=== geçiş → sonuç eşleşmesi ===')
sonuclar = sorted(m2_yaz + m3_yaz, key=lambda r: r[0])
for motor, bi, si, b, s in gecisler[:30]:
    # geçişten sonraki ilk sonuç yazımı
    aday = [r for r in sonuclar if si <= r[0] <= si + 40000]
    etiket = aday[0] if aday else None
    print(f'  {motor} bitiş #{si:,} [{hex(b)}, {hex(s)}) '
          f'{s-b:,} B → sonuç: {("@"+str(etiket[0])+" ["+etiket[1]+"] ← "+etiket[3]) if etiket else "yok"}')

# yazmaç kanıtı: M2/M3 okuyucu kayıtlarından parametreler (ilk/son kayıt)
print('\n=== motor parametre örnekleri ===')
for motor in ('M2', 'M3'):
    kay = sorted(veri[motor], key=lambda r: r[0])
    if kay:
        r = kay[0]
        print(f'{motor} ilk: insn={r[0]:,} addr={r[2]} değer={r[4]} '
              f'eax={r[5]} ebx={r[6]} ecx={r[7]} edx={r[8]} esi={r[9]} edi={r[10]} ebp={r[11]}')
