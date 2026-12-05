#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1f: TAMİZ ÖRNEĞİNDEN FETCH-SITE ENVANTERİ (#123.5M, 5000 talimat).
Yöntem: her iz talimatını statik disasm et; bellek-okuma talimatlarının
  okuma adresini yazmaçlardan hesapla; akış bölgelerine (A/B/C/D + uydu)
  düşenler = VM fetch-site'leri.
Çıktı: fetch EIP listesi + fetch talimat türleri + akış başına EIP'ler.
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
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

AKISLAR = [
    (0x10702d40, 0x10703350, 'A'),
    (0x10b86200, 0x10b86510, 'B'),
    (0x10b865c0, 0x10b86680, 'B2'),
    (0x1057cee0, 0x1057d1e0, 'C'),
    (0x1057d290, 0x1057d350, 'C2'),
    (0x10607a70, 0x10607b80, 'D'),
]

# iz oku
iz = []
with open(f'{W}/v413k1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            iz.append([int(p[0])] + [int(x, 16) for x in p[1:10]])
print(f'iz: {len(iz)} talimat')

# her talimat: disasm + bellek operand adresi hesabı
REG = {  # capstone reg → iz sütunu (eax..esp = 2..9 index)
}
fetch = []
for i in range(len(iz) - 1):
    insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp = iz[i]
    off = va2off(eip)
    if off is None:
        continue
    try:
        tal = next(md.disasm(D[off:off+16], eip))
    except StopIteration:
        continue
    if 'ptr [' not in tal.op_str:
        continue
    # bellek adresini kabaca çöz: [reg], [reg+ofs], [reg+reg*1]
    import re
    m = re.match(r'^(?P<bas>\w+)(?:\s*\+\s*(?P<ofs>0x[0-9a-f]+|\d+))?\s*\]?', tal.op_str.split('[')[-1].rstrip(']')) if '[' in tal.op_str else None
    # alternatif: tüm yazmaç adlarını op_str'de ara ve ilkini kullan
    op = tal.op_str
    regs = {'eax': eax, 'ebx': ebx, 'ecx': ecx, 'edx': edx,
            'esi': esi, 'edi': edi, 'ebp': ebp, 'esp': esp}
    # hangi yazmaç bellek referansında?
    aday = None
    for r, v in regs.items():
        if f'[{r}' in op.replace(' ', ''):
            aday = v
            # + ofs?
            mm = re.search(re.escape(r) + r'\s*\+\s*(0x[0-9a-f]+|\d+)', op)
            if mm:
                aday += int(mm.group(1), 0)
            break
    if aday is None:
        continue
    for lo, hi, ad in AKISLAR:
        if lo <= aday < hi:
            fetch.append((insn, eip, ad, aday - lo, tal.mnemonic, tal.op_str, i))
            break

print(f'akış fetch talimatı: {len(fetch)}')
eip_say = Counter(hex(f[1]) for f in fetch)
print(f'\nbenzersiz fetch-EIP: {len(eip_say)}')
for e, c in eip_say.most_common(20):
    ornek = next(f for f in fetch if hex(f[1]) == e)
    print(f'  {e}: {c}×  {ornek[4]} {ornek[5]}  (akış {ornek[2]}, ofset {ornek[3]})')

# akış bazında EIP'ler
akis_eip = defaultdict(set)
for f in fetch:
    akis_eip[f[2]].add(hex(f[1]))
print('\nakış başına fetch-EIP sayısı:')
for k, v in akis_eip.items():
    print(f'  {k}: {len(v)} EIP → {sorted(v)[:6]}')

# fetch dizisi (ilk 24) — talimat akışı
print('\nfetch dizisi (ilk 24):')
for f in fetch[:24]:
    print(f'  #{f[0]:,} 0x{f[1]:08x}: {f[4]} {f[5]}  → akış-{f[2]}+{f[3]}')
