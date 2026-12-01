#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-14: Küçük 4-katı X değerlerinin yazıldığı sitelerin anatomisi."""
import json
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
BASE = 0x10000000
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - BASE
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

def dis(va, n=28, back=20):
    off = va2off(va - back)
    blob = data[off:off + 220]
    out = []
    for i in md.disasm(blob, va - back):
        out.append((i.address, f"{i.mnemonic} {i.op_str}"))
        if len(out) >= n:
            break
    return out

for site in (0x107183f2, 0x10be9392, 0x106206f2):
    print(f"\n=== 0x{site:08x} çevresi (geriye 20, ileriye 8) ===")
    for a, t in dis(site, 28, 20):
        marker = " ← X-YAZAN" if a == site else ""
        print(f"  0x{a:08x}: {t}{marker}")

# rdtsc yakınındaki küçük X'ler: hangi değerler rdtsc'lerin hemen ardında?
kl = json.load(open('/home/z/my-project/work/v375/mkey1_keylog.json'))
rd = json.load(open('/home/z/my-project/work/v375/mkey1_rdtsc.json'))
deltas = []
for i in range(1, len(kl)):
    deltas.append((kl[i][0], kl[i][1], kl[i][2] ^ kl[i-1][2]))

# rdtsc'lerin insn listesi (site bazında)
from collections import defaultdict
site_insns = defaultdict(list)
for n, a in rd:
    site_insns[a].append(n)

print("\n=== RDTSC İNSN'LERİNİN ANINDAKİ X DEĞERLERİ (site 0x10706700, ilk 20) ===")
for n in site_insns[0x10706700][:20]:
    yakin = [x for x in deltas if n - 2 <= x[0] <= n + 60]
    print(f"  rdtsc #{n:,}: " + ", ".join(f"@0x{e:08x} X=0x{d:x}" for _, e, d in yakin[:4]))
