#!/usr/bin/env python3
"""V384-1a: Y135 EIP-hizalamalı iz-iterasyon (kurulum fazı).
Motor izini (insn→EIP) v378j GERÇEK tam iziyle (insn→EIP) hizalar;
ilk ayrılma noktasını, ayrılma ANINDAKI register durumunu ve gerçek
izdeki o talimatı raporlar. ESP/EBP derinlik-fark cebri için hammadde.
"""
import json

GERCEK = {}
for line in open('/home/z/my-project/work/v378/v378j_tamiz.txt'):
    p = line.split()
    if len(p) == 2:
        GERCEK[int(p[0])] = int(p[1], 16)

MOTOR = {}
for line in open('/tmp/kurulum_eipiz.txt'):
    p = line.split()
    if len(p) == 2:
        MOTOR[int(p[0])] = int(p[1], 16)

ins0 = min(MOTOR)
ortak = sorted(set(MOTOR) & set(GERCEK))
print(f"motor izi: {len(MOTOR)} insn ({ins0:,}..{max(MOTOR):,})")
print(f"gerçek iz: {len(GERCEK)} insn ({min(GERCEK):,}..{max(GERCEK):,})")
print(f"örtüşen: {len(ortak)}")

# ilk ayrılma
ayrilma = None
onceki_ayni = 0
for i in ortak:
    if MOTOR[i] != GERCEK[i]:
        ayrilma = i
        break
    onceki_ayni = i
if ayrilma is None:
    print("TÜM örtüşen aralıkta EIP birebir AYNI!")
    print(f"  son ortak insn: #{onceki_ayni:,} (fark: {max(ortak)-onceki_ayni} insn ilerisi iz dışı)")
else:
    print(f"\nİLK EIP AYRILMASI: #{ayrilma:,} (+{ayrilma-ins0})")
    print(f"  gerçek EIP: {GERCEK[ayrilma]:#x}")
    print(f"  motor  EIP: {MOTOR[ayrilma]:#x}")
    print("  --- ayrılma öncesi son 12 ortak talimat (gerçek EIP'ler) ---")
    for i in [x for x in ortak if ayrma(x)] if False else [x for x in ortak if ayrilma-12 <= x < ayrilma]:
        mark = '  ✓' if i in MOTOR and MOTOR[i] == GERCEK[i] else '  ?'
        print(f"  #{i:,} (+{i-ins0:>4}){mark} gerçek={GERCEK[i]:08x} motor={MOTOR.get(i,0):08x}")
    print("  --- ayrılma sonrası 8 talimat (gerçek vs motor) ---")
    for i in [x for x in ortak if ayrilma <= x < ayrilma+8]:
        print(f"  #{i:,} (+{i-ins0:>4}) gerçek={GERCEK[i]:08x} motor={MOTOR.get(i,0):08x}"
              f"{'  AYNI' if GERCEK[i]==MOTOR.get(i) else '  FARK'}")

    # yeniden-birleşme kontrolü: ayrılma sonrası motor gerçekle kesişiyor mu?
    kesişme = [i for i in ortak if i > ayrilma and MOTOR[i] == GERCEK[i]]
    print(f"\n  ayrılma sonrası yeniden-birleşme: {len(kesişme)} insn aynı EIP"
          + (f" (ilk: #{kesişme[0]:,} +{kesişme[0]-ayrilma} sonra)" if kesişme else ""))
