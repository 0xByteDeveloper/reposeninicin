#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-2e: SING verdict talimat dizisinin TAM dökümü (REGRING'den).
MOB'da gömülü cmp 0x5c454bb9 tasarım-anahtar parmak iziydi. SING'de cmp yok
(V402) — ama verdict çevresindeki TÜM talimatlar + sabitler yeniden taranır:
bayrak-tüketicisi (pushfd/jcc/setcc/cmov), tasarım ara-değeri adayı."""
import json

rr = json.load(open('/home/z/my-project/work/v379/v402b_regring.json'))
# verdict dispatch #141,307,692-706; çevre: 141,307,600-141,307,760
pencere = [r for r in rr if 141_307_600 <= r[0] <= 141_307_760]
print(f"#{pencere[0][0]:,} → #{pencere[-1][0]:,}: {len(pencere)} talimat\n")
for r in pencere:
    g = r[3]
    isaret = ''
    if 141_307_692 <= r[0] <= 141_307_706:
        isaret = '  ← VERDICT'
    print(f"#{r[0]:,} {r[1]:>10s}: {r[2]:34s} "
          f"EAX=0x{g[0]:08x} EBX=0x{g[1]:08x} ECX=0x{g[2]:08x} EDX=0x{g[3]:08x} "
          f"ESI=0x{g[4]:08x}{isaret}")

# bayrak tüketicileri
print("\n=== BAYRAK TÜKETİCİLERİ (verdict ±1K talimat) ===")
genis = [r for r in rr if 141_306_700 <= r[0] <= 141_308_700]
for r in genis:
    m = r[2].split()[0] if r[2] else ''
    if m in ('pushfd', 'pushf', 'jz', 'jnz', 'je', 'jne', 'jc', 'jnc', 'js', 'jns',
             'sete', 'setne', 'setz', 'setnz', 'cmovz', 'cmovnz', 'loop', 'loope',
             'jb', 'jbe', 'ja', 'jae', 'jl', 'jle', 'jg', 'jge', 'sahf', 'lahf'):
        print(f"  #{r[0]:,} {r[1]:>10s}: {r[2]}")
