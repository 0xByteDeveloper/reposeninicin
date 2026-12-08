#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V439-2: p/q SOY AĞACI DEVAMI — b160-b163 P/Q çiftleri + sınıflandırma.
V438-2'nin yasaları: w = ~(P|Q) · P⊥Q · ~w = P+Q · sahneleme = yürüyüş−4590 ·
P←0x1057cd42 / Q←0x10b44d93 dedicated röleleri.
Bu betik:
  1) v439u1'den b160+ P/Q çiftlerini çıkarır (aynı yöntem);
  2) b155-b159 serisiyle birleştirir (9+ örnek);
  3) KÖKEN SINIFLANDIRMASI: Q vs gövde ailesi · P vs çizelge A/X/Y
     (eşitlik + ROL tüm r + xor/arth kombinasyonlar) · P vs B/w değerleri;
  4) Q=0 dejenere durumunun koşulunu arar (b158: gövde=4).
Çıktı: v439_2_pq_sinif.json
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v439u1_tamiz.txt'
M32 = 0xFFFFFFFF
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


def rol(x, r):
    r &= 31
    return ((x << r) | (x >> (32 - r))) & M32


TABLO_B120 = 0x1074848f


def chart(blok):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    return a, x, y


T1 = json.load(open(f'{W}/v439_1_b159_test.json'))
YAZ = json.load(open(f'{W}/v439u1_olay_yazma.json'))
bantlar = T1['tablo_ekseni']['bantlar']
b_olaylar = [{'insn': b['insn'], 'P': int(b['P'], 16), 'Q': int(b['Q'], 16),
              'B': int(b['B'], 16)} for b in T1['b_formul_ekseni']['olay']]
shld_olay = [(o['insn'], int(o['w'], 16), o['r'])
             for o in T1['iz']['shld_olaylar']]
govdeler = {159 + i: d['boyut'] for i, d in enumerate(T1['donguler'])}
govdeler.update({155: 20249, 156: 126, 157: 40937, 158: 4})
print(f"girdi: {len(bantlar)} bant · {len(b_olaylar)} B-olay · "
      f"{len(shld_olay)} shld · gövdeler: "
      f"{ {k: v for k, v in sorted(govdeler.items()) if k >= 159} }")

# ---- 1) b159+ bantları için P/Q çıkarma ----
kayitlar = []
pencereler = []
for t in bantlar:
    blok = t['blok']
    yur = t['yuruyus']
    if blok < 159:
        continue
    aday_b = [b for b in b_olaylar if yur - 1500 < b['insn'] <= yur - 500]
    if not aday_b:
        continue
    B_sonraki = aday_b[-1]['B']
    _, _, Y_k = chart(blok)
    w_kayit = None
    for n, w, r in shld_olay:
        if n < yur and (Y_k ^ w ^ rol(w, r)) & M32 == B_sonraki:
            w_kayit = {'insn_shld': n, 'w': w, 'r': r}
            break
    if w_kayit is None:
        continue
    w = w_kayit['w']
    hedef_hex = f'0x{w:08x}'
    yazlar = [r for r in YAZ if r[3] == hedef_hex and r[0] < w_kayit['insn_shld']]
    if not yazlar:
        yazlar = [r for r in YAZ if r[3] == hedef_hex]
    if not yazlar:
        continue
    staging = yazlar[0]
    prod_insn = staging[0]
    pencereler.append((prod_insn - 45, prod_insn + 2))
    kayitlar.append({'blok': blok, 'yuruyus': yur, 'w': w,
                     'govde_k': govdeler.get(blok), 'w_hex': hex(w),
                     'staging_insn': prod_insn,
                     'staging_ofset': yur - prod_insn})
print(f'1) {len(kayitlar)} bant için w-sahneleme ({time.time()-t0:.0f} sn)')

# ---- 2) tek-geçiş pencere toplama ----
pencereler.sort()
sig = []
for lo, hi in pencereler:
    if sig and lo <= sig[-1][1] + 8:
        sig[-1] = (sig[-1][0], max(hi, sig[-1][1]))
    else:
        sig.append((lo, hi))
pencere_satir = {}
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if n < sig[0][0]:
            continue
        if n > sig[-1][1]:
            break
        for lo, hi in sig:
            if lo <= n <= hi:
                pencere_satir[n] = (int(p[1], 16), int(p[2], 16),
                                    int(p[4], 16), int(p[9], 16))
                break
print(f'2) {len(pencere_satir)} satır ({time.time()-t0:.0f} sn)')

for k in kayitlar:
    prod = k['staging_insn']
    P = Q = ebp = None
    for n in range(prod - 12, prod + 1):
        s = pencere_satir.get(n)
        if s is None:
            continue
        eip, eax, ecx, ebp_n = s
        if eip == 0x105a1088:
            P, ebp = ecx, ebp_n
        if eip == 0x105a108a:
            Q = eax
    k['P'] = P
    k['Q'] = Q
    k['demorgan'] = None not in (P, Q) and k['w'] == (~(P | Q)) & M32
    k['ayrik'] = None not in (P, Q) and (P & Q) == 0
    k['aritmetik'] = None not in (P, Q) and ((P + Q) & M32) == ((~k['w']) & M32)
    print(f"  b{k['blok']}: P={P:#010x} Q={Q:#x} w={k['w']:#010x} "
          f"demorgan={'✓' if k['demorgan'] else '✗'} ayrık={'✓' if k['ayrik'] else '✗'} "
          f"arıt={'✓' if k['aritmetik'] else '✗'} sahneleme-ofset={k['staging_ofset']}")

