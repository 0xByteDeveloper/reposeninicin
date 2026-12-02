#!/usr/bin/env python3
"""V381-1i: f() ÇIKARIMI — sabit faz çevriminde karakter çözüm zinciri.
Motor koşusunda:
  1) şifreli kaynak okumaları (0x10ba4c69+ bölgesi, [edi] akışı)
  2) karakter WORD yazmaları (yığına ilerleyen hücreler)
  3) aradaki talimat zinciri (şifreli→düz yazma) → f() formülü
"""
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

CEV_SAYI = 2
MAKS_KAYIT = 1096 * CEV_SAYI + 2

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

# yazma hook
GERCEK_MW = CPU.mem_write
yazma_iz = []   # (insn(çalışan), eip, addr, n, val)
def mw_hook(self, addr, n, v):
    yazma_iz.append((self.insn + 1, self.eip, addr, n, v))
    GERCEK_MW(self, addr, n, v)
CPU.mem_write = mw_hook

hedef = kl[M-1 : M-1 + MAKS_KAYIT]
ki = 0
while insn_say < insn0 + 40_000 * CEV_SAYI and ki < len(hedef):
    ham = img_read(cpu.eip, 16)
    if ham is None: break
    insn = next(md.disasm(ham, cpu.eip))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                print(f'FARK kayıt {ki+1}'); break
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f'{ki}/{len(hedef)} kayıt birebir')

# ---- 1) şifreli kaynak okumaları ----
print('\n=== ŞİFRELİ KAYNAK OKUMALARI (0x10ba4c60-0x10ba4e60) ===')
sifreli = [(i, a, v, e) for (i, a, v, e) in cpu.okuma_log if 0x10ba4c60 <= a < 0x10ba4e60]
for (i, a, v, e) in sifreli[:30]:
    print(f'  #{i:,} [{a:#x}] = {v:#x} @eip {e:#x}')

# ---- 2) karakter yazmaları (yığın WORD, 0x2f7100+) ----
print('\n=== YIĞIN WORD YAZMALARI (karakter üretimi — dword yazmalarda value < 0x10000 olanlar) ===')
for (i, e, a, n, v) in yazma_iz:
    if 0x2f7100 <= a < 0x2f7800 and n == 2:
        print(f'  #{i:,} eip={e:#x} [{a:#x}] size=2 val={v:#x} ({chr(v) if 32 <= v < 127 else "?"})')

# write log karşılaştırması: gerçek yazmalar aynı aralıkta
print('\n=== GERÇEK WRITE-LOG WORD YAZMALARI (aynı insn aralığı) ===')
for w in yo:
    if insn0 <= w[0] < insn_say and w[2] == 2 and 0x2f7100 <= int(w[1],16) < 0x2f7800:
        print(f'  #{w[0]:,} [{w[1]}] val={w[3]} eip={w[4]}')

# ---- 3) kaynak→karakter zinciri: ilk şifreli okumadan ilk karakter yazmasına talimat izi ----
if sifreli:
    ilk_okuma_insn = sifreli[0][0]
    ilk_yazma = next(((i, e, a, n, v) for (i, e, a, n, v) in yazma_iz
                      if 0x2f7100 <= a < 0x2f7800 and n == 2 and i >= ilk_okuma_insn), None)
    if ilk_yazma:
        print(f'\n=== ZİNCİR: şifreli okuma #{ilk_okuma_insn:,} → karakter yazma #{ilk_yazma[0]:,} ===')
        print(f'(talimat izi {ilk_yazma[0]-ilk_okuma_insn} insn — iz dökümü motor tekrar koşusunda)')

json.dump({'okuma_sifreli': sifreli[:50], 'karakter_yazma': [(i, e, a, n, v) for (i, e, a, n, v) in yazma_iz if 0x2f7100 <= a < 0x2f7800 and n == 2][:50]},
          open('/home/z/my-project/work/v380/v381_1i_zincir.json','w'))
