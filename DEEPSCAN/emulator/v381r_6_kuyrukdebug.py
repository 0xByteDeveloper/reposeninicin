#!/usr/bin/env python3
"""V381R-6: kuyruk bölgesi (#128,058,031+) yazma karşılaştırması — v378b loguyla.
Motor (v378b modu) tüm yığın yazmalarını üretir; v378b_olay_yazma ile insn-bazlı
karşılaştırma → ilk sapma = hash döngüsünün erken çıkış kökeni.
Ayrıca: 0x10bca97f döngü kafasında okunan [edi]/[edi+4] = (ptr,len) değerleri."""
import sys, json, time, importlib.util

spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
klb = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
yb = json.load(open(f'{WORK}/v378/v378b_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
k2 = kl[M - 2]
insn0 = k2[0] + 1
ins0 = next(md.disasm(img_read(k2[1], 16), k2[1]))
EIP0 = ins0.address + ins0.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]
YOL = "C:\\game\\metin2-mobware-v3.dll"


def api_emule(cpu, eip):
    import struct as _s
    esp = cpu.R['esp']
    ret = cpu.mem_read(esp, 4, eip)
    if eip == 0x77802b40:
        lpFn = cpu.mem_read(esp + 8, 4, eip)
        for i, by in enumerate(YOL.encode('utf-16-le') + b'\x00\x00'):
            cpu.mem[(lpFn + i) & M32] = by
        cpu.R['eax'] = len(YOL); cpu.R['esp'] = (esp + 4 + 12) & M32
    elif eip == 0x77a029f0:
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4) & M32
    elif eip == 0x77a02a60:
        nI = cpu.mem_read(esp + 8, 4, eip); pv = cpu.mem_read(esp + 12, 4, eip)
        if nI == 1:
            for i, by in enumerate(_s.pack('<III', 0, 0, 1)):
                cpu.mem[(pv + i) & M32] = by
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4 + 20) & M32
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
cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = 0, 0, 0xB8
cpu.tsc_tohum = {128059696: 0x1e8834c7}   # gerçek rdtsc anlık görüntüsü (v378b log kanıtı)
cpu.eip = EIP0
cpu._kl_last = k2[2]

GERCEK_MW = CPU.mem_write
yazma_iz = []


def mw_hook(self, addr, n, v):
    a = addr & M32
    if 0x2f6000 <= a < 0x2f8000:
        yazma_iz.append((self.insn + 1, self.eip, a, n, v))
    GERCEK_MW(self, addr, n, v)


CPU.mem_write = mw_hook

hedef_a = kl[M - 1:]
i0b = next(i for i, k in enumerate(klb) if k[0] == 128058017)
hedef_b = klb[i0b:]
REGPATCH = (128066700, 'ebx', 0x8a231d78)

insn_say = insn0
ki = 0
kb = 0
gecis = False
hata = None
MAKS = insn0 + 1_350_000
dongu_kafa = []     # (insn, [edi], [edi+4]) — 0x10bca97f çalışmaları

while insn_say < MAKS:
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    ham = img_read(cpu.eip, 16)
    if ham is None:
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,}'; break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x}'; break
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            if not gecis:
                hg = hedef_a[ki]
                if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                    if (hg[0] == 128058017
                            and (ebx_simdi, cpu.R['esi'], cpu.R['ebp']) == (0x2660c008, 0x10615f1e, 0x105af12a)):
                        gecis = True; kb = 1
                    else:
                        hata = f'FARK a {ki+1}'; break
                else:
                    ki += 1
            else:
                if kb < len(hedef_b):
                    hg = hedef_b[kb]
                    ok = (hg[2], hg[3], hg[4]) == (ebx_simdi, cpu.R['esi'], cpu.R['ebp'])
                    junk = (hg[0] == 128066700 and hg[2] == ebx_simdi and hg[4] == cpu.R['ebp'])
                    if not ok and not junk:
                        hata = f'FARK b {kb+1} kl #{hg[0]:,}'; break
                    kb += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    if insn_say == REGPATCH[0]:
        cpu.R['ebx'] = (cpu.R['ebx'] ^ REGPATCH[2]) & M32
    if cpu.eip == 0x10bca97f:
        edi = cpu.R['edi']
        try:
            p = cpu.mem_read(edi, 4, cpu.eip)
            l = cpu.mem_read(edi + 4, 4, cpu.eip)
        except Exception:
            p = l = -1
        dongu_kafa.append((insn_say, edi, p, l))
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,}'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    if cpu.eip == 0x042bb869:
        break

print(f'koşu: a={ki} b={kb} hata={hata} insn #{insn_say:,}')
print(f'döngü kafası (0x10bca97f) {len(dongu_kafa)} kez:')
for (i, edi, p, l) in dongu_kafa[:12]:
    print(f'  #{i:,} edi={edi:#x} [edi]={p:#x} [edi+4]={l:#x}')

# ---- yazma karşılaştırması: v378b logu ----
gercek = {}
for w in yb:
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
        continue
    if sorted(gm) != sorted(mm):
        if ilk_fark is None:
            ilk_fark = (i, gm, mm)
        break
    son_ok = i

print(f'\nson birebir yazma: #{son_ok:,} (log kapsamı: #{yb[-1][0]:,})')
if ilk_fark:
    i, gm, mm = ilk_fark
    print(f'İLK YAZMA SAPMASI: #{i:,}')
    print(f'  gerçek: {[(hex(a), s, hex(v)) for (a, s, v) in gm]}')
    print(f'  motor : {[(hex(a), s, hex(v)) for (a, s, v) in mm]}')
    idx = next(j for j, y in enumerate(yazma_iz) if y[0] == i)
    print('  öncesi 12 yazma (motor):')
    for (i2, e2, a2, n2, v2) in yazma_iz[max(0, idx - 12):idx + 1]:
        g2 = gercek.get(i2)
        esles = '✓' if g2 and sorted(g2) == sorted([(a2, n2, v2)]) else ('?' if not g2 else '✗FARK')
        print(f'    #{i2:,} eip={e2:#x} [{a2:#x}] n={n2} v={v2:#x} {esles}')
else:
    print('yazma sapması YOK — kuyruk dahil tüm kapsam birebir!')
