#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-6e: IZP PARÇALARINDAN YUVA EVRİMİ — sayaç ve biriktirici avı.
Her izp parçasında (40 talimat) bellek-yazım talimatlarını statik disasm +
  yazmaç değerleriyle çöz; hedef = VM yuvası (0x2f6xxx-0x2f8xxx) ise kaydet.
Zaman sırasına diz → her yuvanın değer evrimi → sayaç/biriktirici tespiti.
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86 import *
from collections import Counter, defaultdict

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
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))

def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True
REGMAP = {X86_REG_EAX: 2, X86_REG_EBX: 3, X86_REG_ECX: 4, X86_REG_EDX: 5,
          X86_REG_ESI: 6, X86_REG_EDI: 7, X86_REG_EBP: 8, X86_REG_ESP: 9}

iz = json.load(open(f'{W}/v413k5_izp_iz.json'))
def R(x):
    return int(x, 16) if isinstance(x, str) else x
kayitlar = [[R(v) for v in r] for r in iz]
print(f'izp: {len(kayitlar):,}')

dis_onbellek = {}
def talimat(eip):
    if eip not in dis_onbellek:
        off = va2off(eip)
        dis_onbellek[eip] = next(md.disasm(D[off:off+16], eip), None) if off else None
    return dis_onbellek[eip]

# bellek-yazım talimatları: hedef adresi VM yuva aralığında (0x2f6000-0x2f8000)
yuva_yaz = defaultdict(list)   # adres → [(insn, değer)]
for i in range(len(kayitlar) - 1):
    k = kayitlar[i]
    insn, eip = k[0], k[1]
    t = talimat(eip)
    if not t or t.mnemonic not in ('mov', 'add', 'sub', 'xor', 'inc', 'dec'):
        continue
    for op in t.operands:
        if op.type != X86_OP_MEM or not (op.access & 2):  # yazma
            continue
        mem = op.mem
        adr = 0
        if mem.base != 0:
            kol = REGMAP.get(mem.base)
            if kol is None:
                break
            adr += k[kol]
        if mem.index != 0:
            kol = REGMAP.get(mem.index)
            if kol is None:
                break
            adr += k[kol] * mem.scale
        adr += mem.disp
        if 0x2f6000 <= adr < 0x2f8000:
            # yazılan değer: sonraki kayıtta kaynak yazmacın değeri (kaba)
            # talimatın kaynak operandından yazmaç adını al
            if len(t.operands) >= 2 and t.operands[1].type == X86_OP_REG:
                rk = REGMAP.get(t.operands[1].reg)
                if rk is not None:
                    yuva_yaz[adr].append((insn, kayitlar[i + 1][rk], t.mnemonic))
        break

print(f'yuva: {len(yuva_yaz)}')
top = sorted(yuva_yaz.items(), key=lambda x: -len(x[1]))
print('\n--- en çok yazılan yuvalar (izp parçalarında) ---')
for adr, kay in top[:16]:
    print(f'  [0x{adr:x}]: {len(kay):,} yazım')

# sayaç adayı: değer dizisi monoton mu? küçük artışlar mı?
print('\n--- sayaç adayı taraması ---')
for adr, kay in top[:16]:
    kay.sort()
    deger = [v for _, v, _ in kay]
    if len(deger) < 8:
        continue
    art = sum(1 for i in range(1, len(deger)) if deger[i] > deger[i-1])
    farklar = Counter(deger[i] - deger[i-1] for i in range(1, len(deger)))
    en_sık_fark, adet = farklar.most_common(1)[0] if farklar else (0, 0)
    print(f'  [0x{adr:x}]: artış-oranı {art}/{len(deger)-1} · en sık fark '
          f'{en_sık_fark:+d} ({adet}×) · ilk..son {deger[0]:#x}..{deger[-1]:#x}')

# 0x2f7100-0x2f7110 alanının değer evrimi (M2/M3 alanı — faz sonuna doğru)
print('\n--- M2/M3 alanı (0x2f70f0-0x2f7118) izp parçalarındaki son değerler ---')
for adr in range(0x2f70f0, 0x2f7118, 4):
    if adr in yuva_yaz:
        kay = sorted(yuva_yaz[adr])
        son8 = kay[-8:]
        print(f'  [0x{adr:x}]: {len(kay):,} yazım · son: ' +
              ' '.join(f'#{t:,}:{v:#x}' for t, v, _ in son8[-4:]))
