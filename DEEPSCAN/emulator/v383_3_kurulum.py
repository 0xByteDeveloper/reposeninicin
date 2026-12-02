#!/usr/bin/env python3
"""V383-3: KURULUM fazı iz-iterasyonu — kl[0]+1 (#123,200,026) → kl[1025].
Yöntem: v378i İMGDUP (#123,200,025 anı retard0+1 gerçek baytları) img_read
sarmalayıcısı + kl[0] IV (EBX/ESI/EBP kayıttan; EAX/ECX/EDX/EDI/ESP parametrik)
+ dinamik okuma-tohumu (olay_okuma kurulum bölgesi) + hedef kl[1:1026].
"""
import sys, json, time, importlib.util, argparse, re

spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'

# ---- İMGDUP-tohumlu img_read (kurulum anı retard baytları) ----
DUMP = open(f'{WORK}/v378/v378i_imgdump_123200025.bin', 'rb').read()
DUMP_BASE = 0x10000000 + 0x154000
ORIJ_IMG = img_read


def img_read_kur(adres, n):
    if DUMP_BASE <= adres < DUMP_BASE + len(DUMP):
        d = adres - DUMP_BASE
        if 0 <= d and d + n <= len(DUMP):
            return DUMP[d:d + n]
    return ORIJ_IMG(adres, n)


m.img_read = img_read_kur

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
oc = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))
GERCEK_OKUMA = {}
for r in oc:
    GERCEK_OKUMA.setdefault((r[0], int(r[1], 16)), int(r[2], 16))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

ap = argparse.ArgumentParser()
ap.add_argument('--eax', default='0')
ap.add_argument('--ecx', default='0')
ap.add_argument('--edx', default='0')
ap.add_argument('--edi', default='0x10b86628')
ap.add_argument('--esp', default='0x2f7b58')
ap.add_argument('--n', type=int, default=120)
ap.add_argument('--hedef', type=int, default=60, help='kaç kl kaydına bakılsın')
A = ap.parse_args()

k0 = kl[0]
insn0 = k0[0] + 1
ins0 = next(md.disasm(img_read_kur(k0[1], 16), k0[1]))
EIP0 = ins0.address + ins0.size
print(f"KURULUM insn0 #{insn0:,} — kl[0] yazar {k0[1]:#x} "
      f"`{ins0.mnemonic} {ins0.op_str}` → EIP0={EIP0:#x}")
print(f"  kl[0] IV: EBX={k0[2]:#x} ESI={k0[3]:#x} EBP={k0[4]:#x}")
print(f"  deneme: EAX={int(A.eax,0):#x} ECX={int(A.ecx,0):#x} EDX={int(A.edx,0):#x} "
      f"EDI={int(A.edi,0):#x} ESP={int(A.esp,0):#x}")
hedef = kl[1:1 + A.hedef]
print(f"hedef: {len(hedef)} kayıt (kl[1] #{hedef[0][0]:,} yazar {hedef[0][1]:#x})")

# ---- bellek: snapshot #123M (stack) ----
sInsn, sOfs, sSz = snap_idx[0]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]

# ---- dinamik okuma-tohumu kancası ----
GERCEK_MR = CPU.mem_read
OKUMA_IZ = []


def mr_tohumlu(self, addr, n, eip):
    a = addr & M32
    if n == 4 and 0x2f6000 <= a < 0x2f8000:
        v = GERCEK_OKUMA.get((self.insn, a))
        if v is not None:
            OKUMA_IZ.append((self.insn, a, v, True))
            return v
        v2 = GERCEK_MR(self, addr, n, eip)
        OKUMA_IZ.append((self.insn, a, v2, False))
        return v2
    return GERCEK_MR(self, addr, n, eip)


CPU.mem_read = mr_tohumlu

cpu = CPU()
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k0[4], k0[2], k0[3]
cpu.R['eax'] = int(A.eax, 0)
cpu.R['ecx'] = int(A.ecx, 0)
cpu.R['edx'] = int(A.edx, 0)
cpu.R['edi'] = int(A.edi, 0)
cpu.R['esp'] = int(A.esp, 0)
cpu.eip = EIP0
cpu._kl_last = k0[2]
cpu.insn = insn0 - 1

insn_say = insn0
ki = 0
hata = None
IZ = []
t0 = time.time()
while insn_say < insn0 + A.n and ki < len(hedef):
    ham = img_read_kur(cpu.eip, 16)
    if ham is None:
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,} (+{insn_say-insn0})'
        break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x}'
        break
    R = cpu.R
    IZ.append(f'  #{insn_say:,} (+{insn_say-insn0:>4}) {cpu.eip:08x}: {insn.mnemonic} {insn.op_str}'
              f'  | EAX={R["eax"]:08x} ECX={R["ecx"]:08x} EDX={R["edx"]:08x} EBX={R["ebx"]:08x}'
              f' ESI={R["esi"]:08x} EDI={R["edi"]:08x} EBP={R["ebp"]:08x} ESP={R["esp"]:08x}')
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if ki < len(hedef):
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                hata = (f'FARK kayıt {ki+1}/{len(hedef)}: kl #{hg[0]:,} '
                        f'EBX={hg[2]:#x}/{ebx_simdi:#x} ESI={hg[3]:#x}/{cpu.R["esi"]:#x} '
                        f'EBP={hg[4]:#x}/{cpu.R["ebp"]:#x} @#{insn_say:,}')
                break
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu.insn = insn_say
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,} (+{insn_say-insn0}) eip {cpu.eip:#x}'
        break
    insn_say += 1
    cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print()
if hata:
    print(f'HATA: {hata}')
print(f'SONUÇ: {ki}/{len(hedef)} kayıt birebir, insn #{insn_say:,} (+{insn_say-insn0}), {time.time()-t0:.1f} sn')
with open('/tmp/kurulum_eipiz.txt', 'w') as f:
    for satir in IZ:
        m = re.match(r'\s*#([\d,]+)\s*\(\+\s*(\d+)\)\s+([0-9a-f]+):', satir)
        if m:
            f.write(f'{int(m.group(1).replace(",", ""))} {m.group(3)}\n')
with open('/tmp/kurulum_okumaiz.txt', 'w') as f:
    for (i, a, v, t) in OKUMA_IZ:
        f.write(f'{i} {a:08x} {v:08x} {int(t)}\n')
if ki < len(hedef) or hata:
    print('--- son 25 talimat ---')
    for satir in IZ[-25:]:
        print(satir)
