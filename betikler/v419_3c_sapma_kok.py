#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V419-3c: SING emülasyon sapması #66 — adım-adım root-cause.
Soru: motor #065 `rcr al,cl`-de al'yi DEĞİŞTİRİYOR (0x05→0x14) ama oracle
#066'da yalnız edx sapması bildirdi. Ya (a) iz #066 eax=0xffa1de05 ile
motor eax=0xffa1de14 eşleşmedi ve JSON'da insn numarası kayıyor, ya (b)
motor başka bir şey yaptı. Bayraklar dahil tam kayıt + adım numaraları."""
import json
import struct
import sys
import time

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
N0 = 141_100_000
t0 = time.time()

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
img_base = struct.unpack('<I', sing[e+52:e+56])[0]
assert img_base == 0x10000000
vm.img = sing
vm.SEC = SEC_SING

iz = {}
with open(f'{W}/v414s3_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < N0:
                continue
            if n > 141_100_120:
                break
            iz[n] = tuple(int(x, 16) for x in p[1:10])

okuma = json.load(open(f'{W}/v414s3_olay_okuma.json'))
yazma = json.load(open(f'{W}/v414s3_olay_yazma.json'))

# tohum (v419_3b ile aynı)
tohum = {}
for r in yazma:
    X = int(r[0])
    if X > N0:
        continue
    adres, boyut, deger = int(r[1], 16), int(r[2]), int(r[3], 16)
    for k in range(boyut):
        tohum[adres + k] = (deger >> (8 * k)) & 0xFF
pencere_okuma = sorted(((int(i), int(a, 16), int(v, 16)) for i, a, v, _
                        in okuma if N0 + 1 <= int(i) <= 141_100_121),
                       key=lambda x: x[0])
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
cpu.insn = N0

print('n          EIP         talimat                     eax        edx'
      '        CF SF ZF OF | iz-eax    iz-edx     SONRAKİ')
sap = None
for n in sorted(iz):
    eip_b = iz[n][0]
    if cpu.eip != eip_b:
        print(f'EIP SAPMASI @{n}: motor {hex(cpu.eip)} iz {hex(eip_b)}')
        break
    ham = vm.img_read(cpu.eip, 16)
    insn = next(vm.md.disasm(ham, cpu.eip))
    try:
        devam = vm.calistir(cpu, insn)
    except Exception as exc:
        print(f'İSTİSNA @{n}: {exc} — {insn.mnemonic} {insn.op_str}')
        break
    cpu.insn = n + 1
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    sonraki = iz.get(n + 1)
    eslesti = ''
    if sonraki:
        motor = (cpu.eip, cpu.R['eax'], cpu.R['ebx'], cpu.R['ecx'],
                 cpu.R['edx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'],
                 cpu.R['ebp'])
        iz_sonraki = sonraki
        eslesti = 'OK' if motor == iz_sonraki else 'SAPMA: ' + ','.join(
            ['eip', 'eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp',
             'ebp'][i] for i in range(9) if motor[i] != iz_sonraki[i])
    if 141_100_055 <= n <= 141_100_070 or eslesti.startswith('SAPMA'):
        print(f'{n}  0x{eip_b:08x}  {(insn.mnemonic + " " + insn.op_str)[:26]:26s}'
              f' 0x{cpu.R["eax"]:08x} 0x{cpu.R["edx"]:08x} '
              f'{cpu.cf}  {cpu.sf}  {cpu.zf}  {cpu.of} '
              f'| 0x{iz[n+1][1]:08x} 0x{iz[n+1][4]:08x}  {eslesti}')
    if eslesti.startswith('SAPMA'):
        sap = n
        break
print(f'\nsapma: {sap} · {time.time()-t0:.0f} sn')
