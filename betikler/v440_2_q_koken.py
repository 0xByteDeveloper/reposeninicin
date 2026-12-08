#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V440-2: Q KÖKENİ DERİN ANALİZ + p/q seri genişletme (b163-b165).
V439-2'den kalan soru: Q_k gövde ile yalnız b157'de birebir (1/7) —
kalan Q değerleri (2825, 56, 0, 2112, 4289, 25097) nereden?
Hipotez uzayı:
  H1) Q = gövde ile aritmetik bağıntı (mod / >> / & / −) — tam tarama;
  H2) Q = gövde bayt-değer sayımlarından biri (opcode sayımı);
  H3) Q = başka bir bloğun gövdesi (çapraz);
  H4) P = Y ⊕ düzeltme: (P^Y) vs Q/gövde/rotasyon bağıntıları;
  H5) P vs w_{k−1}/B_k/B_{k−1} (zincir-komşu kökeni).
Çıktı: v440_2_q_koken.json
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v440u1_tamiz.txt'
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
    a, x, y = struct.unpack('<III', oku(TABLO_B120 + 12 * (blok - 120), 12))
    return a, x, y


T1 = json.load(open(f'{W}/v440_1_b162_test.json'))
YAZ = json.load(open(f'{W}/v440u1_olay_yazma.json'))
bantlar = T1['tablo_ekseni']['bantlar']
b_olaylar = [{'insn': b['insn'], 'P': int(b['P'], 16), 'Q': int(b['Q'], 16),
              'B': int(b['B'], 16)} for b in T1['b_formul_ekseni']['olay']]
shld_olay = [(o['insn'], int(o['w'], 16), o['r'])
             for o in T1['iz']['shld_olaylar']]
donguler = T1['donguler']
govdeler = {162 + i: d['boyut'] for i, d in enumerate(donguler)}
tabanlar = {162 + i: d['taban'] for i, d in enumerate(donguler)}
govdeler.update({155: 20249, 156: 126, 157: 40937, 158: 4, 159: 75852,
                 160: 13039, 161: 29385})
tabanlar.update({155: '0x1075309d', 156: '0x105a7866', 157: '0x105cd0a8',
                 158: '0x10c0031c', 159: '0x106e453e', 160: '0x106b09bd',
                 161: '0x10bd0c7a'})

# ---- 1) b162+ P/Q çıkarma ----
kayitlar = []
pencereler = []
for t in bantlar:
    blok = t['blok']
    yur = t['yuruyus']
    if blok < 162:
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
    yazlar = [r for r in YAZ if r[3] == f'0x{w:08x}'
              and r[0] < w_kayit['insn_shld']]
    if not yazlar:
        yazlar = [r for r in YAZ if r[3] == f'0x{w:08x}']
    if not yazlar:
        continue
    prod_insn = yazlar[0][0]
    pencereler.append((prod_insn - 45, prod_insn + 2))
    kayitlar.append({'blok': blok, 'yuruyus': yur, 'w': w,
                     'govde_k': govdeler.get(blok),
                     'staging_insn': prod_insn})
print(f'1) {len(kayitlar)} bant ({time.time()-t0:.0f} sn)')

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
    P = Q = None
    for n in range(prod - 12, prod + 1):
        s = pencere_satir.get(n)
        if s is None:
            continue
        eip, eax, ecx, ebp_n = s
        if eip == 0x105a1088:
            P = ecx
        if eip == 0x105a108a:
            Q = eax
    k['P'], k['Q'] = P, Q
    k['demorgan'] = None not in (P, Q) and k['w'] == (~(P | Q)) & M32
    k['ayrik'] = None not in (P, Q) and (P & Q) == 0
    k['aritmetik'] = None not in (P, Q) and ((P + Q) & M32) == (~k['w']) & M32
    print(f"  b{k['blok']}: P={P:#010x} Q={Q if Q is not None else '?'} "
          f"{'✓✓✓' if k['demorgan'] and k['ayrik'] and k['aritmetik'] else '✗'}")

# ---- 3) birleşik seri ----
ESKI = [
    {'blok': 155, 'P': 0xbfb70006, 'Q': 0xb09, 'w': 0x4048f4f0},
    {'blok': 156, 'P': 0x5b47e801, 'Q': 0x38, 'w': 0xa4b817c6},
    {'blok': 157, 'P': 0xa1a56012, 'Q': 0x9fe9, 'w': 0x5e5a0004},
    {'blok': 158, 'P': 0xa28f0a3a, 'Q': 0x0, 'w': 0x5d70f5c5},
    {'blok': 159, 'P': 0x8f881112, 'Q': 0x840, 'w': 0x7077e6ad},
    {'blok': 160, 'P': 0x30f1cc00, 'Q': 0x10c1, 'w': 0xcf0e233e},
    {'blok': 161, 'P': 0x1ab60922, 'Q': 0x6209, 'w': 0xe54994d4},
    {'blok': 162, 'P': 0x0d25a3ed ^ M32, 'Q': None, 'w': 0x0d25a3ed},
]
# b162: w biliniyor (PRE); ~w = P+Q, P⊥Q — P/Q bu koşuda çıkacak
seri = ESKI[:-1] + [{'blok': k['blok'], 'P': k['P'], 'Q': k['Q'], 'w': k['w']}
                    for k in kayitlar if k['P'] is not None]
