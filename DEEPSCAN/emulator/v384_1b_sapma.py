#!/usr/bin/env python3
"""V384-1b: +203 sapma noktasının register cebri.
Motoru koşturur, ayrılma anındaki (ja @0x1076d2d6, insn #123,200,228)
registerları yakalar; ESP/EBP derinlik-fark hipotezini sınar.
Ayrıca gerçek izin ayrılma bölgesi talimatlarını İMGDUP baytlarıyla disasm eder.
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

GERCEK_MR = CPU.mem_read


def mr_tohumlu(self, addr, n, eip):
    a = addr & M32
    if n == 4 and 0x2f6000 <= a < 0x2f8000:
        v = GERCEK_OKUMA.get((self.insn, a))
        if v is not None:
            return v
    return GERCEK_MR(self, addr, n, eip)


CPU.mem_read = mr_tohumlu

k0 = kl[0]
insn0 = k0[0] + 1
ins0 = next(md.disasm(img_read_kur(k0[1], 16), k0[1]))
EIP0 = ins0.address + ins0.size

sInsn, sOfs, sSz = snap_idx[0]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]

cpu = CPU()
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k0[4], k0[2], k0[3]
cpu.R['eax'], cpu.R['ecx'], cpu.R['edx'] = 0, 0, 0
cpu.R['edi'] = 0x106ea6d7
cpu.R['esp'] = 0x2f7b58
cpu.eip = EIP0
cpu._kl_last = k0[2]
cpu.insn = insn0 - 1

# gerçek iz (v378j)
GERCEK = {}
for line in open(f'{WORK}/v378/v378j_tamiz.txt'):
    p = line.split()
    if len(p) == 2:
        GERCEK[int(p[0])] = int(p[1], 16)

SAPMA_INSN = None
iz = []
insn_say = insn0
N = 260
while insn_say < insn0 + N:
    ham = img_read_kur(cpu.eip, 16)
    insn = next(md.disasm(ham, cpu.eip))
    R = cpu.R
    g = GERCEK.get(insn_say)
    mark = '' if g == cpu.eip else f'  <<< GERÇEK={g:#x}' + (' (ja ALINDI)' if g else '')
    iz.append((insn_say, cpu.eip, insn.mnemonic + ' ' + insn.op_str,
               dict(R), mark != ''))
    if mark != '':
        SAPMA_INSN = insn_say
        break
    cpu.insn = insn_say
    devam = calistir(cpu, insn)
    insn_say += 1
    cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print("=== motor izi: sapma anına kadar son 10 talimat ===")
for (i, eip, txt, R, sap) in iz[-10:]:
    print(f"  #{i:,} (+{i-insn0:>3}) {eip:08x}: {txt}")
    print(f"      EAX={R['eax']:08x} ECX={R['ecx']:08x} EDX={R['edx']:08x} EBX={R['ebx']:08x}"
          f" ESI={R['esi']:08x} EDI={R['edi']:08x} EBP={R['ebp']:08x} ESP={R['esp']:08x}")

print("\n=== SAPMA NOKTASI cebri ===")
(i, eip, txt, R, sap) = iz[-1]
print(f"  sapma insn: #{i:,} (+{i-insn0})")
print(f"  motor EIP {eip:#x}: {txt}")
print(f"  motor: EBP={R['ebp']:#x} EDX={R['edx']:#x} ESP={R['esp']:#x}")
print(f"  ja koşulu (EBP > EDX unsigned): {R['ebp'] > R['edx']}  → motor DÜŞÜYOR")
print(f"  gerçek EIP: {GERCEK[i]:#x} → gerçek koşuda ja ALINDI")
print(f"  EDX kaynağı: lea edx,[esp+0x60] @0x105d393a → EDX = ESP+0x60")
print(f"  hipotez: gerçek ESP = motor ESP - 4 ⟹ gerçek EDX = {R['esp']-4+0x60:#x}")
print(f"           gerçek EBP > gerçek EDX? EBP={R['ebp']:#x} > {R['esp']-4+0x60:#x} → {R['ebp'] > R['esp']-4+0x60}")

# gerçek izin sapma bölgesi talimatlarını disasm et (İMGDUP baytları)
print("\n=== GERÇEK iz (v378j) sapma bölgesi: +195..+212 ===")
for k in range(195, 213):
    gi = insn0 + k
    if gi in GERCEK:
        e = GERCEK[gi]
        ham = img_read_kur(e, 16)
        if ham:
            try:
                ins = next(md.disasm(ham, e))
                print(f"  #{gi:,} (+{k:>3}) {e:08x}: {ins.mnemonic} {ins.op_str}")
            except StopIteration:
                print(f"  #{gi:,} (+{k:>3}) {e:08x}: <disasm fail>")
