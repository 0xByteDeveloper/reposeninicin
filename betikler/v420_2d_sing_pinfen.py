#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-2d: SING #141.193.08x penceresi — motor #11 ile hedefli doğrulama.
bsf dx,di @#141.193.085 (di=0x6b36) → setp dh @#141.193.086 (iz: dh=1, PF=1).
Motor #11: PF=parity(kaynak&0xFF)=parity(0x36)=1 → setp dh=1 doğal üretilmeli.
"""
import json
import sys
import time

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF

# ---- SING imajı ----
import struct
sing = open('/home/z/my-project/work/binaries/'
            'Singularity_final.UNPACKED.dll', 'rb').read()
e = struct.unpack('<I', sing[0x3C:0x40])[0]
nsec = struct.unpack('<H', sing[e+6:e+8])[0]
so = e + 24 + struct.unpack('<H', sing[e+20:e+22])[0]
SEC_SING = []
for i in range(nsec):
    s = sing[so+40*i:so+40*i+40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24])
    SEC_SING.append((va, vs, ra, rs))
vm.img = sing
vm.SEC = SEC_SING
print('motor SING imajına yamalandı')

# ---- iz penceresi ----
N0, N1 = 141_193_080, 141_193_090
iz = {}
with open(f'{W}/v414s3_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < N0:
                continue
            if n > N1:
                break
            iz[n] = tuple(int(x, 16) for x in p[1:10])
print(f'iz: {len(iz)} satır')

REG_SIRA = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
cpu = vm.CPU()
(eip0, eax, ebx, ecx, edx, esi, edi, esp, ebp) = iz[N0]
cpu.R.update(eax=eax, ebx=ebx, ecx=ecx, edx=edx, esi=esi, edi=edi,
             esp=esp, ebp=ebp)
cpu.eip = eip0
cpu.insn = N0
# bayrak durumları bilinmiyor — add al,0xc8 kendi bayraklarını yazar,
# bsf #11 ile tüm PF/SF/CF/OF/AF'yi yeniden kurar → başlangıç önemsiz

eslesme = 0
sapma = None
for n in range(N0, N1):
    ham = vm.img_read(cpu.eip, 16)
    insn = next(vm.md.disasm(ham, cpu.eip))
    once_pf = cpu.pf
    cpu.eip = insn.address
    devam = vm.calistir(cpu, insn)
    cpu.insn = n + 1
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    gercek = iz.get(n + 1)
    if gercek is None:
        break
    benim = (cpu.eip,) + tuple(cpu.R[r] for r in REG_SIRA)
    ok = benim == gercek
    eslesme += ok
    etiket = ''
    if insn.mnemonic in ('bsf', 'bsr'):
        etiket = f' [bsf → motor PF={cpu.pf} SF={cpu.sf}]'
    if insn.mnemonic.startswith('setp') or insn.mnemonic.startswith('j'):
        etiket = f' [okuyucu → motor PF={once_pf}]'
    print(f'#{n} {insn.mnemonic} {insn.op_str}{etiket}'
          f' {"✓" if ok else "✗ BENİM=" + str(tuple(hex(x) for x in benim)) + " İZ=" + str(tuple(hex(x) for x in gercek))}')
    if not ok and sapma is None:
        sapma = n
print(f'\neşleşme: {eslesme}/{N1-N0} · ilk sapma: {sapma}')
