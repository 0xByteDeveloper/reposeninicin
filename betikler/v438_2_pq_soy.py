#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V438-2: p/q KÖKLERİNİN SOY AĞACI — De Morgan ağacının son seviyesi.
Kanıtlı yapı (V437-2 + bu turun kesin çözümlemesi):
  0x1059459c: mov ecx,[ebp]      ← P = [ebp]
  0x105945a7: mov eax,[ebp+4]    ← Q = [ebp+4]
  0x105a1088: not ecx · not eax · and ecx,eax
  → w = ~P & ~Q = ~(P|Q)   (0x105a1090, sahnelme 0x10b6bd91)
Görev: her bantta P ve Q'nun EBEVEYN yazmalarını bul (yazma günlüğü) +
ebeveynlerin yazmaç kökenini izden çıkar (tek-geçiş pencere toplama) +
sistematik hipotez tablosu (çizelge A/X/Y, B/w değerleri, gövde boyutları).
Çıktı: v438_2_pq_soy.json
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v438u1_tamiz.txt'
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


T1 = json.load(open(f'{W}/v438_1_b155_test.json'))
YAZ = json.load(open(f'{W}/v438u1_olay_yazma.json'))
bantlar = T1['tablo_ekseni']['bantlar']
b_olaylar = [{'insn': b['insn'], 'P': int(b['P'], 16), 'Q': int(b['Q'], 16),
              'B': int(b['B'], 16)} for b in T1['b_formul_ekseni']['olay']]
shld_olay = [(o['insn'], int(o['w'], 16), o['r'])
             for o in T1['iz']['shld_olaylar']]
print(f"girdi: {len(bantlar)} bant · {len(b_olaylar)} B-olay · "
      f"{len(shld_olay)} shld · {len(YAZ):,} yazma ({time.time()-t0:.0f} sn)")

# ---- 1) bant-bazlı (P_slot, Q_slot, w, ebeveyn) çıkarma ----
kayitlar = []
pencereler = []   # (lo, hi) iz toplama aralıkları
for t in bantlar:
    blok = t['blok']
    yur = t['yuruyus']
    # B_{k+1}: yürüyüş_k − 1500..−500 penceresindeki son B-olayı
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
    # w'nin ilk yazması (sahneleme) — shld'den önceki son yazma
    hedef_hex = f'0x{w:08x}'
    yazlar = [r for r in YAZ if r[3] == hedef_hex and r[0] < w_kayit['insn_shld']]
    if not yazlar:
        yazlar = [r for r in YAZ if r[3] == hedef_hex]
    if not yazlar:
        continue
    staging = yazlar[0]
    prod_insn = staging[0]
    pencereler.append((prod_insn - 45, prod_insn + 2))
    kayitlar.append({'blok': blok, 'yuruyus': yur, 'B_sonraki': hex(B_sonraki),
                     'w': hex(w), 'r': w_kayit['r'],
                     'insn_shld': w_kayit['insn_shld'],
                     'staging_insn': prod_insn,
                     'staging_slot': staging[1], 'staging_eip': staging[4]})
print(f'1) {len(kayitlar)} bant için w-sahneleme bulundu ({time.time()-t0:.0f} sn)')

# ---- 2) tek-geçiş pencere toplama ----
pencereler.sort()
sig_pencereler = []
for lo, hi in pencereler:
    if sig_pencereler and lo <= sig_pencereler[-1][1] + 8:
        sig_pencereler[-1] = (sig_pencereler[-1][0], max(hi, sig_pencereler[-1][1]))
    else:
        sig_pencereler.append((lo, hi))
print(f'2) {len(sig_pencereler)} sinyal penceresi taranıyor...')
pencere_satir = {}
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if n < sig_pencereler[0][0]:
            continue
        if n > sig_pencereler[-1][1]:
            break
        for lo, hi in sig_pencereler:
            if lo <= n <= hi:
                pencere_satir[n] = (int(p[1], 16), int(p[2], 16), int(p[4], 16),
                                    int(p[9], 16))
                break
