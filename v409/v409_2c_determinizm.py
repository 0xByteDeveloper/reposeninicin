#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-2c: DETERMİNİZM + SÖZLÜK KARŞILAŞTIRMASI.
(1) v408k2 ↔ v409k1 (MOB, örtüşen pencere 406k-424.8k) — iz birebir mi?
(2) v409s1 ↔ v409s2 (SING, örtüşen pencere 150k-551k) — iz birebir mi?
(3) MOB ↔ SING slot-değer sözlüğü örtüşmesi (aynı VM yazılımı kanıtı).
(4) CRC yazımları v408k2 ↔ v409k1 ↔ v409k2 (32'şer) — değer birebir mi?
"""
import json
from collections import Counter

def iz_yukle(yol):
    return [(int(r[0]), int(r[1], 16), *[int(x, 16) for x in r[2:]])
            for r in json.load(open(yol))]

def karsilastir(a, b, ad, pencere=None):
    if pencere:
        a = [q for q in a if pencere[0] <= q[0] <= pencere[1]]
        b = [q for q in b if pencere[0] <= q[0] <= pencere[1]]
    print(f'{ad}: A={len(a)} kayıt · B={len(b)} kayıt', end='')
    if len(a) != len(b):
        # ortak insn'lerde karşılaştır
        da = {q[0]: q for q in a}
        db = {q[0]: q for q in b}
        ortak = sorted(set(da) & set(db))
        esit = sum(1 for i in ortak if da[i] == db[i])
        print(f' · ortak insn {len(ortak):,} · birebir {esit:,}/{len(ortak):,} '
              f'(%{100*esit/max(1,len(ortak)):.2f})')
    else:
        esit = sum(1 for x, y in zip(a, b) if x == y)
        print(f' · birebir {esit}/{len(a)} (%{100*esit/max(1,len(a)):.2f})')

print('=== (1) MOB determinizm: v408k2 ↔ v409k1 ===')
k1 = iz_yukle('/home/z/my-project/work/v387/v408k2_izp_iz.json')
k2 = iz_yukle('/home/z/my-project/work/v390/v409k1_izp_iz.json')
karsilastir(k1, k2, 'örtüşme (406k-424.8k)', (406000, 424800))

print('\n=== (2) SING determinizm: v409s1 ↔ v409s2 ===')
s1 = iz_yukle('/home/z/my-project/work/v391/v409s1_izp_iz.json')
s2 = iz_yukle('/home/z/my-project/work/v391/v409s2_izp_iz.json')
karsilastir(s1, s2, 'örtüşme (150k-550k)', (150000, 550000))

print('\n=== (3) MOB ↔ SING SLOT-DEĞER SÖZLÜĞÜ ===')
mob = json.load(open('/home/z/my-project/work/v390/v409_svm_tam_program.json'))
sing = json.load(open('/home/z/my-project/work/v391/v409_sing_svm_program.json'))
def slot_degerler(prog):
    deger = set()
    for a in prog['adimlar']:
        for eax, dv in a.get('slot_yaz', []):
            if eax % 4 == 0 and eax < 64:
                deger.add(dv if isinstance(dv, int) else int(dv, 16))
    return deger
def dondur(x):
    return x if isinstance(x, int) else int(x, 16)
mobv = slot_degerler(mob)
singv = slot_degerler(sing)
ortak = mobv & singv
print(f'MOB benzersiz slot-değeri: {len(mobv)} · SING: {len(singv)} · ORTAK: {len(ortak)}')
print('ortak değerler:', sorted(f'0x{v:x}' for v in sorted(ortak))[:24])
# EBP çerçeve değerleri karşılaştır
def ebp_degerler(prog):
    return {dondur(d) for _, _, d in prog['ebp_yaz']}
me, se = ebp_degerler(mob), ebp_degerler(sing)
print(f'\nEBP-değer sözlüğü: MOB {len(me)} · SING {len(se)} · ORTAK {len(me & se)}')
print('ortak örnekler:', sorted(f'0x{v:x}' for v in sorted(me & se))[:20])

print('\n=== (4) CRC YAZIM DETERMİNİZMİ (32 pencere) ===')
c1 = json.load(open('/home/z/my-project/work/v387/v408k2_crc_write.json'))[:32]
c2 = json.load(open('/home/z/my-project/work/v390/v409k1_crc_write.json'))[:32]
c3 = json.load(open('/home/z/my-project/work/v390/v409k2_crc_write.json'))[:32]
for ad, a, b in [('v408k2↔v409k1', c1, c2), ('v408k2↔v409k2', c1, c3)]:
    esit = sum(1 for x, y in zip(a, b) if x[0] == y[0] and x[4] == y[4])
    print(f'  {ad}: {esit}/32 (insn+CRC değeri birebir)')
