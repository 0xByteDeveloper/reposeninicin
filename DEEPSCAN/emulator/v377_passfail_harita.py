#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2l: TÜM kontrol noktalarının PASS/FAIL haritası (v377b eips_log).

Her vAdd için: EDX + EAX == 0 → PASS (ZF=1). FAIL olanlar = çatlak tespiti!
Fetch+vAdd eşleşmesi: fetch (kaynak, k) → vAdd (EDX, EAX).
Zaman aralıkları: kontrol kümesi #123.2M, tekrarlar #127.4M-#128.0M, verdict #128.09M.
"""
import json
from collections import Counter

V = '/home/z/my-project/work/v377'
M = 0xFFFFFFFF
recs = sorted(json.load(open(f'{V}/v377b_eips_log.json')), key=lambda r: r[0])

VADD = {0x1055129c: 'vAdd-a', 0x10b8f6bb: 'vAdd-b', 0x1076243e: 'vAdd-c', 0x1056fc23: 'vAdd-d'}
FETCH = {0x10be1192: 'X1', 0x105b8810: 'X2', 0x107352e4: 'X3', 0x10741c42: 'X4', 0x10b66d03: 'X5'}

print("=== TÜM vAdd KAYITLARI: PASS/FAIL (EDX+EAX==0) ===")
sonuc = []
for r in recs:
    if r[1] in VADD:
        insn, eip, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
        toplam = (EAX + EDX) & M
        pf = 'PASS' if toplam == 0 else 'FAIL'
        sonuc.append((insn, VADD[eip], EDX, EAX, EBX, pf))

pass_say = sum(1 for s in sonuc if s[5] == 'PASS')
print(f"toplam vAdd: {len(sonuc)}, PASS: {pass_say}, FAIL: {len(sonuc)-pass_say}")
print("\nFAIL olanlar:")
for insn, ad, EDX, EAX, EBX, pf in sonuc:
    if pf == 'FAIL':
        print(f"  #{insn:>11,} {ad}: EDX={EDX:08x} EAX={EAX:08x} toplam={(EAX+EDX)&M:08x} EBX={EBX:08x}")
print("\nPASS olanlar:")
for insn, ad, EDX, EAX, EBX, pf in sonuc:
    if pf == 'PASS':
        print(f"  #{insn:>11,} {ad}: EDX={EDX:08x} EAX={EAX:08x} EBX={EBX:08x}")

# FAIL'lerin kümelenmesi: hangi aralıkta?
print("\n=== FAIL ZAMAN DAĞILIMI ===")
fails = [s[0] for s in sonuc if s[5] == 'FAIL']
if fails:
    kova = Counter((n - 123_000_000) // 250_000 for n in fails)
    for k in sorted(kova):
        print(f"  #{123_000_000 + k*250_000:,}..: {kova[k]}")

# fetch kaynak tablolarının bölgesel dağılımı (zamanla)
print("\n=== FETCH KAYNAK BÖLGELERİ (zaman sırasıyla benzersizleşmiş) ===")
for r in recs:
    if r[1] in FETCH:
        insn, eip, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
        bolge = ('0x1071a6xx-tablo' if 0x1071a600 <= EBP < 0x1071ac00 else
                 '0x10562fxx' if 0x10562f00 <= EBP < 0x10563000 else
                 '0x10569bxx' if 0x10569900 <= EBP < 0x1056a000 else
                 '0x105e0exx' if 0x105e0e00 <= EBP < 0x105e0f00 else
                 '0x1071a8xx' if 0x1071a800 <= EBP < 0x1071aa00 else hex(EBP))
        print(f"  #{insn:>11,} {FETCH[eip]}: EBP=0x{EBP:08x} [{bolge}] k=0x{EBX:08x}")
