#!/usr/bin/env python3
"""V381-1l: K üretim zinciri — karakter yazması (0x10789d5a) öncesi 80 talimat izi.
K = enc_low ^ char bir registerde; hangi talimat zinciri K'yi üretiyor?"""
import sys, json, importlib.util
spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'
kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])
M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
kOnce2 = kl[M-2]
insn0 = kOnce2[0] + 1
ham0 = img_read(kOnce2[1], 16); ins0 = next(md.disasm(ham0, kOnce2[1]))
EIP0 = ins0.address + ins0.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin','rb').read()[sOfs:sOfs+sSz]

# disasm 0x10789d40-0x10789d70
print('=== 0x10789d40+ disasm ===')
ham = img_read(0x10789d40, 64)
for insn in md.disasm(ham, 0x10789d40):
    print(f'{insn.address:#x}: {insn.mnemonic} {insn.op_str}')

cpu = CPU()
for i, b in enumerate(snap):
    if b: cpu.mem[0x2f6000+i] = b
for w in yo:
    if sInsn < w[0] < insn0:
        adr, sz, val = int(w[1],16), w[2], int(w[3],16)
        for k2 in range(sz): cpu.mem[adr+k2] = (val >> (8*k2)) & 0xFF
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = kOnce2[4], kOnce2[2], kOnce2[3], 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'] = 0, 0
cpu.R['ecx'] = 0xB8
cpu.eip = EIP0
cpu._kl_last = kOnce2[2]
insn_say = insn0

MAKS_KAYIT = 1096 * 2 + 2
hedef = kl[M-1 : M-1 + MAKS_KAYIT]
ki = 0
iz_pencere = []   # son 100 talimat (ring)
karakter_yazma_insn = None
while insn_say < insn0 + 80_000 and ki < len(hedef):
    ham2 = img_read(cpu.eip, 16)
    if ham2 is None: break
    insn = next(md.disasm(ham2, cpu.eip))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                break
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    if insn.address == 0x10789d5a:
        karakter_yazma_insn = insn_say
        # yazma öncesi 80 talimatı dök
        print(f'\n=== KARAKTER YAZMASI #{insn_say:,} @0x10789d5a — önceki 80 talimat ===')
        for (i2, e2, s2, regs) in iz_pencere[-80:]:
            print(f'#{i2:,} {e2:#x}: {s2}   [eax={regs[0]:#010x} ecx={regs[1]:#010x} edx={regs[2]:#010x} ebx={regs[3]:#010x} esi={regs[4]:#010x} edi={regs[5]:#010x}]')
        print(f'#{insn_say:,} {insn.address:#x}: {insn.mnemonic} {insn.op_str}   [eax={cpu.R["eax"]:#010x} ecx={cpu.R["ecx"]:#010x} edx={cpu.R["edx"]:#010x} ebx={cpu.R["ebx"]:#010x} esi={cpu.R["esi"]:#010x} edi={cpu.R["edi"]:#010x}]')
        print(f'\nchar={int.from_bytes(bytes(cpu.mem.get(cpu.R["edi"]+i-2, 0) for i in range(2)), "little") if False else ""}')
        break
    iz_pencere.append((insn_say, cpu.eip, f'{insn.mnemonic} {insn.op_str}',
                       (cpu.R['eax'], cpu.R['ecx'], cpu.R['edx'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'])))
    if len(iz_pencere) > 120: iz_pencere.pop(0)
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
