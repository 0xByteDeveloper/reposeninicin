#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V416-3b(v2): PARAM ÜRETİM ZİNCİRİ — pencere-içi ilk-görünüm düzeltmesi.

v1 hatası: global ilk görünüm kullanıldı → pencere öncesi değerler
'SABIT' sanıldı. v2: her sorgu için [lo,hi) penceresinde ilk görünüm taranır.
Dip: (a) İMAJ-FETCH (tablo/imaj baytı) · (b) PENCERE-DIŞI (önceki fazdan
taşınan değer — init/yürüyüş ürünü) · (c) derinlik sınırı.
"""
import json
import struct
from bisect import bisect_left
from collections import Counter
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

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
IMG_LO, IMG_HI = BASE, BASE + 0xc03000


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
        ONB[eip] = next(md.disasm(D[off:off + 16], eip)) if off is not None else None
    return ONB[eip]


iz = {}
SIRA = []
with open(f'{W}/v415t1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            iz[n] = [int(x, 16) for x in p[1:10]]
            SIRA.append(n)
KOL = ['eip', 'eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp']

oku_h = {}
for r in json.load(open(f'{W}/v415t1_olay_okuma.json')):
    oku_h.setdefault(r[0], []).append((int(r[1], 16), int(r[2], 16)))
yaz_h = {}
for r in json.load(open(f'{W}/v415t1_olay_yazma.json')):
    yaz_h.setdefault(r[0], []).append((int(r[1], 16), int(r[4], 16), int(r[3], 16)))

SIRA.sort()


def pencere_ilk(deger, lo, hi):
    i = bisect_left(SIRA, lo)
    while i < len(SIRA) and SIRA[i] < hi:
        n = SIRA[i]
        r = iz[n]
        for k in range(1, 9):
            if r[k] == deger:
                return n, KOL[k]
        i += 1
    return None


def geri_dilim(hedef, lo, hi, derinlik=0, govde=None):
    if derinlik > 24 or (govde and len(govde) > 600):
        return [{'dip': 'DERİNLİK-SINIRI', 'deger': hex(hedef)}]
    g = pencere_ilk(hedef, lo, hi)
    if g is None:
        return [{'dip': 'PENCERE-DIŞI (önceki faz)', 'deger': hex(hedef)}]
    n, kol = g
    onceki = iz.get(n - 1)
    if onceki is None:
        return [{'dip': 'İZ-BAŞI', 'deger': hex(hedef)}]
    yazar_eip = onceki[0]
    t = talimat(yazar_eip)
    if t is None:
        return [{'dip': 'ÇÖZÜMLENEMEDİ', 'deger': hex(hedef)}]
    mn, ops = t.mnemonic, t.op_str
    dugum = {'insn': n, 'yazar': hex(yazar_eip), 'mn': f'{mn} {ops}',
             'deger': hex(hedef)}
    # bellekten mi geliyor
    if '[' in ops and mn.startswith(('mov', 'pop')):
        ea_bul = None
        for (a, v) in oku_h.get(n - 1, []):
            if v == hedef:
                ea_bul = a
                break
        if ea_bul is not None:
            if IMG_LO <= ea_bul < IMG_HI:
                return [{**dugum, 'dip': 'İMAJ-FETCH', 'ea': hex(ea_bul)}]
            # yığın yuvası: son yazımı bul (pencere içinde)
            aday = None
            for wn in sorted(yaz_h):
                if wn >= n:
                    break
                if wn < lo:
                    continue
                for (wea, weip, wdeger) in yaz_h[wn]:
                    if wea == ea_bul:
                        aday = (wn, wdeger)
            if aday:
                wn, wdeger = aday
                if wdeger == hedef:
                    return geri_dilim(hedef, lo, wn, derinlik + 1, (govde or []) + [dugum])
                return geri_dilim(wdeger, lo, wn + 1, derinlik + 1, (govde or []) + [dugum])
            return [{**dugum, 'dip': 'YIĞIN-KAYNAKSIZ (pencere öncesi yazım)', 'ea': hex(ea_bul)}]
    girdiler = []
    for rn in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi'):
        if rn in ops:
            v = onceki[1 + ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi'].index(rn)]
            girdiler.append((rn, v))
    dallar = []
    for rn, v in girdiler:
        if v == hedef:
            continue
        dallar += geri_dilim(v, lo, n, derinlik + 1, (govde or []) + [dugum])
    if not dallar:
        import re as _re
        imm = _re.findall(r'0x[0-9a-f]+', ops)
        return [{**dugum, 'dip': 'SABIT-GİRDİ', 'imm': imm}]
    return dallar


hedefler = {
    'boyut_girdi_A(0xa08f1a82)': (0xa08f1a82, 460000, 549363),
    'boyut_girdi_B(0x5f70a024)': (0x5f70a024, 460000, 549161),
    'bas_ofset(0x5d9984)': (0x5d9984, 460000, 547768),
    'crc_girdi_A(0x45ad0808)': (0x45ad0808, 460000, 552959),
    'crc_girdi_B(0x00101394)': (0x00101394, 460000, 552959),
}
rapor = {}
for ad, (v, lo, hi) in hedefler.items():
    dallar = geri_dilim(v, lo, hi)
    dip_say = Counter(d.get('dip', '?') for d in dallar)
    print(f'{ad}: dal {len(dallar)} · dip: {dict(dip_say)}')
    rapor[ad] = {'dal': len(dallar), 'dip_say': dict(dip_say), 'dallar': dallar}

json.dump(rapor, open(f'{W}/v416_3b_zincir_derin.json', 'w'), indent=1)
print('→ v416_3b_zincir_derin.json')
