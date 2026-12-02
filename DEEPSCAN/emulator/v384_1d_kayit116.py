#!/usr/bin/env python3
"""V384-1d: kl kayıt 116 FARK bağlamı (plato ESP0 ile EIP birebir iken).
EBX=0x10580dce beklenirken motor 0x0 üretiyor. Yazar 0x1078900b @#123,203,356.
İzi registerlarla kaydet, EBX'in 0x0'a düştüğü noktayı bul, yazar talimatını
disasm et, okuma kaynaklarını incele.
"""
import sys, json, importlib.util

spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'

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
sInsn, sOfs, sSz = snap_idx[0]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]

GERCEK = {}
for line in open(f'{WORK}/v378/v378j_tamiz.txt'):
    p = line.split()
    if len(p) == 2:
        GERCEK[int(p[0])] = int(p[1], 16)

k0 = kl[0]
insn0 = k0[0] + 1
ins0 = next(md.disasm(img_read_kur(k0[1], 16), k0[1]))
EIP0 = ins0.address + ins0.size
HEDEF = kl[1:1201]

ESP0 = 0x2f7758  # plato ortası

cpu = CPU()
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b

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

cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k0[4], k0[2], k0[3]
cpu.R['eax'], cpu.R['ecx'], cpu.R['edx'] = 0, 0, 0
cpu.R['edi'] = 0x106ea6d7
cpu.R['esp'] = ESP0
cpu.eip = EIP0
cpu._kl_last = k0[2]
cpu.insn = insn0 - 1

FARK_INSN = None
iz = []  # (insn, eip, txt, regs, EBX_eski)
insn_say = insn0
N = 3500
ki = 0
while insn_say < insn0 + N and ki < 400:
    ham = img_read_kur(cpu.eip, 16)
    if ham is None:
        break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        break
    R = dict(cpu.R)
    iz.append((insn_say, cpu.eip, insn.mnemonic + ' ' + insn.op_str, R, cpu.R['ebx']))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        hg = HEDEF[ki]
        if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
            FARK_INSN = insn_say
            print(f"FARK kayıt {ki+1} @#{insn_say:,} (+{insn_say-insn0}) "
                  f"yazacak: {insn.mnemonic} {insn.op_str} @ {cpu.eip:#x}")
            print(f"  EBX={cpu.R['ebx']:#x} (beklenen {hg[2]:#x}) ESI={cpu.R['esi']:#x} (bk {hg[3]:#x}) "
                  f"EBP={cpu.R['ebp']:#x} (bk {hg[4]:#x}) kl#{hg[0]:,}")
            break
        ki += 1
        cpu._kl_last = ebx_simdi
    cpu.insn = insn_say
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        print(f'motor hata: {ex} @#{insn_say:,}')
        break
    insn_say += 1
    cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f"\nkoşu sonu: {ki} kayıt birebir, insn +{insn_say-insn0}, FARK @ {FARK_INSN}")

# kl kayıt 116 yazar talimatı
yazar = kl[115][1]
print(f"\nkl[116] (kayıt 116): insn #{kl[115][0]:,} yazar {yazar:#x} → EBX={kl[115][2]:#x}")
ham = img_read_kur(yazar, 16)
ins = next(md.disasm(ham, yazar))
print(f"  yazar talimat: {ins.mnemonic} {ins.op_str}")

# gerçek izde kayıt 116 üretim anı: #123,203,356'da EIP ne?
g = GERCEK.get(kl[115][0])
if g:
    print(f"  gerçek iz #{kl[115][0]:,}: EIP={g:#x}")
    ham = img_read_kur(g, 16)
    ins = next(md.disasm(ham, g))
    print(f"  talimat: {ins.mnemonic} {ins.op_str}")

# FARK anı öncesi son 20 talimat
print("\n--- FARK öncesi son 20 talimat (motor) ---")
for (i, eip, txt, R, ebx_eski) in iz[-21:-1]:
    print(f"  #{i:,} (+{i-insn0:>4}) {eip:08x}: {txt}")
    print(f"      EAX={R['eax']:08x} EBX={R['ebx']:08x} ESI={R['esi']:08x} EDI={R['edi']:08x} "
          f"EBP={R['ebp']:08x} ESP={R['esp']:08x}")

# EBX=0'a düştüğü an
sifir = [(i, eip, txt) for (i, eip, txt, R, _) in iz if R['ebx'] == 0]
print(f"\nEBX=0x0 olduğu talimat sayısı: {len(sifir)}")
if sifir:
    print("ilk 5:")
    for (i, eip, txt) in sifir[:5]:
        print(f"  #{i:,} (+{i-insn0:>4}) {eip:08x}: {txt}")
