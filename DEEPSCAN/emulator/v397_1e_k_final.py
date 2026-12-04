#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V397-1e: FİNAL — K evrim kuralının kesinleştirilmesi + tam doğrulama.

Hipotez (V397-1d): K[j+1] = (2·K[j] + cnt_j) mod 65536, cnt_j = j veya j+1
  pt[j+1] = XNOR(ct[j], K[j]) = NOT(ct[j] ^ K[j])

Bu betik:
  A) cnt kuralının kesinleştirilmesi (124 geçiş)
  B) TAM İLERİ-ÜRETİM: K[0] + ct → pt[1..124] — mesajla karşılaştırma
  C) pt[0] önyükleme çevrimi (izde W_0'dan önceki sahneleme — DX=0x46 aranır)
  D) K[0] tohumunun kökeni (çevrim 0 dilimi — tohum üreticisi)
  E) küçük-parametre dizisinin açıklanması (artık kapanış)
"""
import json
import struct
from collections import Counter

WORK = '/home/z/my-project/work'
TAG = 'v397t'
BASE = 0x10000000
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()
SABLON_VA = 0x10ae1b4a
MESAJ = ("File corrupted! This program has been manipulated and maybe\n"
         "it's infected by a Virus or cracked. This file won't work anymore.")
CEVRIM = 33934
W0 = 135500249

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


pt = [ord(c) for c in MESAJ]
ct = [struct.unpack('<H', DUMP[SABLON_VA - BASE + 2 * k:
                                SABLON_VA - BASE + 2 * k + 2])[0] for k in range(126)]
K = [ct[j] ^ (pt[j + 1] ^ 0xFFFF) for j in range(125)]

# ============================== A) CNT KURALI =================================
R('A) CNT KURALI (K[j+1] − 2·K[j] =?):')
res = [K[j + 1] - ((K[j] << 1) & 0xFFFF) for j in range(124)]
kural_j = sum(1 for j in range(124) if res[j] == j)
kural_j1 = sum(1 for j in range(124) if res[j] == j + 1)
kural_diger = sum(1 for j in range(124) if res[j] not in (j, j + 1))
R(f'   = j: {kural_j}/124 · = j+1: {kural_j1}/124 · diğer: {kural_diger}')
if kural_diger:
    R('   diğer geçişler:')
    for j in range(124):
        if res[j] not in (j, j + 1):
            R(f'      j={j}: artık {res[j]} (j={j}) · K={K[j]:04x}→{K[j + 1]:04x} · '
              f'ct[j]={ct[j]:04x} · pt[j+1]={pt[j + 1]:04x}')

# ============================== B) TAM İLERİ-ÜRETİM ===========================
R('B) TAM İLERİ-ÜRETİM (K[0] + ct → pt):')
K0 = K[0]
for kural_adi, kural in (('cnt=j', lambda j: j), ('cnt=j+1', lambda j: j + 1)):
    Kh = [K0]
    pth = [None]          # pt[0] önyükleme — ayrı
    for j in range(124):
        pth.append((ct[j] ^ Kh[j]) ^ 0xFFFF)          # XNOR
        Kh.append(((Kh[j] << 1) + kural(j)) & 0xFFFF)
    uyum = sum(1 for j in range(1, 125) if pth[j] == pt[j])
    R(f'   kural {kural_adi}: pt[1..124] uyumu {uyum}/124')
    if uyum < 124:
        kotu = [(j, hex(pth[j]), hex(pt[j])) for j in range(1, 125) if pth[j] != pt[j]][:8]
        R(f'      ilk uyumsuzlar (j, üretilen, gerçek): {kotu}')

# karma kural: cnt = j veya j+1 — gerçek değere göre seçilmiş olsaydı:
Kh = [K0]
pth = [None]
for j in range(124):
    pth.append((ct[j] ^ Kh[j]) ^ 0xFFFF)
    gercek_res = K[j + 1] - ((K[j] << 1) & 0xFFFF)
    Kh.append(((Kh[j] << 1) + gercek_res) & 0xFFFF)
uyum = sum(1 for j in range(1, 125) if pth[j] == pt[j])
R(f'   K-uyumlu ileri-üretim (cnt gerçek serbest): {uyum}/124')

# ============================== C) pt[0] ÖNYÜKLEME ============================
R('C) pt[0] ÖNYÜKLEME ÇEVRİMİ (W_0 öncesi sahneleme):')
satir = []
with open(f'{WORK}/v379/{TAG}_tamiz.txt') as f:
    for ln in f:
        p = ln.split()
        satir.append([int(x, 16) for x in p[1:]] + [int(p[0])])
A = satir
N = len(A)
TRACE0 = A[0][9]
RL = {'eax': 1, 'ebx': 2, 'ecx': 3, 'edx': 4, 'esi': 5, 'edi': 6, 'esp': 7, 'ebp': 8}
SAH = 0x10b8252a
sahneleme = [(i, A[i][9], A[i][RL['edx']] & 0xFFFF) for i in range(N)
             if A[i][0] == SAH]
R(f'   izde sahneleme sayısı: {len(sahneleme)}')
for i, n, dx in sahneleme[:6]:
    R(f'      #{n:,} DX=0x{dx:04x} '
      f'({chr(dx) if 32 <= dx < 127 else "?"!r}) — W_0\'dan {n - W0:+,}')
# W_0'dan öncekiler
once = [(i, n, dx) for i, n, dx in sahneleme if n < W0]
R(f'   W_0 öncesi: {len(once)}')
for i, n, dx in once[:4]:
    R(f'      #{n:,} DX=0x{dx:04x}')

# ============================== D) K[0] TOHUMU ================================
R("D) K[0] KÖKENİ (çevrim-0 dilimi — XNOR'un K girdisi):")
# çevrim 0: ct[0] okuması #135,514,998 civarı; or/not deseni oradan izlenebilir
# hızlı yöntem: K_0 = 0x847a; NOT(K_0) = 0x7b85 — izde bu değerin üreticisi
import capstone
md32 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
NOTK0 = K[0] ^ 0xFFFF


def uretici16(bul_reg, deger, before):
    m = deger & 0xFFFF
    for k in range(before - 1, 0, -1):
        if (A[k][RL[bul_reg]] & 0xFFFF) == m and \
           (A[k - 1][RL[bul_reg]] & 0xFFFF) != m:
            return k
    return None


def coz(eip):
    o = eip - BASE
    if 0 <= o < len(DUMP) - 16:
        i = next(md32.disasm(DUMP[o:o + 16], eip), None)
        return f'{i.mnemonic} {i.op_str}' if i else '?'
    return '?'


for hedef_deger, ad in ((NOTK0, 'NOT(K0)'), (K[0], 'K0')):
    k = uretici16('edx', hedef_deger, (135514998 - TRACE0) + 3000)
    if k:
        kp = k - 1
        devam = ' · '.join(coz(A[q][0]) for q in range(kp + 1, kp + 4))
        R(f'   {ad}=0x{hedef_deger:04x} üretici: #{A[kp][9]:,} '
          f'EIP 0x{A[kp][0]:08x}: {coz(A[kp][0])} · sonraki: {devam}')

SONUC['K'] = [hex(x) for x in K]
SONUC['res'] = res
SONUC['sahneleme'] = [{'insn': n, 'dx': hex(dx)} for _, n, dx in sahneleme[:30]]
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v397_k_final.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v397_k_final.json')
