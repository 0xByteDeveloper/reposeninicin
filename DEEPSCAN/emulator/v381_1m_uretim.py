#!/usr/bin/env python3
"""V381-1m: karakter ÜRETİM yazması — [0x2f71ee] (VEYA benzeri ara hücreye) 0x20 yazan
talimat + boru. Motor koşusunda 0x2f7100-0x2f71f0 arası TÜM word yazmalar loglanır,
ilk karakter çevrimindeki zincir çıkarılır."""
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
cpu.R['eax'], cpu.R['edx'] = 0, 0
cpu.R['ecx'] = 0xB8
cpu.eip = EIP0
cpu._kl_last = kOnce2[2]
insn_say = insn0

# yazma hook: 0x2f71e0-0x2f71f0 hücrelerine word/dword yazmalar
GERCEK_MW = CPU.mem_write
hucre_yazma = []   # (insn, eip, addr, n, val)
def mw_hook(self, addr, n, v):
    if 0x2f71d0 <= addr < 0x2f71f0:
        hucre_yazma.append((self.insn + 1, self.eip, addr, n, v))
    GERCEK_MW(self, addr, n, v)
CPU.mem_write = mw_hook

MAKS_KAYIT = 1096 * 2 + 2
hedef = kl[M-1 : M-1 + MAKS_KAYIT]
ki = 0
karakter_insn = None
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
    if karakter_insn and insn_say > karakter_insn + 10:
        break

print(f'karakter yazma: #{karakter_insn:,}')
print(f'\n0x2f71d0-0x2f71f0 hücre yazmaları (ilk karakter çevrimi):')
for (i2, e2, a2, n2, v2) in hucre_yazma:
    print(f'  #{i2:,} eip={e2:#x} [{a2:#x}] size={n2} val={v2:#x}')

# 0x20 değerini 0x2f71ee'ye yazan (VEYA 0x2f71e* hücrelerine 0x20 yazan) talimatın boru izi:
hedef_yazma = [(i2, e2, a2, n2, v2) for (i2, e2, a2, n2, v2) in hucre_yazma if v2 & 0xFFFF == 0x20 and n2 <= 2]
print(f'\n0x20 yazan word yazmaları: {[(hex(e2), hex(a2)) for (_, e2, a2, _, _) in hedef_yazma]}')
if hedef_yazma:
    i20 = hedef_yazma[0][0]
    print(f'\n=== #{i20:,} öncesi 40 talimat izi (0x20 üretim boru) ===')
    # tekrar koş yerine: izi yeniden toplayalım — hızlı: aynı koşu penceresi (bu script) yeniden
    # pratik: bu koşuda iz penceresi tutmadık; ikinci geçiş gerekli → basit çözüm: yazı talimatının
    # disasm'ını göster + değer zinciri elle takip edilir
    e20 = hedef_yazma[0][1]
    ham3 = img_read(e20 - 48, 96)
    print(f'--- disasm {e20-48:#x} civarı ---')
    for ins3 in md.disasm(ham3, e20 - 48):
        mark = '  ← 0x20 YAZAN' if ins3.address == e20 else ''
        print(f'{ins3.address:#x}: {ins3.mnemonic} {ins3.op_str}{mark}')
