#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-1a/0: YÜRÜYÜŞ ADIM YAPISI KEŞFİ (geri-dilim motoru öncesi).
Her 361 adım için: fetch talimatı (mnemonic + boyut), fetch→yazar talimat
aralığı, ara talimatlar (boru kapağı), EA tekrarları.
Amaç: dilim motorunun karşılaşacağı talimat ailesini envanterlemek.
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from collections import Counter

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(YOL, 'rb').read()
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
md.detail = True
ONB = {}


def talimat(eip):
    if eip not in ONB:
        off = va2off(eip)
        if off is None:
            ONB[eip] = None
        else:
            try:
                ONB[eip] = next(md.disasm(D[off:off + 16], eip))
            except StopIteration:
                ONB[eip] = None
    return ONB[eip]


adimlar = json.load(open(f'{W}/v414_1b_yuruyus_adimlari.json'))
print(f'adım: {len(adimlar)}')

# fetch talimat envanteri
fetch_mn = Counter()
fetch_boyut = Counter()
aralik = []
for a in adimlar:
    if a['fetch_insn'] is None:
        fetch_mn['YOK'] += 1
        continue
    t = talimat(int(a['yazar'], 16))
    ft = talimat(0)  # placeholder
    # fetch eip izden almak lazım — tamiz yükle
    break

# tamiz yükle (pencere)
LO, HI = 128056200, 128066700
iz = {}
with open(f'{W}/v414k1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < LO:
                continue
            if n >= HI:
                break
            iz[n] = [int(x, 16) for x in p[1:10]]
print(f'tamiz [{LO:,},{HI:,}): {len(iz):,} satır')

# sütunlar: p[0]=eip p[1]=eax p[2]=ebx p[3]=ecx p[4]=edx p[5]=esi p[6]=edi p[7]=ESP p[8]=EBP
for a in adimlar:
    if a['fetch_insn'] is None:
        fetch_mn['FETCH-YOK'] += 1
        continue
    fi = a['fetch_insn']
    feip = iz[fi][0] if fi in iz else None
    if feip is None:
        fetch_mn['FETCH-İZ-DIŞI'] += 1
        continue
    ft = talimat(feip)
    if ft is None:
        fetch_mn['ÇÖZÜLEMEDİ'] += 1
        continue
    fetch_mn[ft.mnemonic + ' ' + ft.op_str.split(',')[0].replace('dword ptr', 'dw').replace('byte ptr', 'b').replace('word ptr', 'w').strip()[:22]] += 1
    # boyut: operands'tan
    try:
        for opnd in ft.operands:
            if opnd.type == 3:
                fetch_boyut[opnd.size] += 1
                break
    except Exception:
        pass
    yz = a['insn']
    aralik.append(yz - fi)

print('\nfetch talimat ailesi:')
for k, c in fetch_mn.most_common():
    print(f'  {c:4d}  {k}')
print('fetch okuma boyutu:', dict(fetch_boyut))
ar = Counter(aralik)
print('\nfetch→yazar talimat aralığı (mod):', ar.most_common(10))
print('aralık min/max:', min(aralik), max(aralik))

# EA tekrarları
eas = Counter(a['fetch_ea'] for a in adimlar if a['fetch_ea'])
print(f'\nbenzersiz fetch EA: {len(eas)} / {sum(eas.values())} fetch')
print('en çok tekrar:', eas.most_common(5))
# akış içi/dışı
ic = sum(c for e, c in eas.items() if 0x10615b63 <= int(e, 16) < 0x10615fe0)
print(f'akış içi fetch: {ic}, akış dışı: {sum(eas.values()) - ic}')
dis = [(e, c) for e, c in eas.items() if not (0x10615b63 <= int(e, 16) < 0x10615fe0)]
print('akış dışı EA\'lar:', dis[:10])

# örnek bir adımın fetch→yazar talimat dizisi (ilk xor adımı)
a1 = adimlar[1]
fi, yz = a1['fetch_insn'], a1['insn']
print(f"\nörnek adım #{a1['insn']:,} fetch #{fi:,} → yazar arası talimatlar:")
for n in range(fi, yz + 1):
    if n in iz:
        t = talimat(iz[n][0])
        if t:
            print(f'  #{n:,} @0x{iz[n][0]:08x}  {t.mnemonic} {t.op_str}')