seri_tam = sum(1 for s in seri
               if s['Q'] is not None and (s['P'] & s['Q']) == 0
               and ((s['P'] + s['Q']) & M32) == ((~s['w']) & M32))
print(f'3) seri: {len(seri)} örnek · P⊥Q ∧ ~w=P+Q: {seri_tam}/{len(seri)}')

# ---- 4) H1: Q vs gövde aritmetiği (tam tarama) ----
print('\n4) H1: Q-gövde aritmetik bağıntı taraması:')
h1 = []
for s in seri:
    if s['Q'] is None:
        continue
    b, Q = s['blok'], s['Q']
    g = govdeler.get(b)
    if not g:
        continue
    bul = []
    for m in range(2, 70000):
        if g % m == Q:
            bul.append(f'gövde mod {m}')
            break
    for sh in range(1, 17):
        if (g >> sh) == Q:
            bul.append(f'gövde >> {sh}')
    for m in range(1, 17):
        mask = (1 << m) - 1
        if (g & mask) == Q:
            bul.append(f'gövde & 0x{mask:x}')
    if g - Q > 0:
        bul.append(f'gövde−Q={g - Q}')
    h1.append({'blok': b, 'Q': Q, 'gövde': g, 'bağlantılar': bul or None})
    print(f"  b{b}: Q={Q} gövde={g} → {bul or '—'}")

# ---- 5) H2: gövde bayt sayımları ----
print('\n5) H2: gövde bayt-değer sayımı hipotezi:')
h2 = []
for s in seri:
    if s['Q'] is None:
        continue
    b, Q = s['blok'], s['Q']
    taban_hex = tabanlar.get(b)
    g = govdeler.get(b)
    if not taban_hex or not g:
        continue
    govde = oku(int(taban_hex, 16), g)
    sayim = [0] * 256
    for bayt in govde:
        sayim[bayt] += 1
    eslesen = [v for v in range(256) if sayim[v] == Q]
    tekil = len(set(govde))
    toplam = sum(govde) & 0xFFFF
    h2.append({'blok': b, 'Q': Q,
               'eslesen_bayt_degerleri': eslesen[:8],
               'tekil_bayt': tekil, 'toplam16': toplam})
    print(f"  b{b}: Q={Q} · eşleşen bayt değerleri={eslesen[:8] or '—'} · "
          f"tekil={tekil} · toplam&0xFFFF={toplam}")

# ---- 6) H4/H5: P kökeni bağıntıları ----
print('\n6) H4/H5: P kökeni:')
h4 = []
w_dict = {s['blok']: s['w'] for s in seri}
B_dict = {}
for t in bantlar:
    B_dict[t['blok']] = t.get('A')  # yer tutucu — B ayrı listede
for s in seri:
    b, P, Q = s['blok'], s['P'], s['Q']
    A, X, Y = chart(b)
    px = P ^ Y
    kayit = {'blok': b, 'P': hex(P), 'P^Y': hex(px), 'Q': Q}
    # P^Y vs Q/gövde bağıntıları
    g = govdeler.get(b)
    iliskiler = []
    if Q:
        if px == Q << 16:
            iliskiler.append('P^Y = Q<<16')
        if px == (Q * Q) & M32:
            iliskiler.append('P^Y = Q²')
        if g and px & 0xFFFF == g & 0xFFFF:
            iliskiler.append('(P^Y)&0xFFFF = gövde&0xFFFF')
    # P vs w_{k-1}, B_komşuları
    w_onceki = w_dict.get(b - 1)
    if w_onceki is not None:
        if P == w_onceki:
            iliskiler.append('P = w_{k−1}')
        if P == (w_onceki ^ Y):
            iliskiler.append('P = w_{k−1}⊕Y')
        if P == (~w_onceki) & M32:
            iliskiler.append('P = ~w_{k−1}')
    kayit['iliskiler'] = iliskiler or None
    h4.append(kayit)
    print(f"  b{b}: P^Y={px:#010x} Q={Q} → {iliskiler or '—'}")

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'seri_dogrulama': f'{seri_tam}/{len(seri)}',
    'yeni_bantlar': [{'blok': k['blok'], 'P': hex(k['P']) if k['P'] is not None else None,
                      'Q': k['Q'], 'w': hex(k['w']),
                      'yasalar': bool(k['demorgan'] and k['ayrik'] and k['aritmetik'])}
                     for k in kayitlar],
    'h1_aritmetik': h1, 'h2_bayt_sayimi': h2, 'h4_p_kokeni': h4,
    'birlesik_seri': [{'blok': s['blok'], 'P': hex(s['P']),
                       'Q': s['Q'], 'w': hex(s['w'])} for s in seri],
}
json.dump(SONUC, open(f'{W}/v440_2_q_koken.json', 'w'), indent=1)
print(f'\n→ v440_2_q_koken.json ({time.time()-t0:.0f} sn)')
