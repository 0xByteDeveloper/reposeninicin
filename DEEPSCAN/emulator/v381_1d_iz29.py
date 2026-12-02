#!/usr/bin/env python3
"""V381-1d: kayıt-29 sapması — kl[M+26] yazarı (0x106ace45) → kl[M+27] yazarı
(0x10605e15) arası iz: AL/BL/CL junk kaynağı. Motor 0x10702ecd üretti, gerçek 0x10702ec6."""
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

# kl[M+26] yazarına kadar sessiz koş (28 kayıt birebir doğrulandı)
hedef_yazar_insn = kl[M+26][0]   # 0x106ace45 yazarının insn# (kayıt-28)
while insn_say <= hedef_yazar_insn:
    ham = img_read(cpu.eip, 16)
    insn = next(md.disasm(ham, cpu.eip))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            cpu.yazar_log.append((cpu._kl_prev[0], cpu._kl_prev[1], ebx_simdi, cpu.R['esi'], cpu.R['ebp']))
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f'kayıt-28 sonrası: {len(cpu.yazar_log)} kayıt, insn #{insn_say:,}, EIP {cpu.eip:#x}')
print(f'motor kayıt-28: {cpu.yazar_log[-1]}')
print(f'keylog kayıt-28: {kl[M+26]}')

# şimdi kayıt-29 yazarına (0x10605e15) kadar AYRINTILI iz
hedef29 = kl[M+27][0]
print(f'\n--- iz #{insn_say:,} → yazar 0x10605e15 (#{hedef29:,}) ---')
adim = 0
while insn_say <= hedef29:
    ham = img_read(cpu.eip, 16)
    insn = next(md.disasm(ham, cpu.eip))
    marker = ' ← YAZAR-29' if insn.address == 0x10605e15 else ''
    print(f'#{insn_say:,} {insn.address:#x}: {insn.mnemonic} {insn.op_str}   [eax={cpu.R["eax"]:#010x} ecx={cpu.R["ecx"]:#010x} edx={cpu.R["edx"]:#010x} ebx={cpu.R["ebx"]:#010x}]{marker}')
    if insn.address == 0x10605e15:
        print(f'\n  yazar ÖNCESİ: EBX={cpu.R["ebx"]:#x} AL={cpu.R["eax"]&0xFF:#x} BL={cpu.R["ebx"]&0xFF:#x} CL={cpu.R["ecx"]&0xFF:#x} EDX={cpu.R["edx"]:#x}')
        print(f'  keylog hedef yeniEBX = {kl[M+27][2]:#x}')
        print(f'  motor şu anki EBX    = {cpu.R["ebx"]:#x}')
        break
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    adim += 1
    if adim > 40: print('... 40 adım sınırı'); break