print(f'   {len(pencere_satir)} satır toplandı ({time.time()-t0:.0f} sn)')

# ---- 3) P/Q çıkarma + doğrulama + ebeveyn yazmalar ----
for k in kayitlar:
    prod = k['staging_insn']
    # üretim penceresi: 0x105a1088 (not ecx) PRE = P; 0x105a108a (not eax) PRE = Q
    P = Q = ebp = None
    for n in range(prod - 12, prod + 1):
        s = pencere_satir.get(n)
        if s is None:
            continue
        eip, eax, ecx, ebp_n = s
        if eip == 0x105a1088:
            P = ecx              # mov ecx,[ebp] yüklendi (PRE of not ecx)
            ebp = ebp_n
        if eip == 0x105a108a:
            Q = eax              # mov eax,[ebp+4] yüklendi (PRE of not eax)
    k['P_slot'] = hex(P) if P is not None else None
    k['Q_slot'] = hex(Q) if Q is not None else None
    k['ebp'] = hex(ebp) if ebp else None
    w_int = int(k['w'], 16)
    k['demorgan_uyum'] = (P is not None and Q is not None
                          and w_int == (~(P | Q)) & M32)
    # ebeveyn yazmaları: P → [ebp], Q → [ebp+4] (üretimden önceki son yazma)
    if ebp:
        once_p = [r for r in YAZ if int(r[1], 16) == ebp and r[0] < prod]
        once_q = [r for r in YAZ if int(r[1], 16) == ebp + 4 and r[0] < prod]
        k['P_ebeveyn'] = once_p[-1] if once_p else None
        k['Q_ebeveyn'] = once_q[-1] if once_q else None
        if once_p:
            pencereler.append((once_p[-1][0] - 30, once_p[-1][0] + 2))
        if once_q:
            pencereler.append((once_q[-1][0] - 30, once_q[-1][0] + 2))
    print(f"  b{k['blok']}: P={k['P_slot']} Q={k['Q_slot']} → w={k['w']} "
          f"{'✓' if k['demorgan_uyum'] else '✗'} · P-ebeveyn "
          f"{k.get('P_ebeveyn')} · Q-ebeveyn {k.get('Q_ebeveyn')}")

# ---- 4) ebeveyn pencereleri ikinci toplama ----
pencereler.sort()
sig2 = []
for lo, hi in pencereler:
    if sig2 and lo <= sig2[-1][1] + 8:
        sig2[-1] = (sig2[-1][0], max(hi, sig2[-1][1]))
    else:
        sig2.append((lo, hi))
yeni = [p for p in sig2 if p not in sig_pencereler]
if yeni:
    print(f'4) {len(yeni)} ebeveyn penceresi taranıyor...')
    with open(IZ) as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n < yeni[0][0]:
                continue
            if n > yeni[-1][1]:
                break
            for lo, hi in yeni:
                if lo <= n <= hi:
                    pencere_satir[n] = (int(p[1], 16), int(p[2], 16),
                                        int(p[4], 16), int(p[9], 16))
                    break
# ebeveyn penceresi: yazma anındaki yazmaçlar + önceki 8 satırdaki ecx/eax değişimi
for k in kayitlar:
    for taraf in ('P_ebeveyn', 'Q_ebeveyn'):
        eb = k.get(taraf)
        if not eb:
            continue
        n_eb = eb[0]
        baglam = [(n,) + pencere_satir[n] for n in range(n_eb - 12, n_eb + 1)
                  if n in pencere_satir]
        k[taraf + '_baglam'] = [
            {'insn': n, 'eip': hex(e), 'eax': hex(a), 'ecx': hex(c),
             'ebp': hex(b)} for n, e, a, c, b in baglam]

