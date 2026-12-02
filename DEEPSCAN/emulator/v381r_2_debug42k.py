#!/usr/bin/env python3
"""V381R-debug: kayıt 42,739 sapması (EDX bit-1) — ilk YAZMA-DEĞER sapmasını bul.
Motor tüm yığın yazmalarını üretir; gerçek olay_yazma ile insn-bazlı karşılaştırılır.
İlk değer farkı = sapmanın kök bölgesi (yazmalar EBX kayıtlarından daha sık kısıt).
"""
import sys, json, time, importlib.util

spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
k2 = kl[M - 2]
insn0 = k2[0] + 1
ham0 = img_read(k2[1], 16)
ins0 = next(md.disasm(ham0, k2[1]))
EIP0 = ins0.address + ins0.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]

YOL = "C:\\game\\metin2-mobware-v3.dll"


def api_emule(cpu, eip):
    esp = cpu.R['esp']
    ret = cpu.mem_read(esp, 4, eip)
    if eip == 0x77802b40:
        lpFn = cpu.mem_read(esp + 8, 4, eip)
        b = YOL.encode('utf-16-le') + b'\x00\x00'
        for i, by in enumerate(b):
            cpu.mem[(lpFn + i) & M32] = by
        cpu.R['eax'] = len(YOL)
        cpu.R['esp'] = (esp + 4 + 12) & M32
    elif eip == 0x77a029f0:
        cpu.R['eax'] = 1
        cpu.R['esp'] = (esp + 4) & M32
    elif eip == 0x77a02a60:
        import struct as _s
        nI = cpu.mem_read(esp + 8, 4, eip)
        pv = cpu.mem_read(esp + 12, 4, eip)
        if nI == 1:
            for i, by in enumerate(_s.pack('<III', 0, 0, 1)):   # (0,0,WSF_VISIBLE) — 12 bayt
                cpu.mem[(pv + i) & M32] = by
        cpu.R['eax'] = 1
        cpu.R['esp'] = (esp + 4 + 20) & M32
    else:
        raise ValueError(f'thunk {eip:#x}')
    return ret


cpu = CPU()
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b
for w in yo:
    if sInsn < w[0] < insn0:
        adr, sz, val = int(w[1], 16), w[2], int(w[3], 16)
        for k2b in range(sz):
            cpu.mem[adr + k2b] = (val >> (8 * k2b)) & 0xFF
cpu.mem_write(0x105cd070, 4, 0x77802b40)
cpu.mem_write(0x105cd09c, 4, 0x77a029f0)
cpu.mem_write(0x105cd0a0, 4, 0x77a02a60)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k2[4], k2[2], k2[3]
cpu.R['edi'], cpu.R['esp'] = 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'] = 0, 0
cpu.R['ecx'] = 0xB8
cpu.eip = EIP0
cpu._kl_last = k2[2]

# ---- tüm yığın yazmalarını yakala ----
GERCEK_MW = CPU.mem_write
yazma_iz = []    # (insn+1, eip, addr, n, v)


def mw_hook(self, addr, n, v):
    a = addr & M32
    if 0x2f6000 <= a < 0x2f8000:
        yazma_iz.append((self.insn + 1, self.eip, a, n, v))
    GERCEK_MW(self, addr, n, v)


CPU.mem_write = mw_hook

hedef = kl[M - 1:]
insn_say = insn0
ki = 0
hata = None
REGPATCH = (128066700, 'ebx', 0x8a231d78)
t0 = time.time()
MAKS = insn0 + 1_350_000

while insn_say < MAKS:
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    if insn_say == REGPATCH[0]:
        cpu.R['ebx'] = (cpu.R['ebx'] ^ REGPATCH[2]) & M32
    ham = img_read(cpu.eip, 16)
    if ham is None:
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,}'; break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x}'; break
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None and ki < len(hedef):
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                hata = f'FARK kayıt {ki+1}/{len(hedef)} kl #{hg[0]:,}'; break
            ki += 1
        elif cpu._kl_last is not None:
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,}'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    if cpu.eip == 0x042bb869:
        hata = f'EL-SIKIŞMA @ #{insn_say:,}'; break

print(f'koşu: {ki}/{len(hedef)} kayıt, yazma {len(yazma_iz):,}, {time.time()-t0:.0f} sn, dur: {hata}')

# ---- yazma-değer karşılaştırması ----
gercek = {}   # insn -> [(addr, size, value)]
for w in yo:
    gercek.setdefault(w[0], []).append((int(w[1], 16), w[2], int(w[3], 16)))
motor = {}
for (i, e, a, n, v) in yazma_iz:
    motor.setdefault(i, []).append((a, n, v))

ilk_fark = None
son_ok = None
for i in sorted(motor):
    if i < insn0:
        continue
    gm = gercek.get(i)
    mm = motor[i]
    if gm is None:
        continue    # gerçek log kapsam dışı olabilir (cap) — sonra kontrol
    if sorted(gm) != sorted(mm):
        if ilk_fark is None:
            ilk_fark = (i, gm, mm)
        break
    son_ok = i

print(f'\nson birebir yazma: #{son_ok:,}')
if ilk_fark:
    i, gm, mm = ilk_fark
    print(f'İLK YAZMA-DEĞER SAPMASI: #{i:,}')
    print(f'  gerçek: {[(hex(a), s, hex(v)) for (a, s, v) in gm]}')
    print(f'  motor : {[(hex(a), s, hex(v)) for (a, s, v) in mm]}')
    # o insn'deki motor yazmaları (eip'lerle)
    print(f'  motor yazma izi o insnde: {[(hex(e2), hex(a2), n2, hex(v2)) for (i2, e2, a2, n2, v2) in yazma_iz if i2 == i]}')
    # öncesindeki 20 yazma
    idx = next(j for j, y in enumerate(yazma_iz) if y[0] == i)
    print('\n  öncesindeki son 20 yazma (motor):')
    for (i2, e2, a2, n2, v2) in yazma_iz[max(0, idx - 20):idx + 1]:
        g2 = gercek.get(i2)
        esles = '✓' if g2 and sorted(g2) == sorted([(a2, n2, v2)]) else ('?' if not g2 else '✗FARK')
        print(f'    #{i2:,} eip={e2:#x} [{a2:#x}] n={n2} v={v2:#x} {esles}')
else:
    print('yazma-değer sapması YOK — tüm kapsamda birebir!')
    # keylog FARK noktası yazma kapsamı dışında mı?
    print(f'gerçek yazma logu son insn: #{yo[-1][0]:,}; motor son: #{max(motor):,}')

json.dump({'eslesen': ki, 'hata': hata, 'ilk_yazma_fark': ilk_fark, 'son_ok': son_ok},
          open(f'{WORK}/v380/v381r_debug_sonuc.json', 'w'), indent=1)
