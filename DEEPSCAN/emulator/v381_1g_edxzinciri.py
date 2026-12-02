#!/usr/bin/env python3
"""V381-1g: yazma-29 talimatına (0x106acdfe mov [ebp],edx) kadarki EDX zinciri —
junk kaynağı hangi register? kl[M+25] yazarından izle."""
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
cpu = CPU()
for i, b in enumerate(snap):
    if b: cpu.mem[0x2f6000+i] = b
for w in yo:
    if sInsn < w[0] < insn0:
        adr, sz, val = int(w[1],16), w[2], int(w[3],16)
        for k2 in range(sz): cpu.mem[adr+k2] = (val >> (8*k2)) & 0xFF

cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = kOnce2[4], kOnce2[2], kOnce2[3], 0x10b86628, 0x2f705c
cpu.R['eax'] = cpu.R['ecx'] = cpu.R['edx'] = 0
cpu.eip = EIP0
cpu._kl_last = kOnce2[2]
insn_say = insn0

# sessiz koşu: kl[M+25] yazar insn#'ine kadar
hedef25 = kl[M+25][0]
while insn_say <= hedef25:
    ham = img_read(cpu.eip, 16)
    insn = next(md.disasm(ham, cpu.eip))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f'kl[M+25] yazar sonrası: insn #{insn_say:,}, EIP {cpu.eip:#x}, EBX={cpu.R["ebx"]:#x}')
print(f'kl[M+25]={kl[M+25]}, kl[M+26]={kl[M+26]}')

# ayrıntılı iz: kl[M+25] yazarından yazmaya (0x106acdfe) kadar
print(f'\n--- iz #{insn_say:,} → 0x106acdfe ---')
while insn_say < insn0 + 45_000:
    ham = img_read(cpu.eip, 16)
    insn = next(md.disasm(ham, cpu.eip))
    marker = ' ← YAZMA-29 (mov [ebp],edx)' if insn.address == 0x106acdfe else ''
    print(f'#{insn_say:,} {insn.address:#x}: {insn.mnemonic} {insn.op_str}   [eax={cpu.R["eax"]:#010x} ecx={cpu.R["ecx"]:#010x} edx={cpu.R["edx"]:#010x} ebx={cpu.R["ebx"]:#010x}]{marker}')
    if insn.address == 0x106acdfe:
        print(f'\n  motor EDX = {cpu.R["edx"]:#x} (gerçek 0x10702ec6, fark {cpu.R["edx"]^0x10702ec6:#x})')
        break
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
