#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-3b: SING tanımlayıcı adayının çalışma-zamanı çözümü.
Aday [0x10ae344f+) şifreli (statik dword'lar rastgele). V410'da izlenen
3 tam geçiş: #446k-559k, #895k-899k, #1.37M-1.45M — SING SVM programının
(v410_3a: 6.406 adım) adımları bu pencerelerde tanımlayıcı çözümlemesi
içermeli. Yöntem: pencere içindeki adımların slot_yaz/dec_dword değerlerini
çıkar; MOB tanımlayıcı-akışı yasası (bölge geçişi → anahtar güncelle →
slot yaz → motor çağrısı) ile karşılaştır.
"""
import json
import struct
import collections

BASE = 0x10000000
UNP = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
D = open(UNP, 'rb').read()

sp = json.load(open('/home/z/my-project/work/v392/v410_3a_sing_program.json'))
adim = sp['adimlar']
print(f'SING programı: {len(adim)} adım')

# adım insn alanları: insn_bayt / insn_dword
def insnof(a):
    return a.get('insn_bayt') or 0

pencereler = [(440_000, 560_000, 'geçiş-1'), (890_000, 900_000, 'geçiş-2'),
              (1_370_000, 1_460_000, 'geçiş-3')]
for lo, hi, ad in pencereler:
    sec = [a for a in adim if lo <= insnof(a) <= hi]
    print(f'\n=== {ad} [#{lo:,}, #{hi:,}]: {len(sec)} adım ===')
    if not sec:
        continue
    # slot yazımları
    slots = collections.Counter()
    degerler = []
    for a in sec:
        for s, v in a.get('slot_yaz', []):
            slots[s] += 1
            degerler.append((insnof(a), s, v))
    print('slot dağılımı:', dict(slots.most_common(10)))
    print('ilk 12 yazım (insn, slot, değer):')
    for t, s, v in degerler[:12]:
        print(f'  #{t:,} slot{s} ← {hex(v)} ({v})')
    # dec_dword değerleri — imaj adresi mi?
    dd = [a['dec_dword'] for a in sec if 'dec_dword' in a]
    if dd:
        icte = sum(1 for d in dd if BASE <= d < BASE + len(D))
        print(f'dec_dword: {len(dd)} · imaj-içi {icte} · ilk 8: {[hex(d) for d in dd[:8]]}')
    # ilerleme kayıtları
    il = [a['ilerleme'] for a in sec if 'ilerleme' in a]
    if il:
        print(f'ilerleme: {len(il)} · ilk 4: {il[:4]}')

# geçiş-1 penceresindeki TÜM benzersiz slot değerleri — MOB sözlüğüyle kesişim
mob_sozluk = {0x200800a, 0x3008016, 0x1db0, 0x1db1, 0x2f7fa4, 0x2f7fc4,
              0x46, 0x82, 0x86, 0x13, 0x105d9984, 0x10747efb, 0x93c, 0x2364}
sec1 = [a for a in adim if 440_000 <= insnof(a) <= 560_000]
deger1 = set()
for a in sec1:
    for s, v in a.get('slot_yaz', []):
        deger1.add(v)
    if 'dec_dword' in a:
        deger1.add(a['dec_dword'])
print(f'\ngeçiş-1 benzersiz değer: {len(deger1)}')
print('MOB sözlüğü kesişimi:', [hex(v) for v in deger1 if v in mob_sozluk])

# Tanımlayıcı adayının şifresiz KARŞILIĞI aranıyor: geçişlerdeki dec değerleri
# aday bloğunun (dword,byte) çiftleriyle XOR-ilişkisi var mı?
# aday çiftleri:
ADAY = 0x10ae344f
blok = D[ADAY - BASE:0x10ae35d1 - BASE]
adw = [struct.unpack_from('<I', blok, i * 5)[0] for i in range(76)]
ab = [blok[i * 5 + 4] for i in range(76)]
# geçiş-1 dec_dword'ları ile aday dword'ları XOR → sabit anahtar mı?
dd1 = [a['dec_dword'] for a in sec1 if 'dec_dword' in a]
print(f'\ngeçiş-1 dec_dword sayısı: {len(dd1)} · aday dword: 76')
n = min(len(dd1), 76)
xorlar = [dd1[i] ^ adw[i] for i in range(n)]
if n > 4:
    print('ilk 8 XOR (dec_dword ⊕ aday_dword):', [hex(x) for x in xorlar[:8]])
    print('XOR hepsi eşit mi:', len(set(xorlar)) == 1, '· benzersiz:', len(set(xorlar)))
# kaydırmalı deneme (aday ters sırada okunuyor olabilir — AŞAĞI yürüyen)
adw_ters = list(reversed(adw))
xorlar2 = [dd1[i] ^ adw_ters[i] for i in range(n)]
if n > 4:
    print('ters sırada XOR ilk 8:', [hex(x) for x in xorlar2[:8]])
    print('ters benzersiz:', len(set(xorlar2)))
