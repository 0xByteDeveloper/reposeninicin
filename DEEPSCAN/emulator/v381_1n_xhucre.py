#!/usr/bin/env python3
"""V381-1n: X hücresi tespiti ([X]=0x2f71f0 tampon ptr) + X+4'e karakter yazan talimatın boru izi."""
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

def kos(iz_aktif=False):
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
    return cpu

GERCEK_MW = CPU.mem_write
tum_yazma = []
def mw_hook(self, addr, n, v):
    if 0x2f7000 <= addr < 0x2f8000:
        tum_yazma.append((self.insn + 1, self.eip, addr, n, v))
    GERCEK_MW(self, addr, n, v)
CPU.mem_write = mw_hook

cpu = kos()
MAKS_KAYIT = 1096 * 2 + 2
hedef = kl[M-1 : M-1 + MAKS_KAYIT]
ki = 0
karakter_insn = None
while insn_say if False else insn_say_dummy if False else True:
    break
insn_say = insn0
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
    if insn.address == 0x10789d5a and karakter_insn is None:
        karakter_insn = insn_say
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    if karakter_insn and insn_say > karakter_insn + 5:
        break

print(f'karakter yazma: #{karakter_insn:,}, toplam yığın yazması: {len(tum_yazma)}')
# X: karakter yazmasından hemen önce [ebp]'de 0x2f71f0 olan hücre — 0x2f71f0 değerini yazan son yazma
aday = [(i2, e2, a2, n2, v2) for (i2, e2, a2, n2, v2) in tum_yazma if v2 == 0x2f71f0 and i2 < karakter_insn]
print(f'\n0x2f71f0 değerini yazan son 3 yazma: {[(hex(e2), hex(a2)) for (_, e2, a2, _, _) in aday[-3:]]}')
if aday:
    X = aday[-1][2]
    print(f'X = {X:#x} → karakter hücresi X+4 = {X+4:#x}')
    # X+4'e yazan yazmalar (karakter üretimi)
    k_yazma = [(i2, e2, a2, n2, v2) for (i2, e2, a2, n2, v2) in tum_yazma
               if a2 <= X + 4 < a2 + n2 and i2 < karakter_insn]
    print(f'X+4 hücresine yazmalar:')
    for (i2, e2, a2, n2, v2) in k_yazma:
        print(f'  #{i2:,} eip={e2:#x} [{a2:#x}] size={n2} val={v2:#x}')
    if k_yazma:
        i_uretim = k_yazma[-1][0]
        e_uretim = k_yazma[-1][1]
        # üretim talimatının borusu: disasm
        print(f'\n=== KARAKTER ÜRETİM TALİMATI {e_uretim:#x} (#{i_uretim:,}) ===')
        ham3 = img_read(e_uretim - 40, 88)
        for ins3 in md.disasm(ham3, e_uretim - 40):
            mark = '  ← ÜRETİM' if ins3.address == e_uretim else ''
            print(f'{ins3.address:#x}: {ins3.mnemonic} {ins3.op_str}{mark}')
        # değer: v2 (0xfffc0020 tarzı) → char = v2 & 0xFFFF
        print(f'  yazılan değer: {k_yazma[-1][4]:#x} → char = {k_yazma[-1][4] & 0xFFFF:#x}')
