#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432-2a: ÜRETİCİ GAP KEŞFİ — M değeri (0x0605aa20) ve [EBP] çiftlerinin
izde/arşivde ilk-görünüm arkeolojisi.
1) v431u1 yazma dökümü: EBP-bölgesi yazmaları (0x2f7b40-70).
2) v431u1 izinde GAP-4 bandı: M=0x0605aa20 / EP=0x0600962a ilk görünümleri.
3) 0x106a0e50..0x106a0e94 (kelebek bölgesi) capstone çözümlemesi.
Çıktı: v432_2a_gap_kesif.json
"""
import gzip
import json
import struct

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
SONUC = {}

# ---- 1) v431u1 yazma dökümü: EBP-bölgesi yazmaları ----
y = json.load(open(f'{W}/v431u1_son_yazma.json'))
ebpb = [e for e in y if 0x2f7b40 <= int(e[1], 16) <= 0x2f7b70]
print(f'1) v431u1 EBP-bölgesi yazmaları (0x2f7b40-70): {len(ebpb)} adet')
for e in ebpb[:16]:
    print(f"   @{e[0]:,} [{e[1]}]={e[3]} (EIP {e[4]})")
SONUC['ebp_yazmalari_v431u1'] = ebpb[:64]

# ---- 2) GAP-4 bandında M/EP ilk görünümleri ----
M = 0x0605aa20
EP = 0x0600962a
bulunan = []
with gzip.open(f'{W}/v431u1_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        insn = int(p[0])
        if not (101_765_521 <= insn <= 101_805_015):
            continue
        regs = {'EAX': int(p[2], 16), 'EBX': int(p[3], 16), 'ECX': int(p[4], 16),
                'EDX': int(p[5], 16), 'ESI': int(p[6], 16), 'EDI': int(p[7], 16)}
        for ad, v in regs.items():
            if v == M or v == EP:
                bulunan.append((insn, int(p[1], 16), ad, v))
                if len(bulunan) > 24:
                    break
        if len(bulunan) > 24:
            break
print('2) GAP-4 bandında M/EP ilk görünümleri (ilk 24):')
for b in bulunan[:24]:
    print(f"   @{b[0]:,} EIP {b[1]:#x} {b[2]}={b[3]:#010x}")
SONUC['m_ep_ilk_gorunum'] = [
    {'insn': b[0], 'eip': hex(b[1]), 'yazmac': b[2], 'deger': hex(b[3])}
    for b in bulunan[:24]]

# ---- 3) kelebek bölgesi çözümlemesi ----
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


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


md = Cs(CS_ARCH_X86, CS_MODE_32)
print('3) 0x106a0e50..0x106a0e94 çözümlemesi:')
kelebek = []
for insn in md.disasm(oku(0x106a0e50, 0x44), 0x106a0e50):
    print(f"   {insn.address:#010x}: {insn.mnemonic:7s} {insn.op_str}")
    kelebek.append({'adres': hex(insn.address), 'komut': insn.mnemonic,
                    'operand': insn.op_str})
SONUC['kelebek_bolgesi'] = kelebek
json.dump(SONUC, open(f'{W}/v432_2a_gap_kesif.json', 'w'), indent=1)
print('→ v432_2a_gap_kesif.json')
