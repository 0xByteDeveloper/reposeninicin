#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V414-1b: YÜRÜYÜŞ VERİ-AKIŞI ÇIKARIMI (çatlak atribüsyonu girdisi).
Kaynak: v414k1_tamiz.txt yürüyüş penceresi #128,056,231-#128,066,660.

Amaç: her EBX güncellemesinin (361 adet) GERİ DİLİMİ:
  - imaj-fetch (mov reg,[ea]) → EA + değer + EIP
  - boru hattı (sub/add/xor/rol/ror/not/neg/lea/bswap...)
  - EBX'e XOR'lanan delta
Çıktı: adım tablosu (fetch_ea, fetch_deger, boru, delta) + EA dağılımı.
Soru: yürüyüş YALNIZ [0x10615b63, 0x10615fe0) akışından mı okuyor?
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


def img_oku(va, n=4):
    off = va2off(va)
    if off is None:
        return None
    return struct.unpack_from('<I', D, off)[0]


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
                ONB[eip] = next(md.disasm(D[off:off+16], eip))
            except StopIteration:
                ONB[eip] = None
    return ONB[eip]


# iz yükle
LO, HI = 128056231, 128066660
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
            iz[n] = [int(x, 16) for x in p[1:10]]  # eip eax ebx ecx edx esi edi ebp esp

print(f'iz satırı: {len(iz):,}  [#{LO:,}, #{HI:,})')
REG_IDX = {'eax': 1, 'ebx': 2, 'ecx': 3, 'edx': 4, 'esi': 5, 'edi': 6,
           'ebp': 7, 'esp': 8}

# EBX güncellemeleri (keylog'dan)
kl = json.load(open(f'{W}/v414k1_keylog.json'))
i0 = next(i for i, r in enumerate(kl) if r[0] == 128056235)
i1 = next(i for i, r in enumerate(kl) if r[2] == 0xf3faa6e0)
walk = kl[i0:i1 + 1]
print(f'yürüyüş güncellemeleri: {len(walk)}')

# her imaj-fetch'i bul: bellek-okuma talimatları (imaj EA)
fetchler = []
for n in sorted(iz):
    eip = iz[n][0]
    t = talimat(eip)
    if not t or not t.mnemonic.startswith('mov'):
        continue
    # yalnız reg,[mem] biçimi
    op = t.op_str
    if '[' not in op or ',' not in op:
        continue
    hedef, kaynak = op.split(',', 1)
    kaynak = kaynak.strip()
    if not kaynak.startswith('dword ptr [') and not kaynak.startswith('word ptr [') \
            and not kaynak.startswith('byte ptr [') and not kaynak.startswith('['):
        continue
    # EA hesapla: [reg] / [reg+disp] / [reg+reg*1] biçimleri — capstone detay
    try:
        ea = None
        for opnd in t.operands:
            if opnd.type == 3:  # MEM
                m = opnd.mem
                taban = m.base
                if taban == 0:
                    continue
                import capstone
                base_ad = t.reg_name(taban)
                if base_ad in REG_IDX:
                    ea = iz[n][REG_IDX[base_ad]] + m.disp
                break
    except Exception:
        ea = None
    if ea is None:
        continue
    if 0x10000000 <= ea < 0x10000000 + 0xc03000:
        fetchler.append((n, eip, ea, iz[n]))

print(f'imaj-fetch sayısı: {len(fetchler):,}')
ea_say = Counter(ea for _, _, ea, _ in fetchler)
print(f'benzersiz EA: {len(ea_say):,}')
# EA aralık dağılımı
araliklar = Counter()
for ea in ea_say:
    if 0x10615b63 <= ea < 0x10615fe0:
        araliklar['ANAHTAR-AKIŞI [0x10615b63,0x10615fe0)'] += 1
    elif 0x10702d40 <= ea < 0x10703350:
        araliklar['AKIŞ-A'] += 1
    elif 0x10b86200 <= ea < 0x10b86680:
        araliklar['AKIŞ-B'] += 1
    elif 0x1057cee0 <= ea < 0x1057d350:
        araliklar['AKIŞ-C'] += 1
    elif 0x10607a70 <= ea < 0x10607b80:
        araliklar['AKIŞ-D'] += 1
    elif 0x1060b300 <= ea < 0x1060b400:
        araliklar['HÜKÜM-KODU (0x1060b3xx)'] += 1
    else:
        araliklar['DİĞER'] += 1
print('EA aralık dağılımı (benzersiz):')
for k, c in araliklar.most_common():
    print(f'  {k}: {c}')
# en sıcak 20 EA
print('en sıcak 20 EA:', [(hex(e), c) for e, c in ea_say.most_common(20)])

# her EBX güncellemesine en yakın ÖNCEKİ fetch → adım tablosu
adimlar = []
son_fetch = None
walk_set = {r[0] for r in walk}
for n in sorted(iz):
    if n in walk_set:
        onceki = iz.get(n - 1)
        if onceki is not None:
            t = talimat(onceki[0])
            adimlar.append(dict(insn=n, eip=onceki[0],
                                talimat=(t.mnemonic + ' ' + t.op_str) if t else '?',
                                son_fetch=son_fetch))
    for (fn, fe, fea, fregs) in []:
        pass
    # fetch listesinde n var mı (linear yerine dict)
    pass

fetch_dict = {}
for (fn, fe, fea, fregs) in fetchler:
    fetch_dict[fn] = (fe, fea)

adimlar = []
for n in sorted(walk_set):
    # güncellemeyi yazan talimat = n-1; ondan önceki SON imaj-fetch'i bul (geriye 40'a kadar)
    yazar = iz.get(n - 1)
    son_fetch = None
    for geri in range(0, 48):
        m = n - 1 - geri
        if m in fetch_dict:
            fe, fea = fetch_dict[m]
            son_fetch = (m, fe, fea, img_oku(fea) if fea is not None else None)
            break
    adimlar.append(dict(insn=n, eip=yazar[0] if yazar else 0,
                        fetch=son_fetch))

# fetch EA'ların anahtar-akışı kapsamı
akis_ici = sum(1 for a in adimlar if a['fetch'] and 0x10615b63 <= a['fetch'][2] < 0x10615fe0)
akis_disi = sum(1 for a in adimlar if a['fetch'] and not (0x10615b63 <= a['fetch'][2] < 0x10615fe0))
fetchsiz = sum(1 for a in adimlar if not a['fetch'])
print(f'\nEBX güncellemesi adım tablosu: {len(adimlar)} · anahtar-akış-fetchli: {akis_ici}'
      f' · akış-dışı-fetchli: {akis_disi} · fetch-siz: {fetchsiz}')
print('ilk 15 adım:')
for a in adimlar[:15]:
    f = a['fetch']
    print(f"  #{a['insn']:,} @0x{a['eip']:08x}  fetch=" +
          (f"#{f[0]:,} EA=0x{f[2]:08x} D=0x{f[3]:08x}" if f else 'YOK'))

json.dump([{'insn': a['insn'], 'eip': hex(a['eip']),
            'fetch_insn': a['fetch'][0] if a['fetch'] else None,
            'fetch_ea': hex(a['fetch'][2]) if a['fetch'] else None,
            'fetch_d': hex(a['fetch'][3]) if a['fetch'] and a['fetch'][3] is not None else None}
           for a in adimlar],
          open(f'{W}/v414_1b_yuruyus_adimlari.json', 'w'), indent=1)
print(f'\n→ v414_1b_yuruyus_adimlari.json')
