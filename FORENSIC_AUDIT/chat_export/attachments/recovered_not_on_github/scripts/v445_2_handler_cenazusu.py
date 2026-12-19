#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V445-2: STACK-VM HANDLER CENAZUSU — L1/L2 dispatch hedeflerinin sınıflandırması.
V444-2: L1 105 tekil handler (push edi/ret) · L2 113 tekil (push esi/ret).
BU BETİK her handler'ın gövdesini izden çıkarır ve talimat-aile imzasıyla
sınıflandırır: aritmetik-mantık / veri-taşıma / bayrak / kontrol / yığın.
Ayrıca handler'ların ortaklığı (L1∩L2) ve tekrar sayıları kaydedilir.
Çıktı: v445_2_handler_cenazusu.json
"""
import json
import struct
import time
from collections import Counter
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt'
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
md = Cs(CS_ARCH_X86, CS_MODE_32)


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


def coz_cek(a):
    o = va2off(a)
    if o is None:
        return None
    i = next(md.disasm(D[o:o + 15], a), None)
    return i.mnemonic if i else None


ARIT = {'xor', 'add', 'sub', 'rol', 'ror', 'shl', 'shr', 'sar', 'not', 'neg',
        'bswap', 'and', 'or', 'adc', 'sbb', 'rcl', 'rcr', 'imul', 'mul',
        'inc', 'dec', 'lea', 'shld', 'shrd', 'bts', 'btr', 'bt', 'xchg'}
VERI = {'mov', 'movzx', 'movsx', 'movsxd', 'lodsd', 'stosd', 'xlat'}
BAYRAK = {'cmp', 'test', 'cmc', 'clc', 'stc', 'cli', 'sti'}
KONTROL = {'jmp', 'je', 'jne', 'ja', 'jb', 'jae', 'jbe', 'jg', 'jl', 'jge',
           'jle', 'js', 'jns', 'jo', 'jno', 'ret', 'call', 'push', 'pop',
           'pushfd', 'popfd', 'nop', 'aas', 'wait'}

# ---- 1) dispatch hedefleri (izden, 120,5M+) ----
BAS = 120_500_000
l1_ret = []   # (insn, edi)
l2_ret = []
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if n < BAS:
            continue
        eip = int(p[1], 16)
        if eip == 0x1056e150:
            l1_ret.append((n, int(p[7], 16)))
        elif eip == 0x1074c9a0:
            l2_ret.append((n, int(p[6], 16)))
print(f'1) dispatch: L1 {len(l1_ret):,} · L2 {len(l2_ret):,} '
      f'({time.time()-t0:.0f} sn)')

l1_sayac = Counter(h for _, h in l1_ret)
l2_sayac = Counter(h for _, h in l2_ret)
l1_set, l2_set = set(l1_sayac), set(l2_sayac)
print(f'   L1 {len(l1_set)} tekil · L2 {len(l2_set)} tekil · '
      f'ortak {len(l1_set & l2_set)}')


def siniflandir(hedefler, etiket):
    kayitlar = []
    for h, tekrar in hedefler.most_common():
        m1 = coz_cek(h)
        aile = ('arit' if m1 in ARIT else 'veri' if m1 in VERI else
                'bayrak' if m1 in BAYRAK else 'kontrol' if m1 in KONTROL
                else 'diger')
        kayitlar.append({'eip': hex(h), 'tekrar': tekrar,
                         'ilk_komut': m1, 'aile': aile})
    aileler = Counter(k['aile'] for k in kayitlar)
    print(f'2) {etiket} aile dağılımı: {dict(aileler)}')
    return kayitlar, aileler


l1_kayit, l1_aile = siniflandir(l1_sayac, 'L1')
l2_kayit, l2_aile = siniflandir(l2_sayac, 'L2')

# ---- 3) ortak handler'lar ----
ortak = l1_set & l2_set
ortak_kayit = [{'eip': hex(h), 'L1_tekrar': l1_sayac[h],
                'L2_tekrar': l2_sayac[h]} for h in sorted(ortak)]
print(f'3) ortak handler: {len(ortak)}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'l1': {'dispatch': len(l1_ret), 'tekil': len(l1_set),
           'aile_dagilimi': dict(l1_aile),
           'handlerler': l1_kayit},
    'l2': {'dispatch': len(l2_ret), 'tekil': len(l2_set),
           'aile_dagilimi': dict(l2_aile),
           'handlerler': l2_kayit},
    'ortak_handlerler': ortak_kayit,
    'not': 'handler gövde imzası: dispatch hedefindeki İLK komutun ailesi — '
           'tam gövde taraması V446+ malzemesi',
}
json.dump(SONUC, open(f'{W}/v445_2_handler_cenazusu.json', 'w'), indent=1)
print(f'→ v445_2_handler_cenazusu.json ({time.time()-t0:.0f} sn)')
