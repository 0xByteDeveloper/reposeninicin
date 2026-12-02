#!/usr/bin/env python3
"""V381-1f: motorun 0x2f70e0 hücresine yaptığı yazmalar + 0x106acdfe civarı iz.
Motor yazması junk kaynaklı 0x10702ecd yazmış olmalı — yazan talimatın boru girdisi ne?"""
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

# mem_write sarmalayıcı — 0x2f70e0 hücresine dokunanları yakala
GERCEK_MW = CPU.mem_write
yazma_log = []
def mw_hook(self, addr, n, v):
    if addr <= 0x2f70e0 < addr + n or 0x2f70e0 <= addr < 0x2f70e0 + n:
        yazma_log.append((self.insn, self.eip, addr, n, v))
    GERCEK_MW(self, addr, n, v)
CPU.mem_write = mw_hook

hedef = kl[M-1 : M+30]
ki = 0
iz_kayit = {}
while insn_say < insn0 + 45_000 and ki < len(hedef):
    ham = img_read(cpu.eip, 16)
    insn = next(md.disasm(ham, cpu.eip))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                break
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    iz_kayit[insn_say] = f'{insn.mnemonic} {insn.op_str}'
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f'üretilen: {ki} kayıt, insn #{insn_say:,}')
print('\nmotorun 0x2f70e0 hücresine yazmaları:')
for (i2, e2, a2, n2, v2) in yazma_log:
    print(f'  #{i2:,} eip={e2:#x} [{a2:#x}] size={n2} val={v2:#x}  talimat: {iz_kayit.get(i2,"?")}')

# gerçek (write log) 0x2f70e0 yazmaları aynı aralıkta
print('\ngerçek write-log 0x2f70e0 yazmaları (insn0 → sapma):')
for w in yo:
    if insn0 <= w[0] < insn_say and int(w[1],16) == 0x2f70e0:
        print(f'  #{w[0]:,} eip={w[4]} val={w[3]}')

# 0x106acdfe talimatı motor izinde işlendi mi?
print('\nmotor izinde 0x106acdfe:')
for i2 in sorted(iz_kayit):
    pass
# iz_kayit eip tutmuyor — tekrar tarama yerine yazma_log'taki eip'lere bak
