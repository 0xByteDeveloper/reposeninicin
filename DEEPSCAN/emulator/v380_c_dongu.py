#!/usr/bin/env python3
"""V380 Analiz C: SABİT FAZ DÖNGÜ YAPISI — v378a keylog üzerinden.
  C1) yazar-EIP dizisi periyodu bul (otokorelasyon)
  C2) döngü başına yazar sayısı, insn uzunluğu
  C3) EBX/ESI/EBP döngüler-arası değişmezliği (kesin sayılarla)
  C4) döngüler ARASI ne değişiyor? (yazar-bazlı fark analizi)
"""
import json
from collections import Counter

WORK = '/home/z/my-project/work'
kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))

# sabit faz: #124,000,000-#127,200,000 (net sabit bölge)
sf = [r for r in kl if 124_000_000 <= r[0] <= 127_200_000]
print(f"sabit faz yazarları: {len(sf):,}  #{sf[0][0]:,} → #{sf[-1][0]:,}")

# ---- C1: EIP dizisi otokorelasyonu ----
eips = [r[1] for r in sf]
n = len(eips)
# aday periyotlar: kayan pencereyle ilk tekrarı bul
ilk = eips[:2000]
periyot = None
for p in range(200, n - 2000, 1):
    if eips[p:p+600] == eips[:600]:
        periyot = p
        break
if periyot is None:
    # daha hızlı: ilk 100 elemanı hash'le, tüm konumlarda ara
    hedef = tuple(eips[:300])
    for p in range(300, n - 300):
        if tuple(eips[p:p+300]) == hedef:
            periyot = p
            break
print(f"C1) yazar-EIP dizisi periyodu: {periyot} yazar")

if periyot:
    # periyodu doğrula: birden çok konumda
    hedef = tuple(eips[:300])
    dogrulama = []
    for k in range(1, 20):
        p0 = k * periyot
        if p0 + 300 <= n and tuple(eips[p0:p0+300]) == hedef:
            dogrulama.append(k)
    print(f"    çoklu doğrulama: {len(dogrulama)} konumda birebir (k={dogrulama[:10]})")

    # ---- C2: döngü uzunluğu (insn) ----
    insn_periyot = sf[periyot][0] - sf[0][0]
    toplam_dongu = (sf[-1][0] - sf[0][0]) / insn_periyot
    print(f"C2) döngü = {periyot} yazar, {insn_periyot:,} talimat, ~{toplam_dongu:.1f} döngü")

    # ---- C3: EBX/ESI/EBP değişmezliği ----
    ayni_ebx = ayni_esi = ayni_ebp = 0
    farkli = []
    for j in range(periyot):
        karsilastirma = min(sf[j + periyot*k][2:] == sf[j][2:] for k in range(1, 5)) if j + 4*periyot < n else None
        if karsilastirma is None: break
        if sf[j][2] == sf[j+periyot][2] == sf[j+2*periyot][2]: ayni_ebx += 1
        if sf[j][3] == sf[j+periyot][3] == sf[j+2*periyot][3]: ayni_esi += 1
        if sf[j][4] == sf[j+periyot][4] == sf[j+2*periyot][4]: ayni_ebp += 1
        if not karsilastirma and len(farkli) < 12:
            farkli.append((j, [tuple(hex(x) for x in sf[j+k*periyot][2:]) for k in range(4)]))
    print(f"C3) 3-döngü değişmezliği: EBX {ayni_ebx}/{periyot}, ESI {ayni_esi}/{periyot}, EBP {ayni_ebp}/{periyot}")
    for j, ornekler in farkli[:8]:
        print(f"    yazar#{j} ({hex(sf[j][1])}): {ornekler}")

    # ---- C4: periyot-içi ESI akışı — yığın mı imaj mı (karışım deseni) ----
    desen = ''.join('S' if 0x2f0000 <= r[3] < 0x300000 else 'I' for r in sf[:periyot])
    print(f"\nC4) döngü-içi S(yığın)/İ(imaj) deseni ({periyot} yazar):")
    print(f"    {desen[:120]}")
    print(f"    ... {desen[-60:]}")
    # S/I blok yapısı
    bloklar = []
    for c in desen:
        if bloklar and bloklar[-1][0] == c: bloklar[-1][1] += 1
        else: bloklar.append([c, 1])
    print(f"    blok yapısı (ilk 24): {bloklar[:24]}")
    print(f"    toplam blok: {len(bloklar)}")
    print(f"    yazar EIP benzersiz: {len(set(eips[:periyot]))}/{periyot}")

    json.dump({
        'periyot_yazar': periyot, 'periyot_insn': insn_periyot,
        'dongu_sayisi': toplam_dongu,
        'ebx_degismez': ayni_ebx, 'esi_degismez': ayni_esi, 'ebp_degismez': ayni_ebp,
        'blok_yapisi': bloklar,
        'ornek_dongu': [[r[0], r[1], r[2], r[3], r[4]] for r in sf[:periyot]],
    }, open(f'{WORK}/v380/v380_c_dongu.json', 'w'))
    print(f"    → v380/v380_c_dongu.json")
