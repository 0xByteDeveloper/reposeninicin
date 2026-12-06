#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V416-2a: SING YÜRÜYÜŞ ADIM ÇIKARIMI (v414_1b metodolojisinin SING transferi).

Kaynak: v414s3_tamiz.txt (SING tam iz #141.1M-#141.315M) + v414s3_keylog.json.

SING yürüyüşü (V416 keşfi): reset #141,198,249 @0x10babed6 `mov ebx,esi`
EBX←0x1070e1ff (MOB aynası: mov ebx,esi EBX←0x10615fe0 @#128,056,235).
Zincir 831 EBX güncellemesiyle hüküm anahtarı 0x8128c1fc'e ulaşır
(#141,307,683 xor bl,cl @0x10ba124a).

Her adımın geri-dilimi: imaj-fetch (EA+değer) → boru → delta.
Çıktı: v416_2a_sing_yuruyus.json (adım tablosu + EA dağılımı).
"""
import json
import struct
from collections import Counter
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
IMG_LO, IMG_HI = 0x10000000, 0x10bf8200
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


# ---- iz yükle (yürüyüş penceresi) ----
LO, HI = 141198200, 141307695
iz = {}
with open(f'{W}/v414s3_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < LO:
                continue
            if n >= HI:
                break
            iz[n] = [int(x, 16) for x in p[1:10]]  # eip eax ebx ecx edx esi edi ebp esp
print(f'iz satırı: {len(iz):,}  [#{LO:,}, #{HI:,})')
REG_IDX = {'eax': 1, 'ebx': 2, 'ecx': 3, 'edx': 4, 'esi': 5, 'edi': 6,
           'ebp': 7, 'esp': 8}

# ---- yürüyüş segmenti (keylog) ----
kl = json.load(open(f'{W}/v414s3_keylog.json'))
i0 = next(i for i, r in enumerate(kl) if r[0] == 141198249 and r[2] == 0x1070e1ff)
i_verdict = next(i for i, r in enumerate(kl) if r[2] == 0x8128c1fc)
walk = kl[i0:i_verdict + 1]
print(f'yürüyüş EBX güncellemesi: {len(walk)}  (#{walk[0][0]:,} → #{walk[-1][0]:,})')

# ---- imaj-fetch envanteri (pencere içindeki tüm bellek-okuma talimatları) ----
fetchler = {}
for n in sorted(iz):
    eip = iz[n][0]
    t = talimat(eip)
    if not t or not t.mnemonic.startswith('mov'):
        continue
    op = t.op_str
    if '[' not in op or ',' not in op:
        continue
    hedef, kaynak = op.split(',', 1)
    kaynak = kaynak.strip()
    if not (kaynak.startswith('dword ptr [') or kaynak.startswith('word ptr [')
            or kaynak.startswith('byte ptr [') or kaynak.startswith('[')):
        continue
    try:
        ea = None
        for opnd in t.operands:
            if opnd.type == 3:  # MEM
                m = opnd.mem
                if m.base == 0:
                    continue
                base_ad = t.reg_name(m.base)
                if base_ad in REG_IDX:
                    ea = (iz[n][REG_IDX[base_ad]] + m.disp) & 0xFFFFFFFF
                break
    except Exception:
        ea = None
    if ea is None:
        continue
    if IMG_LO <= ea < IMG_HI:
        fetchler[n] = (eip, ea, t)
print(f'imaj-fetch (pencere): {len(fetchler):,} · benzersiz EA: '
      f'{len(set(v[1] for v in fetchler.values())):,}')

# ---- adım tablosu: her EBX güncellemesi için en yakın önceki imaj-fetch ----
GERI = 64
adimlar = []
for r in walk:
    n, eip_yazar, yeni_ebx, esi, ebp = r
    son_fetch = None
    for geri in range(0, GERI):
        m = n - geri
        if m in fetchler:
            fe, fea, ft = fetchler[m]
            off = va2off(fea)
            boyut = 4
            for opnd in ft.operands:
                if opnd.type == 3:
                    boyut = opnd.size or 4
                    break
            ham = D[off:off + boyut]
            son_fetch = dict(insn=m, eip=fe, ea=fea, boyut=boyut,
                             d=int.from_bytes(ham, 'little'))
            break
    adimlar.append(dict(insn=n, yazar=eip_yazar, yeni_ebx=yeni_ebx,
                        fetch=son_fetch))

# delta tablosu
onceki = 0x1070e1ff
for a in adimlar:
    a['delta'] = onceki ^ a['yeni_ebx']
    onceki = a['yeni_ebx']

# ---- istatistik ----
akis_ici = sum(1 for a in adimlar if a['fetch'] and 0x1070e1ff <= a['fetch']['ea'] < 0x1070ec40)
akis_disi = sum(1 for a in adimlar if a['fetch'] and not (0x1070e1ff <= a['fetch']['ea'] < 0x1070ec40))
fetchsiz = sum(1 for a in adimlar if not a['fetch'])
print(f'\nanahtar-akış-fetchli adım: {akis_ici} · akış-dışı: {akis_disi} · fetchsiz: {fetchsiz}')

# akış-dışı fetch EA dağılımı
dis_ea = Counter()
for a in adimlar:
    if a['fetch'] and not (0x1070e1ff <= a['fetch']['ea'] < 0x1070ec40):
        dis_ea[hex(a['fetch']['ea'] & 0xFFFFF000)] += 1
print('akış-dışı fetch EA (4K sayfa):', dict(dis_ea.most_common(10)))

# yazar EIP tekrar yapısı (SING geçiş programı sitesi)
yazar_say = Counter(hex(a['yazar']) for a in adimlar)
print(f'\nyazar EIP çeşitliliği: {len(yazar_say)} benzersiz site')
for k, c in yazar_say.most_common(12):
    print(f'  {k}: {c}')

# delta XOR doğrulaması: baştan sona tüm deltaların XOR'u = k ^ reset
dx = 0
for a in adimlar:
    dx ^= a['delta']
beklenen = 0x1070e1ff ^ 0x8128c1fc
print(f'\nXOR(deltalar) = 0x{dx:08x} · beklenen (reset^k) = 0x{beklenen:08x} · '
      f'{"BİREBİR" if dx == beklenen else "FARKLI"}')

# fetch EA akış ilerleme yapısı: ilk 20 adım
print('\nilk 12 adım:')
for a in adimlar[:12]:
    f = a['fetch']
    print(f"  #{a['insn']:,} yazar=0x{a['yazar']:08x} EBX=0x{a['yeni_ebx']:08x} "
          f"delta=0x{a['delta']:08x} fetch=" +
          (f"#{f['insn']:,} EA=0x{f['ea']:08x} D=0x{f['d']:08x} b={f['boyut']}" if f else 'YOK'))

json.dump([{'insn': a['insn'], 'yazar': hex(a['yazar']),
            'yeni_ebx': hex(a['yeni_ebx']), 'delta': hex(a['delta']),
            'fetch_insn': a['fetch']['insn'] if a['fetch'] else None,
            'fetch_ea': hex(a['fetch']['ea']) if a['fetch'] else None,
            'fetch_d': hex(a['fetch']['d']) if a['fetch'] else None,
            'fetch_boyut': a['fetch']['boyut'] if a['fetch'] else None}
           for a in adimlar],
          open(f'{W}/v416_2a_sing_yuruyus.json', 'w'), indent=1)
print(f'\n→ v416_2a_sing_yuruyus.json ({len(adimlar)} adım)')
