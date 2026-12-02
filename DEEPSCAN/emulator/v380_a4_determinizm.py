#!/usr/bin/env python3
"""V380 Analiz A4 (kesin): EBP→yazar-site determinizmi — keylog üzerinden (ring'siz).
Artık model kesin: keylog EBP = mevcut handler girişi; dispatch hedefi = EBP+delta = sonraki kaydın EBP'si.
Aynı EBP (handler) hep aynı yazar-site'e mi götürüyor? (V379'un '232 çakışma' iddiasının gerçek testi)
+ ja sitelerinin faz/insn konumları + 0x10bca97f hash döngüsü girişi.
"""
import re, json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'

kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))

def faz(r):
    n, eip, ebx, esi, ebp = r
    if 128_056_200 <= n <= 128_067_000 and 0x10615b00 <= esi <= 0x10616000:
        return 'slot'
    if n > 128_067_000:
        return 'bytecode'
    return 'öncü'

# ---- EBP→yazar-site determinizmi ----
ebp2sites = defaultdict(list)
for r in kl:
    ebp2sites[r[4]].append((r[1], r[0], faz(r), r[3]))  # (yazar EIP, insn, faz, ESI)

cakisan = {v: lst for v, lst in ebp2sites.items() if len({x[0] for x in lst}) > 1}
print(f"toplam keylog: {len(kl)}, benzersiz EBP (handler girişi): {len(ebp2sites)}")
print(f"EBP→yazar-site ÇAKIŞAN: {len(cakisan)}")
for v, lst in sorted(cakisan.items()):
    print(f"  handler {v:#x}:")
    for eip, n, f, esi in lst:
        print(f"     yazar {eip:#x}  #{n}  faz={f}  ESI={esi:#x}")

# faz bazlı tekrar
faz_baz = defaultdict(Counter)
for r in kl:
    faz_baz[faz(r)][r[4]] += 1
for f, c in faz_baz.items():
    print(f"faz {f}: {sum(c.values())} kayıt, {len(c)} benzersiz handler, en çok ziyaret: {c.most_common(3)}")

# ---- handler-giriş → yazar-site (faz bazlı determinizm) ----
# aynı handler farklı fazlarda farklı yazar kullanabilir mi? (meşru olabilir)
for f in ('öncü', 'slot'):
    e2s = defaultdict(set)
    for r in kl:
        if faz(r) == f:
            e2s[r[4]].add(r[1])
    ck = {v: s for v, s in e2s.items() if len(s) > 1}
    print(f"\nfaz={f}: {len(e2s)} handler, çakışan: {len(ck)}")
    for v, s in sorted(ck.items())[:6]:
        print(f"   handler {v:#x} → yazarlar {sorted(hex(x) for x in s)}")

# ---- ring: ja sitelerinin insn konumları + hash döngüsü girişi ----
def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
ja_siralar = defaultdict(list)
hash_giris = []
for i, (n, a, t) in enumerate(ring):
    if re.match(r'ja\b', t):
        ja_siralar[a].append(n)
    if a == 0x10bca97f:
        hash_giris.append(i)

print(f"\n=== ja siteleri: insn aralıkları ===")
for a, ns in sorted(ja_siralar.items()):
    print(f"  {a:#x}: {len(ns)}×  #{ns[0]:,} → #{ns[-1]:,}")

print(f"\n0x10bca97f (hash döngüsü) ring konumları: {len(hash_giris)}")
if hash_giris:
    i0 = hash_giris[0]
    print(f"  ilk görünüm: #{ring[i0][0]:,}")
    print(f"  öncesi (12 talimat):")
    for j in range(max(0, i0 - 12), i0 + 4):
        print(f"    #{ring[j][0]:,} {ring[j][1]:#x}: {ring[j][2]}")

# slot fazı bitişi ile hash döngüsü ilişkisi
slot_son = max(r[0] for r in kl if faz(r) == 'slot')
print(f"\nslot fazı son yazar: #{slot_son:,}")
print(f"hash döngüsü ilk insn: #{ring[hash_giris[0]][0]:,}" if hash_giris else "yok")
