#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-4b: #849,460-849,472 sapma noktasının adım-adım röntgeni.
Emülatör durumunu iz satırlarıyla yan yana basar."""
import json
import sys

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm

W = '/home/z/my-project/work/v393'
N0 = 546_900
M32 = 0xFFFFFFFF
ALT, UST = 850_330, 850_345

iz = {}
with open(f'{W}/v415t1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < N0:
                continue
            if n > UST + 5:
                break
            iz[n] = (int(p[1], 16), int(p[2], 16), int(p[3], 16),
                     int(p[4], 16), int(p[5], 16), int(p[6], 16),
                     int(p[7], 16), int(p[8], 16), int(p[9], 16))

yo = json.load(open(f'{W}/v415t1_olay_okuma.json'))
pencere_okuma = sorted(((int(i), int(a, 16), int(v, 16)) for i, a, v, e in yo
                        if N0 <= int(i) <= UST + 5), key=lambda x: x[0])
tohum = {}
for i, a, v in pencere_okuma:
    for k in range(4):
        if (a + k) not in tohum:
            tohum[a + k] = (v >> (8 * k)) & 0xFF

cpu = vm.CPU()
(eip0, eax, ebx, ecx, edx, esi, edi, esp, ebp) = iz[N0]
cpu.R.update(eax=eax, ebx=ebx, ecx=ecx, edx=edx, esi=esi, edi=edi,
             esp=esp, ebp=ebp)
for a, b_ in tohum.items():
    cpu.mem[a] = b_
cpu.eip = eip0

for n in sorted(iz):
    if n < ALT:
        # yine de çalıştır (durum ilerlesin) ama karşılaştırma yazdırma
        pass
    satir = iz[n]
    if cpu.eip != satir[0]:
        print(f'#{n}: EIP SAPMA motor={cpu.eip:#x} iz={satir[0]:#x}')
        break
    ham = vm.img_read(cpu.eip, 16)
    insn = next(vm.md.disasm(ham, cpu.eip))
    if ALT <= n <= UST:
        print(f'#{n} @{cpu.eip:#x}: {insn.mnemonic} {insn.op_str}')
        print(f'     giriş: eax={cpu.R["eax"]:#010x} ebx={cpu.R["ebx"]:#010x} '
              f'ecx={cpu.R["ecx"]:#010x} edx={cpu.R["edx"]:#010x} '
              f'cf={cpu.cf} of={cpu.of} zf={cpu.zf} sf={cpu.sf}')
        print(f'     iz-gir: eax={satir[1]:#010x} ebx={satir[2]:#010x} '
              f'ecx={satir[3]:#010x} edx={satir[4]:#010x}')
    devam = vm.calistir(cpu, insn)
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    sonraki = iz.get(n + 1)
    if ALT <= n <= UST and sonraki:
        gercek = (cpu.eip, cpu.R['eax'], cpu.R['ebx'], cpu.R['ecx'],
                  cpu.R['edx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'],
                  cpu.R['ebp'])
        bek = sonraki
        ok = '✓' if gercek == bek else '✗'
        fark = [t for t in range(9) if gercek[t] != bek[t]]
        print(f'     çıkış: ecx={cpu.R["ecx"]:#010x} edx={cpu.R["edx"]:#010x} '
              f'cf={cpu.cf} {ok} {fark if fark else ""}')
        if gercek != bek:
            print(f'     iz-çık: eax={bek[1]:#010x} ebx={bek[2]:#010x} '
                  f'ecx={bek[3]:#010x} edx={bek[4]:#010x}')
            break
