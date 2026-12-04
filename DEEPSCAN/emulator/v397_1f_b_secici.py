#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V397-1f: b_j SEÇİCİ BİTİ + pt[0] ÖNYÜKLEME + K[0] TOHUM KÖKENİ.

Kapanan: pt[j+1] = XNOR(ct[j], K[j]) (124/124) · K[j+1] = 2·K[j] + j + b_j
Kalan: b_j ∈ {0,1} seçici kuralı · pt[0] ve K[0] kökeni.
"""
import json
import struct
from collections import Counter

import capstone

WORK = '/home/z/my-project/work'
TAG = 'v397t'
BASE = 0x10000000
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()
SABLON_VA = 0x10ae1b4a
MESAJ = ("File corrupted! This program has been manipulated and maybe\n"
         "it's infected by a Virus or cracked. This file won't work anymore.")

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


pt = [ord(c) for c in MESAJ]
ct = [struct.unpack('<H', DUMP[SABLON_VA - BASE + 2 * k:
                                SABLON_VA - BASE + 2 * k + 2])[0] for k in range(126)]
ks = [ct[k] ^ pt[k] for k in range(126)]
K = [ct[j] ^ (pt[j + 1] ^ 0xFFFF) for j in range(125)]
res = [K[j + 1] - ((K[j] << 1) & 0xFFFF) for j in range(124)]
b = [res[j] - j for j in range(124)]
R('b_j dizisi (124):')
R('   ' + ''.join(str(x) for x in b))
R(f'   1 oranı: {sum(b)}/124')

# ============================== A) b_j KURAL ARAMA ============================
R('A) b_j KURAL ARAMA:')
kaynaklar = {}
for j in range(124):
    kaynaklar[j] = {
        'ct': ct[j], 'ct1': ct[j + 1], 'pt': pt[j], 'pt1': pt[j + 1],
        'ks': ks[j], 'ks1': ks[j + 1], 'K': K[j], 'K1': K[j + 1],
        'j': j,
    }
en_iyi = []
# tek-bit testleri
for ad in kaynaklar[0]:
    for bit in range(17):
        isabet = sum(1 for j in range(124)
                     if ((kaynaklar[j][ad] >> bit) & 1 if bit < 16
                         else (kaynaklar[j][ad] & 1)) == b[j])
        if isabet > 100:
            en_iyi.append((isabet, f'{ad}[{bit}]'))
# parite testleri
for ad in kaynaklar[0]:
    par = sum(1 for j in range(124)
              if (bin(kaynaklar[j][ad]).count('1') & 1) == b[j])
    if par > 100:
        en_iyi.append((par, f'parity({ad})'))
# MSB/LSB taşma testleri
tasi = [ (K[j] >> 15) & 1 for j in range(124) ]
isabet = sum(1 for j in range(124) if tasi[j] == b[j])
R(f'   K[j] MSB: {isabet}/124')
isabet = sum(1 for j in range(124) if ((K[j + 1] >> 15) & 1) == b[j])
R(f'   K[j+1] MSB: {isabet}/124')
# 16-bit toplam taşı: (2K + j) 17. bit
isabet = sum(1 for j in range(124)
             if (((K[j] << 1) + j) >> 16) & 1 == b[j])
R(f'   (2K+j) 17.bit: {isabet}/124')
isabet = sum(1 for j in range(124)
             if (((K[j] << 1) + j + 1) >> 16) & 1 == b[j])
R(f'   (2K+j+1) 17.bit: {isabet}/124')
if en_iyi:
    for isabet, ad in sorted(en_iyi, reverse=True)[:8]:
        R(f'   {ad} == b_j: {isabet}/124')
else:
    R('   tek-bit/parite kuralı >100 bulunamadı — iki-bit kombinasyonlar:')
    # iki-bit XOR/AND kombinasyonları (en umut verici alanlar)
    for ad1, ad2 in (('ct', 'pt1'), ('K', 'ct'), ('K', 'pt1'), ('ks', 'ct'),
                     ('ct', 'ct1'), ('K', 'ks'), ('pt1', 'ks1')):
        for b1 in range(16):
            for b2 in range(16):
                for op in ('xor', 'and', 'or'):
                    isabet = 0
                    for j in range(124):
                        v1 = (kaynaklar[j][ad1] >> b1) & 1
                        v2 = (kaynaklar[j][ad2] >> b2) & 1
                        h = (v1 ^ v2) if op == 'xor' else \
                            (v1 & v2) if op == 'and' else (v1 | v2)
                        if h == b[j]:
                            isabet += 1
                    if isabet > 108:
                        R(f'      {ad1}[{b1}] {op} {ad2}[{b2}]: {isabet}/124')

# ============================== B) b_j YAPISAL DESEN ==========================
R('B) b_j YAPISAL DESEN:')
R('   8lik gruplar: ' + ' '.join(
    ''.join(str(b[j]) for j in range(g, min(g + 8, 124))) for g in range(0, 124, 8)))
# b'nin Kendi evrimi: b[j+1] vs b[j]
degisim = sum(1 for j in range(123) if b[j] != b[j + 1])
R(f'   b değişim sayısı: {degisim}/123 · seri uzunlukları: ')
seri = []
cur = b[0]
n = 0
for x in b:
    if x == cur:
        n += 1
    else:
        seri.append((cur, n))
        cur = x
        n = 1
seri.append((cur, n))
R(f'      {seri[:24]}')

# ============================== C) pt[0] ÖNYÜKLEME ============================
R('C) pt[0] ÖNYÜKLEME (staging @#135,499,596, DX=0x0046):')
satir = []
with open(f'{WORK}/v379/{TAG}_tamiz.txt') as f:
    for ln in f:
        p = ln.split()
        satir.append([int(x, 16) for x in p[1:]] + [int(p[0])])
A = satir
TRACE0 = A[0][9]
RL = {'eax': 1, 'ebx': 2, 'ecx': 3, 'edx': 4, 'esi': 5, 'edi': 6, 'esp': 7, 'ebp': 8}
md32 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)


def coz(eip):
    o = eip - BASE
    if 0 <= o < len(DUMP) - 16:
        i = next(md32.disasm(DUMP[o:o + 16], eip), None)
        return f'{i.mnemonic} {i.op_str}' if i else '?'
    return '?'


def uretici16(bul_reg, deger, before):
    m = deger & 0xFFFF
    for k in range(before - 1, 0, -1):
        if (A[k][RL[bul_reg]] & 0xFFFF) == m and \
           (A[k - 1][RL[bul_reg]] & 0xFFFF) != m:
            return k
    return None


i0 = 135499596 - TRACE0
# sahneleme talimatı: izde #135,499,596 — DX=0x46 üreticisi
k = uretici16('edx', 0x0046, i0 + 1)
if k:
    kp = k - 1
    R(f'   DX=0x0046 üretici: #{A[kp][9]:,} EIP 0x{A[kp][0]:08x}: {coz(A[kp][0])}')
    # çevresindeki 6 talimat
    for q in range(max(0, kp - 3), kp + 4):
        R(f'      #{A[q][9]:,} 0x{A[q][0]:08x} {coz(A[q][0])}')

# ============================== D) K[0] TOHUM KÖKENİ ==========================
R('D) K[0] TOHUM KÖKENİ:')
# çevrim-0 XNOR: NOT(K0)=0x7b85 veya K0=0x847a üreticisi — ct[0] okuması sonrası
for hedef, ad in ((0x7b85, 'NOT(K0)=0x7b85'), (0x847a, 'K0=0x847a')):
    k = uretici16('edx', hedef, (135520000 - TRACE0))
    if k:
        kp = k - 1
        R(f'   {ad} üretici: #{A[kp][9]:,} EIP 0x{A[kp][0]:08x}: {coz(A[kp][0])}')
        for q in range(max(0, kp - 2), kp + 3):
            R(f'      #{A[q][9]:,} 0x{A[q][0]:08x} {coz(A[q][0])}')
    else:
        R(f'   {ad}: üretici bulunamadı (iz-penceresi dışı olabilir)')

# ============================== E) K_0 YIĞIN YAZICISI =========================
R('E) K[0] YIĞIN-KÖKENİ (0x7b85 @mov dx,[edi] #135,516,290):')
i_k0 = 135516290 - TRACE0
edi_k0 = A[i_k0][RL['edi']] & 0xFFFFFFFF
R(f'   [edi] = 0x{edi_k0:x}')
import bisect
yp_raw2 = json.load(open(f'{WORK}/v379/{TAG}_yaz_pencere.json'))
yp2 = sorted([(int(n), int(a, 16), s, int(v, 16), int(e, 16)) for n, a, s, v, e in yp_raw2])
yp2_insn = [y[0] for y in yp2]
def son_yazma2(addr, size, before):
    i = bisect.bisect_left(yp2_insn, before)
    for j in range(i - 1, -1, -1):
        n, a, s, v, e = yp2[j]
        if a <= addr and addr + size <= a + s:
            return (n, v, e)
        if before - n > 400000:
            break
    return None
sy = son_yazma2(edi_k0, 2, 135516290)
if sy:
    R(f'   son yazma: #{sy[0]:,} değer 0x{sy[1] & 0xFFFF:04x} EIP 0x{sy[2]:08x}: {coz(sy[2])}')
else:
    R('   yaz-pencerede yok (yazma penceresi #135.5M sonrası — döngü-0 içi olabilir)')
# pencere başlangıcı 135.5M — K0 yüklemesi #135.516M pencere DIŞI! (135,516,290 < 135,500,000? hayır — 135.516M > 135.5M ✓ içerde)
# (düzelt: 135,516,290 > 135,500,000 — pencere içi)

# ============================== F) pt[0] XNOR ZİNCİRİ =========================
R('F) pt[0] ZİNCİRİ (DX=0x46 @#135,499,591):')
i_p0 = 135499591 - TRACE0
esp0 = A[i_p0][RL['esp']] & 0xFFFFFFFF
eax0 = A[i_p0][RL['eax']] & 0xFFFFFFFF
adr0 = (esp0 + eax0) & 0xFFFFFFFF
R(f'   kaynak yuva [esp+eax] = 0x{adr0:x}')
sy0 = son_yazma2(adr0, 2, 135499591)
if sy0:
    R(f'   son yazma: #{sy0[0]:,} değer 0x{sy0[1] & 0xFFFF:04x} EIP 0x{sy0[2]:08x}: {coz(sy0[2])}')
# 0x46 üretim talimatları — önceki üretici (or/not deseni aranır)
kx = uretici16('edx', 0x46, i_p0)
if kx:
    kpx = kx - 1
    R(f'   DX=0x46 üretici: #{A[kpx][9]:,} 0x{A[kpx][0]:08x}: {coz(A[kpx][0])}')
    for q in range(max(0, kpx - 6), kpx + 2):
        R(f'      #{A[q][9]:,} 0x{A[q][0]:08x} {coz(A[q][0])}')

# ============================== G) B-KURALI TAM DOĞRULAMA ======================
R('G) B-KURALI (P[j mod 32]) TAM DOĞRULAMA:')
P = 0
for j in range(32):
    P |= (b[j] & 1) << j
R(f'   P = 0b{P:032b} = 0x{P:08x}')
Kh = [K[0]]
pth = [None]
for j in range(124):
    pth.append((ct[j] ^ Kh[j]) ^ 0xFFFF)
    bj = (P >> (j % 32)) & 1
    Kh.append(((Kh[j] << 1) + j + bj) & 0xFFFF)
uyum = sum(1 for j in range(1, 125) if pth[j] == pt[j])
R(f'   P-kuralıyla ileri-üretim: pt[1..124] uyumu {uyum}/124')
SONUC['b'] = b
SONUC['K'] = [hex(x) for x in K]
SONUC['seri'] = seri
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v397_b_secici.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v397_b_secici.json')
