#!/usr/bin/env python3
"""V381R-8: f() üretim zinciri — ilk karakter yazması öncesi odaklı iz.
İlk denemenin iddiası: char = rol1([edi] ^ bl) — EDI bayt akışı + bl anahtar akışı.
Bu turda üretim NOKTASINDA (kayıt doğrulaması + iz) sağlanır."""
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
        raise ValueError
    return ret


cpu = CPU()
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b
for w in yo:
    if sInsn < w[0] < insn0:
        adr, sz, val = int(w[1], 16), w[2], int(w[3], 16)
        for j in range(sz):
            cpu.mem[adr + j] = (val >> (8 * j)) & 0xFF
cpu.mem_write(0x105cd070, 4, 0x77802b40)
cpu.mem_write(0x105cd09c, 4, 0x77a029f0)
cpu.mem_write(0x105cd0a0, 4, 0x77a02a60)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k2[4], k2[2], k2[3]
cpu.R['edi'], cpu.R['esp'] = 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = 0, 0, 0xB8
cpu.tsc_tohum = {128059696: 0x1e8834c7}
cpu.eip = EIP0
cpu._kl_last = k2[2]

GERCEK_MW = CPU.mem_write
GERCEK_MR = CPU.mem_read
karakterler = []


def mw_hook(self, addr, n, v):
    if self.eip == 0x10789d5a and n == 2:
        karakterler.append((self.insn + 1, addr, v))
    GERCEK_MW(self, addr, n, v)


CPU.mem_write = mw_hook

hedef = kl[M - 1:]
insn_say = insn0
ki = 0
iz = []
IZ1 = 126_803_745   # önceki koşudan: ilk karakter yazma talimatı (eip 0x10789d5a)
PENCERE = 90
iz_aktif = True
bitis = None

while insn_say < insn0 + 400_000:
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    ham = img_read(cpu.eip, 16)
    if ham is None:
        break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        break
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None and ki < len(hedef):
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                break
            ki += 1
        else:
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    if iz_aktif and insn_say >= IZ1 - PENCERE:
        r = cpu.R
        iz.append((insn_say, cpu.eip, f'{insn.mnemonic} {insn.op_str}',
                   r['eax'], r['ebx'], r['ecx'], r['edx'], r['esi'], r['edi'], r['ebp']))
    try:
        devam = calistir(cpu, insn)
    except ValueError:
        break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    if iz_aktif and insn_say > IZ1 + 2:
        bitis = karakterler[0]
        break

print(f'ilk karakter yazması: insn #{bitis[0]:,} [{bitis[1]:#x}] v={bitis[2]:#x} ({chr(bitis[2])!r})')
print(f'kayıt sayısı o ana dek: {ki}')
print(f'\n=== #{bitis[0]-PENCERE:,} → #{bitis[0]:,} iz (karakter {chr(bitis[2])!r} üretimi) ===')
print(f"{'#':>12} {'EIP':>10}  {'TALİMAT':<30} {'EAX':>10} {'EBX':>10} {'ECX':>10} {'EDX':>10} {'ESI':>10} {'EDI':>10}")
for (s, e, t, eax, ebx, ecx, edx, esi, edi, ebp) in iz:
    isaret = ''
    if e == 0x10789d5a:
        isaret = f'  <== KARAKTER YAZMA ({chr(bitis[2])!r})'
    elif t.startswith('movzx') and '[edi]' in t:
        isaret = '  <== [edi] BAYT OKUMA'
    print(f'{s:>12,} {e:#10x}  {t:<30} {eax:#10x} {ebx:#10x} {ecx:#10x} {edx:#10x} {esi:#10x} {edi:#10x}{isaret}')
