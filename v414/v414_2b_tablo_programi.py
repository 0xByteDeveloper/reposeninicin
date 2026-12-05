#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V414-2b: PARAM TABLOSU PROGRAMININ TAM DECODE'U (ilk yürüyüş = init, 400 okuma).
IZP pencereleri (32 talimat/fetch, üst üste binen) birleştirilerek ilk yürüyüşün
tam talimat dizisi rekonstrue edilir; her 5-bayt kaydın (dword+byte) decode
boru hattı çıkarılır → tablonun VM-programı kayıt-kayıt çözülür.

Çıktı: v414_2b_tablo_programi.json — kayıt tablosu:
  (addr, dword_deger, boru_hatti, cozulmus_delta, bayt_deger, bayt_cozum)
+ yürüyüş-1'in VIP dispatch zinciri (ESI evrimi).
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from collections import Counter

W = '/home/z/my-project/work/v393'
D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))


def va2off(va):
    img = va - BASE
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None


md = Cs(CS_ARCH_X86, CS_MODE_32)
ONB = {}


def t(eip):
    if eip not in ONB:
        off = va2off(eip)
        ONB[eip] = next(md.disasm(D[off:off + 16], eip), None) if off else None
    return ONB[eip]


H = lambda v: int(v, 16) if isinstance(v, str) else v
izp = json.load(open(f'{W}/v414k2_izp_iz.json'))
print(f'IZP: {len(izp):,}')

# ---- yürüyüş-1 penceresi: #67,079-#70,855 (init, 400 okuma) ----
LO, HI = 67079, 70860
iz1 = {}
for r in izp:
    n = r[0]
    if LO <= n < HI:
        iz1[n] = [H(x) for x in r[1:10]]      # eip eax ebx ecx edx esi edi ebp esp
print(f'yürüyüş-1 iz satırı: {len(iz1):,} / {HI-LO:,} talimat'
      f' ({100*(len(iz1))/(HI-LO):.0f}% kapsam)')

# ---- talimat dizisini kur + fetch'leri işaretle ----
OKP = json.load(open(f'{W}/v414k2_oku_pencere.json'))
T_LO, T_HI = 0x10741180, 0x10741310
fetchler = {}
for r in OKP:
    if LO <= r[0] < HI and T_LO <= int(r[1], 16) < T_HI:
        fetchler[r[0]] = (int(r[1], 16), r[2], int(r[3], 16))
print(f'yürüyüş-1 fetch: {len(fetchler)}')

# ---- kayıt çıkarımı: ardışık (dword, byte) çiftleri + aradaki boru hattı ----
kayitlar = []
aktif = None
satirlar = sorted(iz1)
for n in satirlar:
    eip = iz1[n][0]
    tl = t(eip)
    metin = f'{tl.mnemonic} {tl.op_str}' if tl else '?'
    if n in fetchler:
        addr, boyut, deger = fetchler[n]
        if boyut == 4:
            if aktif:
                kayitlar.append(aktif)
            aktif = dict(addr_d=addr, dword=deger, boru=[], insn_d=n)
        else:
            if aktif:
                aktif['addr_b'] = addr
                aktif['bayt'] = deger
                aktif['insn_b'] = n
    elif aktif is not None:
        aktif['boru'].append((n, eip, metin))
if aktif:
    kayitlar.append(aktif)
print(f'kayıt (dword+byte çifti): {len(kayitlar)}')

# ---- her kaydın çözülmüş deltası: ECX izlemesi (fetch→sonraki fetch arası) ----
# dword fetch değeri ECX'e yükleniyor (ilk örnekte mov ecx,[ebx]) — ECX evrimini
# izden takip et: fetch'ten hemen sonra ECX=dword; boru sonunda kalan ECX = delta
for k in kayitlar:
    n0 = k['insn_d']
    ecx = None
    for n in satirlar:
        if n < n0:
            continue
        if n > n0 + 40:
            break
        if n == n0:
            ecx = iz1[n][3]      # fetch SONRASI ilk satır: ecx=dword yüklü
            continue
        # boru talimatlarını uygula (yalnız ecx/ebx/esi hedefli olanlar)
        eip = iz1[n][0]
        tl = t(eip)
        if not tl:
            continue
        m, op = tl.mnemonic, tl.op_str.replace(' ', '')
        once = iz1[n][3] if n in iz1 else None
        sonra = iz1.get(n + 1, [None] * 9)[3] if (n + 1) in iz1 else None
        if once is not None and sonra is not None and sonra != once:
            k.setdefault('ecx_evrim', []).append((n, m, hex(once), hex(sonra)))
        if m in ('xor', 'add', 'sub', 'ror', 'rol', 'bswap', 'not', 'neg', 'dec', 'inc', 'lea') and op.startswith('ecx') or op.startswith('e'):
            pass
    # son ecx = delta (sonraki fetch'e kadar)
    n_son = min(k.get('insn_b', k['insn_d'] + 30), k['insn_d'] + 40)
    if n_son in iz1:
        k['ecx_final'] = iz1[n_son][3]

print('\nİLK 12 KAYIT (dword → boru → ECX-final):')
for k in kayitlar[:12]:
    boru_kisa = ' → '.join(f'{m}' for (_, _, m) in k.get('boru', [])[:8])
    print(f"  @0x{k['addr_d']:x} D=0x{k['dword']:08x} | {boru_kisa}"
          f" | ECX@bayt=0x{k.get('ecx_final', 0):08x} bayt=0x{k.get('bayt', 0):02x}")

# VIP (ESI) evrimi: dispatch'ler
print('\nESI dispatch zinciri (ilk 12 add esi):')
say = 0
for n in satirlar:
    eip = iz1[n][0]
    tl = t(eip)
    if tl and tl.mnemonic == 'add' and tl.op_str.replace(' ', '').startswith('esi,'):
        sonraki = iz1.get(n + 1)
        if sonraki:
            print(f'  #{n:,} add {tl.op_str}: ESI 0x{iz1[n][5]:08x} → 0x{sonraki[5]:08x}')
            say += 1
            if say >= 12:
                break

json.dump([{'addr_d': hex(k['addr_d']), 'dword': hex(k['dword']),
            'bayt': hex(k.get('bayt', 0)),
            'boru': [m for (_, _, m) in k.get('boru', [])],
            'ecx_final': hex(k.get('ecx_final', 0)),
            'ecx_evrim': k.get('ecx_evrim', [])[:6]}
           for k in kayitlar],
          open(f'{W}/v414_2b_tablo_programi.json', 'w'), indent=1)
print(f'\n→ v414_2b_tablo_programi.json ({len(kayitlar)} kayıt)')
