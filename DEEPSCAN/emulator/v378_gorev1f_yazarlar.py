#!/usr/bin/env python3
"""V378 Görev 1f: 1.656 EBX-yazar talimatının sınıflandırılması (disassembly).
Amaç: anahtar zinciri geri-yayılımının yapılabilirliği — op tipleri (xor/add/sub/mov/...)."""
import json, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from collections import Counter

WORK = '/home/z/my-project/work'
BASE = 0x10000000

class PE:
    def __init__(self, yol):
        self.img = open(yol, 'rb').read()
        e_lfanew = struct.unpack('<I', self.img[0x3C:0x40])[0]
        nsec = struct.unpack('<H', self.img[e_lfanew+6:e_lfanew+8])[0]
        opt_size = struct.unpack('<H', self.img[e_lfanew+20:e_lfanew+22])[0]
        sec_off = e_lfanew + 24 + opt_size
        self.bolumler = []
        for i in range(nsec):
            s = self.img[sec_off + 40*i:sec_off + 40*i + 40]
            vsize, vaddr, rsize, raddr = struct.unpack('<IIII', s[8:24])
            self.bolumler.append((vaddr, vsize, raddr, rsize))
    def bayt(self, adres, n=16):
        rva = adres - BASE
        for vaddr, vsize, raddr, rsize in self.bolumler:
            if vaddr <= rva < vaddr + max(vsize, rsize):
                d = rva - vaddr
                if d < rsize:
                    return self.img[raddr+d:raddr+d+n]
        return None

mob = PE(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll')
md = Cs(CS_ARCH_X86, CS_MODE_32)

kl = json.load(open(f'{WORK}/v377/v377b_keylog.json'))
yazar_sayac = Counter(r[1] for r in kl)
print(f"{len(yazar_sayac)} benzersiz yazar — disassembly sınıflandırması:\n")

sinif = Counter()
ornek = {}
hatali = []
for eip in sorted(yazar_sayac):
    b = mob.bayt(eip, 8)
    if b is None:
        hatali.append(eip); continue
    try:
        insn = next(md.disasm(b, eip))
    except StopIteration:
        hatali.append(eip); continue
    m = insn.mnemonic; op = insn.op_str
    # basit desen: mnemonic + ebx konumu
    if 'ebx' in op.split(',')[0] and m in ('xor','add','sub','and','or','mov','lea','not','neg','xchg','imul'):
        desen = f"{m} ebx, X"
    elif op.strip() == 'ebx' and m in ('not','neg','inc','dec'):
        desen = f"{m} ebx"
    elif 'ebx' in op:
        desen = f"{m} ...ebx..."
    else:
        desen = f"{m} {op}"
    sinif[desen] += 1
    if desen not in ornek:
        ornek[desen] = (eip, f"{m} {op}")

print("=== OP DESENLERİ (yazar talimat) ===")
for d, n in sinif.most_common(30):
    e, tam = ornek[d]
    print(f"  {n:6d}× {d:24s} örnek 0x{e:08x}: {tam}")
print(f"\neşlenemeyen: {len(hatali)}")
if hatali[:5]:
    print([hex(x) for x in hatali[:5]])