# ---- 3) birleşik seri + köken sınıflandırması ----
ESKI = [  # V437-2/V438-2'den (b155 v437u1, b156-b159 v438u1)
    {'blok': 155, 'P': 0xbfb70006, 'Q': 0xb09, 'w': 0x4048f4f0},
    {'blok': 156, 'P': 0x5b47e801, 'Q': 0x38, 'w': 0xa4b817c6},
    {'blok': 157, 'P': 0xa1a56012, 'Q': 0x9fe9, 'w': 0x5e5a0004},
    {'blok': 158, 'P': 0xa28f0a3a, 'Q': 0x0, 'w': 0x5d70f5c5},
    {'blok': 159, 'P': 0x8f881112, 'Q': 0x840, 'w': 0x7077e6ad},
]
seri = ESKI + [{'blok': k['blok'], 'P': k['P'], 'Q': k['Q'], 'w': k['w']}
               for k in kayitlar if k['P'] is not None]
print(f'\n3) birleşik seri: {len(seri)} örnek (b{seri[0]["blok"]}-b{seri[-1]["blok"]})')

sinif = {'q_govde': [], 'p_y': [], 'q0_kosul': [], 'p_koken': [], 'q_koken': []}
for s in seri:
    b, P, Q, w = s['blok'], s['P'], s['Q'], s['w']
    gov_kendi = govdeler.get(b)
    gov_sonraki = govdeler.get(b + 1)
    # Q kökeni
    q_eslesen = []
    for ad, g in (('kendi', gov_kendi), ('sonraki', gov_sonraki)):
        if g is not None and Q == g:
            q_eslesen.append(f'gövde_{ad}')
    for db in range(150, 172):
        if govdeler.get(db) == Q and db not in (b, b + 1):
            q_eslesen.append(f'gövde_b{db}')
    sinif['q_govde'].append({'blok': b, 'Q': Q,
                             'gövde_kendi': gov_kendi,
                             'eslesen': q_eslesen or None})
    # Q=0 koşulu
    if Q == 0:
        sinif['q0_kosul'].append({'blok': b, 'govde_kendi': gov_kendi})
    # P kökeni: çizelge taraması (eşitlik + ROL + Q ile kombinasyon)
    p_eslesen = []
    for db in range(150, 172):
        A, X, Y = chart(db)
        for ad, deger in (('A', A), ('X', X), ('Y', Y)):
            if P == deger:
                p_eslesen.append(f'{ad}_b{db}')
            elif P == ((deger + Q) & M32):
                p_eslesen.append(f'({ad}_b{db}+Q)')
            elif P == (deger ^ Q):
                p_eslesen.append(f'({ad}_b{db}⊕Q)')
            else:
                for r in range(1, 32):
                    if P == rol(deger, r):
                        p_eslesen.append(f'ROL({ad}_b{db},{r})')
                        break
    sinif['p_koken'].append({'blok': b, 'P': hex(P), 'eslesen':
                             p_eslesen or None})
    print(f"  b{b}: Q={Q} (gövde_kendi={gov_kendi}, eşleşme="
          f"{q_eslesen or '—'}) · P eşleşmeleri={p_eslesen[:4] or '—'}")

# ~w = P+Q ve P⊥Q seri doğrulaması
seri_tam = sum(1 for s in seri
               if (s['P'] & s['Q']) == 0
               and ((s['P'] + s['Q']) & M32) == ((~s['w']) & M32))
print(f'\nSERİ: P⊥Q ∧ ~w=P+Q → {seri_tam}/{len(seri)}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'yasalar': {'demorgan': 'w = ~(P|Q)', 'ayriklik': 'P ⊥ Q',
                'aritmetik': '~w = P + Q',
                'seri_dogrulama': f'{seri_tam}/{len(seri)}'},
    'yeni_bantlar': [{'blok': k['blok'], 'P': hex(k['P']) if k['P'] is not None else None,
                      'Q': hex(k['Q']) if k['Q'] is not None else None,
                      'w': k['w_hex'], 'demorgan': k['demorgan'],
                      'ayrik': k['ayrik'], 'aritmetik': k['aritmetik'],
                      'staging_ofset': k['staging_ofset'],
                      'govde_k': k['govde_k']} for k in kayitlar],
    'birlesik_seri': [{'blok': s['blok'], 'P': hex(s['P']), 'Q': hex(s['Q']),
                       'w': hex(s['w'])} for s in seri],
    'siniflandirma': sinif,
}
json.dump(SONUC, open(f'{W}/v439_2_pq_sinif.json', 'w'), indent=1)
print(f'→ v439_2_pq_sinif.json ({time.time()-t0:.0f} sn)')
