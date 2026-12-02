#!/usr/bin/env python3
"""V381-1p: KÖR PENCERE TAM KOŞUSU — motor insn0'dan #128,058,017'ye (kl sonu)
kadar koşar: sabit faz (95 çevrim) + geçiş fazı (DLL yolu) + faz sonları.
kl'nin TÜM 42,739 kaydıyla doğrulama + üretilen stringler."""
import sys, json, importlib.util, time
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

MAKS_INSN = 128_058_100 - insn0    # kl son kaydına kadar
MAKS_KAYIT = len(kl) - (M - 1)     # kl[M-1:] tümü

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

GERCEK_MW = CPU.mem_write
karakterler = []
def mw_hook(self, addr, n, v):
    if self.eip == 0x10789d5a and n == 2:
        karakterler.append((self.insn + 1, addr, v))
    GERCEK_MW(self, addr, n, v)
CPU.mem_write = mw_hook

hedef = kl[M-1:]
ki = 0
t0 = time.time()
hata = None
while insn_say < insn0 + MAKS_INSN and ki < len(hedef):
    ham = img_read(cpu.eip, 16)
    if ham is None: hata = f'EŞLENMEMİŞ kod {cpu.eip:#x} @ #{insn_say:,} (kayıt {ki+1}/{len(hedef)})'; break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration: hata = f'disasm {cpu.eip:#x} @ #{insn_say:,} (kayıt {ki+1})'; break
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                hata = f'FARK kayıt {ki+1}/{len(hedef)}: keylog #{hg[0]:,} EBX={hg[2]:#x} ESI={hg[3]:#x} EBP={hg[4]:#x} vs motor EBX={ebx_simdi:#x} ESI={cpu.R["esi"]:#x} EBP={cpu.R["ebp"]:#x} @#{cpu._kl_prev[0]:,}'
                break
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex: hata = f'{ex} @ #{insn_say:,} (kayıt {ki+1})'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

dt = time.time() - t0
print(f'SONUÇ: {ki}/{len(hedef)} kayıt birebir ({dt:.0f} sn, insn #{insn_say:,})')
if hata: print(f'DURDU: {hata}')

s = ''.join(chr(v) if 32 <= v < 127 else f'\\x{v:02x}' for (_, _, v) in karakterler)
print(f'\nmotor stringleri ({len(karakterler)} karakter @0x10789d5a):')
print(repr(s[:2000]))

json.dump({'eslesen': ki, 'toplam': len(hedef), 'hata': hata, 'karakterler': karakterler,
           'son_yazmaclar': {k: cpu.R[k] for k in ('ebp','ebx','esi','edi','esp','eax','ecx','edx')},
           'son_eip': cpu.eip},
          open('/home/z/my-project/work/v380/v381_1p_tamkor.json','w'))
