#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2e: C-sınıfı EBX yazarlarının disassembly'si — dword decoder serimi.

C-sınıfı (büyük XOR delta) güncellemelerin yazar EIP'lerindeki TALİMATLAR:
  - talimat ne? (xor ebx,eax bekleniyor)
  - öncesinde eax NEREDEN yükleniyor? ([esi], [ebp], [edi], statik?)
Amaç: offline decoder simülatörü için kaynak adres kuralını çıkarmak.
"""
import json
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
V = '/home/z/my-project/work/v375'
BASE = 0x10000000
M = 0xFFFFFFFF

pe = pefile.PE(DLL)
data = open(DLL, 'rb').read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off is not None and off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

def dis(eip, back=14, fwd=6):
    """EIP'ten back talimat geriye, fwd ileriye disassemble (lineer değil —
    geriye hizalama için bayt kaydır: VMP-mutasyonlu kod sabit uzunluklu değil,
    bu yüzden EIP-64..EIP+24 aralığını kes ve EIP'e denk gelen satırı bul)."""
    off = rva2off(eip - BASE)
    if off is None:
        return None
    lo = max(0, off - 72)
    blob = data[lo:off + 28]
    best = []
    for skip in range(0, 72):
        try:
            ins = list(md.disasm(blob[skip:], BASE + lo + skip))
        except Exception:
            continue
        addrs = [i.address for i in ins]
        if eip in addrs:
            k = addrs.index(eip)
            if k >= 8:  # en az 8 talimat öncesi görünsün
                return ins[max(0, k - back):k + fwd]
    return None

kl = json.load(open(f'{V}/mkey12_keylog.json'))
recs = []
for i in range(1, len(kl)):
    a, b = kl[i-1][2], kl[i][2]
    recs.append(dict(i=i, insn=kl[i][0], eip=kl[i][1], ebx=b, X=(a ^ b) & M))

buyuk = [r for r in recs if r['X'] > 0x10000]
kucuk = [r for r in recs if r['X'] <= 0x400]
cyaz = Counter(r['eip'] for r in buyuk)
ayaz = Counter(r['eip'] for r in kucuk)
print(f"C yazar top-12: {[(hex(a), b) for a, b in cyaz.most_common(12)]}")
print(f"A yazar top-12: {[(hex(a), b) for a, b in ayaz.most_common(12)]}")

def goster(eip, ad):
    ins = dis(eip)
    if ins is None:
        print(f"\n### {ad} 0x{eip:08x}: disassemble edilemedi")
        return
    print(f"\n### {ad} 0x{eip:08x}:")
    for t in ins:
        isaret = ' <<<' if t.address == eip else ''
        print(f"  0x{t.address:08x}: {t.mnemonic:8s} {t.op_str}{isaret}")

# en sık 5 C-yazar + 2 A-yazar
for eip, _ in cyaz.most_common(5):
    goster(eip, 'C-YAZAR')
for eip, _ in ayaz.most_common(2):
    goster(eip, 'A-YAZAR')