# ---- 5) hipotez tablosu ----
print('\n5) hipotez tablosu (P/Q kökeni):')
hip_sonuc = []
for k in kayitlar:
    if not k.get('P_slot'):
        continue
    P = int(k['P_slot'], 16)
    Q = int(k['Q_slot'], 16)
    blok = k['blok']
    adaylar_P, adaylar_Q = [], []

    def test(deger, ad, hedef_liste, kaynak):
        if deger == P:
            hedef_liste.append(f'P={kaynak}')
        if deger == Q:
            hedef_liste.append(f'Q={kaynak}')
        if deger == (~P) & M32:
            hedef_liste.append(f'~P={kaynak}')
        if deger == (~Q) & M32:
            hedef_liste.append(f'~Q={kaynak}')

    for db in range(120, 164):
        A, X, Yc = chart(db)
        test(A, 'A', adaylar_P + adaylar_Q if False else adaylar_P, f'A_b{db}')
        test(A, 'A', adaylar_Q, f'A_b{db}')
        test(X, 'X', adaylar_P, f'X_b{db}')
        test(X, 'X', adaylar_Q, f'X_b{db}')
        test(Yc, 'Y', adaylar_P, f'Y_b{db}')
        test(Yc, 'Y', adaylar_Q, f'Y_b{db}')
    for b in b_olaylar:
        test(b['B'], 'B', adaylar_P, f"B@{b['insn']:,}")
        test(b['B'], 'B', adaylar_Q, f"B@{b['insn']:,}")
        test(b['P'], 'BolP', adaylar_P, f"BolP@{b['insn']:,}")
        test(b['Q'], 'BolQ', adaylar_Q, f"BolQ@{b['insn']:,}")
    for n, w, r in shld_olay:
        test(w, 'w', adaylar_P, f'w@{n:,}')
        test(w, 'w', adaylar_Q, f'w@{n:,}')
    for t in bantlar:
        if 'taban' in t:
            test(int(t['taban'], 16), 'taban', adaylar_P,
                 f"taban_b{t['blok']}")
            test(int(t['taban'], 16), 'taban', adaylar_Q,
                 f"taban_b{t['blok']}")
    # gövde boyutları / konumlar
    for t in bantlar:
        boyut = None
        for d in T1['donguler']:
            if d['yuruyus_basi'] == t['yuruyus']:
                boyut = d['boyut']
        if boyut:
            test(boyut, 'govde', adaylar_Q, f"govde_b{t['blok']}")
            test(boyut << 16, 'govde16', adaylar_Q, f"govde_b{t['blok']}<<16")
    hip_sonuc.append({'blok': blok, 'P': k['P_slot'], 'Q': k['Q_slot'],
                      'P_adaylar': sorted(set(adaylar_P))[:8],
                      'Q_adaylar': sorted(set(adaylar_Q))[:8]})
    print(f"  b{blok}: P={k['P_slot']} aday={sorted(set(adaylar_P))[:5]} · "
          f"Q={k['Q_slot']} aday={sorted(set(adaylar_Q))[:5]}")

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'kesif': 'w = ~(P|Q) — P=[ebp], Q=[ebp+4] (0x1059459c/a7 → 0x105a1088/a/90 '
             'not-not-and); P/Q ebeveynleri yazma günlüğüyle izlendi',
    'uretim_zinciri': ['mov ecx,[ebp] (P)', 'mov eax,[ebp+4] (Q)',
                       'not ecx', 'not eax', 'and ecx,eax → w',
                       'mov [ebp+4],ecx (sahnelme 0x10b6bd91)'],
    'bantlar': kayitlar,
    'hipotez_tablosu': hip_sonuc,
    'not': 'P_ebeveyn/Q_ebeveyn: üretimden önceki son slot yazması '
           '(insn, slot, boyut, değer, eip); _baglam: pencere yazmaçları',
}
json.dump(SONUC, open(f'{W}/v438_2_pq_soy.json', 'w'), indent=1)
print(f'→ v438_2_pq_soy.json ({time.time()-t0:.0f} sn)')
