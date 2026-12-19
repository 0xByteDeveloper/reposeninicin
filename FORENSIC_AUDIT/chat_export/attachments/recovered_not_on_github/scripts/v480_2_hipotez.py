#!/usr/bin/env python3
# V480-2: OFT şifre formülü hipotez testleri
import json, struct

akan = json.load(open('/home/z/my-project/scripts/v480_oft_akis.json'))
sifreli = [k for k in akan if not k['aeslesme'] and k['orij'] != 0]
print(f"şifreli girdi: {len(sifreli)}")

# ── H1: bayt-ikame + dönme? ─────────────────────────────────────────
# özgün değerlerin yüksek 3 baytı sabit desen (00 0e 4x) — baytları hizala
def le(v): return [v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >> 24) & 255]
kayit = []
for k in sifreli:
    kayit.append((k['dll'], k['idx'], le(k['orij']), le(k['fu'])))
# özgün bayt1 (0x4e/0x4f/0x5x) → şifreli baytlarda sabit eşleme var mı?
from collections import defaultdict
esle = defaultdict(lambda: defaultdict(int))
for dll, idx, ob, fb in kayit:
    for rot in range(4):
        # orij[1] (isim-tablosu yüksek baytı) her rot hizasında dene
        if ob[1] == fb[(rot) % 4] if False else False:
            pass
# doğrudan: her şifreli girdide 0x0e (orij[2]) hangi şifreli bayta gidiyor?
# orij[2]=0x0e herkeste — şifreli 4 bayttan hangisi SABİT tekrar ediyor?
tumfb = defaultdict(int)
for dll, idx, ob, fb in kayit:
    for b in fb: tumfb[b] += 1
sabit = [b for b, n in tumfb.items() if n >= len(kayit) * 0.5]
print("şifreli baytlarda >%50 tekrar eden değerler:", [hex(b) for b in sabit])

# ── H2: LCG akış — stream[i+1] = a*stream[i] + c mod 2^32 ───────────
M = 1 << 32
st = [k['akis'] for k in sifreli]
def lcg_coz(s0, s1, s2):
    # s1 = a*s0 + c; s2 = a*s1 + c → a*(s1-s0) = s2-s1
    d1 = (s1 - s0) % M; d2 = (s2 - s1) % M
    if d1 % 2:  # a = d2 * d1^-1
        inv = pow(d1, -1, M)
        a = (d2 * inv) % M
        c = (s1 - a * s0) % M
        return a, c
    return None
for bas in range(0, min(len(st) - 3, 60)):
    coz = lcg_coz(st[bas], st[bas+1], st[bas+2])
    if coz:
        a, c = coz
        # doğrula
        ok = sum(1 for i in range(bas, len(st)-1) if (a * st[i] + c) % M == st[i+1])
        if ok > 3:
            print(f"LCG BULUNDU @ {bas}: a={a:#x} c={c:#x} doğru={ok}/{len(st)-bas-1}")
            break

# ── H3: akış girdisi konuma mı bağlı? (aynı idx farklı DLL'de) ─────
byidx = defaultdict(list)
for k in sifreli:
    byidx[k['idx']].append(k['akis'])
for idx in sorted(byidx):
    vs = byidx[idx]
    if len(vs) >= 3:
        tumu_ayni = len(set(vs)) == 1
        print(f"  idx={idx}: {len(vs)} örnek {'AYNI' if tumu_ayni else 'farklı'} {hex(vs[0]) if tumu_ayni else ''}")

# ── H4: fu = orij * A + B (mod 2^32) — orij çift olduğundan ters yok;
#        2 bilinmeyenli: iki girişten çöz, kalanı doğrula ────────────
def coz_h4(k1, k2):
    o1, f1, o2, f2 = k1['orij'], k1['fu'], k2['orij'], k2['fu']
    d = (o1 - o2) % M
    if d % 2:
        A = ((f1 - f2) * pow(d, -1, M)) % M
        B = (f1 - A * o1) % M
        return A, B
    return None
for i in range(min(40, len(sifreli)-1)):
    r = coz_h4(sifreli[i], sifreli[i+1])
    if r:
        A, B = r
        ok = sum(1 for k in sifreli if (A * k['orij'] + B) % M == k['fu'])
        if ok > 3:
            print(f"H4 BULUNDU: A={A:#x} B={B:#x} doğru={ok}/{len(sifreli)}")
            break

# ── H5: bayt-düzeyi XOR kancası: fu baytları ⊕ orij baytları sabit mi? ─
sbf = defaultdict(lambda: defaultdict(int))
for dll, idx, ob, fb in kayit:
    for p in range(4):
        sbf[p][ob[p] ^ fb[p]] += 1
for p in range(4):
    top = sorted(sbf[p].items(), key=lambda kv: -kv[1])[:3]
    print(f"  bayt{p} xor dağılımı (en sık 3): {[(hex(k), v) for k, v in top]}")
