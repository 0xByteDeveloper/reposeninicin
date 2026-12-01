#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-4b: v377d tamizinden savrulma anının KESİN çıkarımı.

Tam iz #132.1M+. Yürüyüş başlangıcı: ilk +2'lik ardışık EIP zinciri.
Sonra: yürüyüşten önceki son 30 talimat + savrulan talimatın disassembly'si.
Ek: kdf_reads — initterm tablosu okumaları (hangi initializer).
"""
import re, json
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

V = '/home/z/my-project/work/v377'
DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000

eipler = []
pat = re.compile(r'^(\d+) ([0-9a-f]{8})$')
with open(f'{V}/v377d_tamiz.txt') as f:
    for line in f:
        m = pat.match(line.strip())
        if m:
            eipler.append((int(m.group(1)), int(m.group(2), 16)))
print(f"tamiz: {len(eipler)} talimat, #{eipler[0][0]:,}..#{eipler[-1][0]:,}")

# yürüyüş: ardışık +2 adımlarla en az 30 talimat ilerleyen ilk zincir
march_bas = None
run = 1
for i in range(1, len(eipler)):
    if eipler[i][1] == eipler[i-1][1] + 2:
        run += 1
        if run >= 30:
            march_bas = i - 29
            break
    else:
        run = 1
if march_bas:
    print(f"YÜRÜYÜŞ BAŞLANGICI: index {march_bas}, #{eipler[march_bas][0]:,} @0x{eipler[march_bas][1]:08x}")
    print("\n=== YÜRÜYÜŞTEN ÖNCEKİ 35 TALİMAT ===")
    for n, e in eipler[max(0, march_bas-35):march_bas+2]:
        print(f"  #{n:,} 0x{e:08x}")
else:
    print("yürüyüş bulunamadı — çalışma #132.7M bütçesinde savrulmamış olabilir")
    # son 20 talimat
    for n, e in eipler[-20:]:
        print(f"  #{n:,} 0x{e:08x}")

# disassembly
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off is not None and off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None
md = Cs(CS_ARCH_X86, CS_MODE_32)
if march_bas:
    print("\n=== SAVRULMA ÖNCESİ SON 12 BENZERSİZ EIP DİSASSEMBLY ===")
    uniq = []
    seen = set()
    for n, e in eipler[max(0, march_bas-300):march_bas+1]:
        if e not in seen:
            seen.add(e); uniq.append((n, e))
    for n, e in uniq[-12:]:
        off = rva2off(e - BASE)
        if off is None:
            print(f"  0x{e:08x} (#{n:,}): imaj dışı"); continue
        ins = list(md.disasm(data[off:off+16], e))
        if ins:
            t = ins[0]
            print(f"  0x{e:08x} (#{n:,}): {t.mnemonic} {t.op_str}")

# kdf_reads: initterm / tablo okumaları savrulma öncesi
kr = json.load(open(f'{V}/v377d_kdf_reads.json')) if False else json.load(open(f'{V}/v377d_kdf_reads.json'))
if march_bas:
    march_ins = eipler[march_bas][0]
    onceki = [r for r in kr if r[0] < march_ins][-30:]
    print(f"\n=== SAVRULMADAN ÖNCEKİ SON 20 İMAJ OKUMASI ===")
    for r in onceki:
        print(f"  #{r[0]:,} [0x{r[1]:08x}] = 0x{r[2]:08x} @EIP 0x{r[3]:08x}")
