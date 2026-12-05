#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-0a: Bölge statik hipotez testi.
Hipotez-1: CRCWRITE kaydındaki EAX = o an tamamlanan bölgenin SON adresi.
  Bölge-1 = [0x105d9984 (S15 slot15), 0x105ddedd (eax@#1)) → CRC == 0xba42e463?
Hipotez-2: tanımlayıcı-akışı [0x106f10dc+) (bayt,dword) çiftlerinde dword'lar
  bölge adresleri (başlangıç/son); 197 CRC yazımıyla eşleşir.
Yöntem: standart CRC-32 (zlib, poly 0xEDB88320 yansıtılmış) + varyant taraması
(başlangıç/final-xor kombinasyonları). UNPACKED dosyadan statik doğrulama.
"""
import json
import struct
import zlib

BASE = 0x10000000
UNP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(UNP, 'rb').read()
print(f'unpacked boyut: {len(D):,} (0x{len(D):x}) — imaj son VA = 0x{BASE+len(D):x}')

k3 = json.load(open('/home/z/my-project/work/v392/v410k3_crc_write.json'))
print(f'CRC yazımı: {len(k3)}')

# ---------- Hipotez-1: bölge-1 ----------
r1_start, r1_end, r1_crc = 0x105d9984, 0x105ddedd, 0xba42e463
off_s, off_e = r1_start - BASE, r1_end - BASE
blok = D[off_s:off_e]
print(f'\n[H1] bölge-1 [{hex(r1_start)}, {hex(r1_end)}) = {len(blok)} bayt')
print(f'  zlib.crc32 = {hex(zlib.crc32(blok) & 0xffffffff)}  (beklenen {hex(r1_crc)})')
# varyant: init 0 / final xor 0
c0 = 0
for b in blok:
    c0 = zlib.crc32(bytes([b]), c0) if False else c0  # hızlı yol yok — tablo ile
# hızlı varyant taraması: init=0, finalxor=0xffffffff vb. — tablo tabanlı
def crc32_var(data, init, finxor, poly=0xEDB88320):
    # yansıtılmış tablo
    tbl = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ poly if c & 1 else c >> 1
        tbl.append(c)
    c = init
    for b in data:
        c = tbl[(c ^ b) & 0xFF] ^ (c >> 8)
    return (c ^ finxor) & 0xffffffff
for init, fx, ad in ((0xFFFFFFFF, 0xFFFFFFFF, 'std'), (0, 0, 'init0/fin0'),
                     (0xFFFFFFFF, 0, 'initFF/fin0'), (0, 0xFFFFFFFF, 'init0/finFF')):
    v = crc32_var(blok, init, fx)
    print(f'  varyant {ad:12s} = {hex(v)} {"<= EŞLEŞTİ" if v == r1_crc else ""}')

# ---------- Hipotez-2: tanımlayıcı-akışı ----------
AKIS = 0x106f10dc
AKIS_SON = 0x106f14cd
aoff = AKIS - BASE
abin = D[aoff:AKIS_SON - BASE]
print(f'\n[H2] tanımlayıcı-akış [{hex(AKIS)}, {hex(AKIS_SON)}) = {len(abin)} bayt')
# MOB düzeni: (bayt, dword) — 5 bayt/kayıt
n5 = len(abin) // 5
kalan = len(abin) % 5
print(f'  5-bayt kayıt: {n5} + {kalan} artan')
ciftler = []
for i in range(n5):
    b = abin[i*5]
    dw = struct.unpack_from('<I', abin, i*5+1)[0]
    ciftler.append((b, dw))
print('  ilk 12 (bayt, dword):', [(hex(b), hex(d)) for b, d in ciftler[:12]])
print('  son 6:', [(hex(b), hex(d)) for b, d in ciftler[-6:]])
print('  artan (dword):', sum(1 for a, b in zip(ciftler, ciftler[1:]) if b[1] > a[1]), '/', n5-1)

# dword'lar imaj içi adres mi? CRCWRITE eax değerleriyle kesişim
eaxset = {int(r[5], 16) for r in k3}
dws = [d for _, d in ciftler]
icte = sum(1 for d in dws if BASE <= d < BASE + len(D))
eax_kesisim = sum(1 for d in dws if d in eaxset)
print(f'  dword imaj-içi: {icte}/{n5} · eax kesişimi: {eax_kesisim}/{n5}')
# ters: eax'lerin kaççı akışta?
eax_in_stream = sum(1 for e in eaxset if e in set(dws))
print(f'  eax∈akış: {eax_in_stream}/{len(eaxset)} benzersiz eax')

# bayt değerleri dağılımı
import collections
bd = collections.Counter(b for b, _ in ciftler)
print('  bayt dağılımı (ilk 10):', bd.most_common(10))

# ---------- Bölge uçları eşleşmesi: ardışık fark yok — bölge listesi akışta mı? ----------
# akış dword'ları CRC yazım sırasıyla eşleşiyor mu (sıra korunarak)?
# yazım#i eax'lerinin akıştaki konumu
pos = {d: i for i, (b, d) in enumerate(ciftler)}
sira = []
for i, r in enumerate(k3):
    e = int(r[5], 16)
    sira.append(pos.get(e, -1))
print('\n  yazım#1-20 eax akış konumu:', sira[:20])
print('  yazım#190-197 konumu:', sira[190:])
eslesen = sum(1 for s in sira if s >= 0)
print(f'  eax akışta bulundu: {eslesen}/197')

# ---------- Dev bölge: eax@#83 → #84 ----------
e83, e84 = int(k3[82][5], 16), int(k3[83][5], 16)
print(f'\n[H4-aday] eax#83={hex(e83)} eax#84={hex(e84)}')
# dev bölge [0x10749c6d adayı, eax#84) mi? CRC testi:
v84 = int(k3[83][4], 16)
for aday_bas in (0x10749c6d, e83, int(k3[81][5], 16)):
    if aday_bas < e84:
        blok = D[aday_bas - BASE:e84 - BASE]
        print(f'  dev-bölge [{hex(aday_bas)}, {hex(e84)}) = {len(blok):,} B → crc32={hex(zlib.crc32(blok) & 0xffffffff)} (beklenen {hex(v84)})')

# ---------- Tekrarlanan CRC değerleri ----------
vals = [r[4] for r in k3]
vc = collections.Counter(vals)
tekrar = {k: v for k, v in vc.items() if v > 1}
print(f'\nTekrarlanan CRC değerleri: {len(tekrar)}')
for k, v in sorted(tekrar.items(), key=lambda x: -x[1])[:8]:
    print(f'  {k} × {v}')
