#!/usr/bin/env python3
"""V384-1f: KURULUM tam üretim v2 — Y139 rep-iterasyon sayaç hizalaması.
Koşucu (v378j) rep-string'i N+1 insn sayar (N=başlangıç ECX; kanıt:
0x10be0b17 rep movsb ECX=0x40 → izde 65 satır). Motor döngüsü talimat başına
+1 sayar ⟹ rep'li string'de işlemden sonra insn_say += N ekstra.
+ ESP0=0x2f7a64 (Y137) + insn+1 okuma-tohumu (Y138).
"""
import sys, json, time, importlib.util, argparse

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

ap = argparse.ArgumentParser()
ap.add_argument('--esp0', default='0x2f7a64')
ap.add_argument('--n', type=int, default=120000)
ap.add_argument('--hedef', type=int, default=1100)
ap.add_argument('--iz', action='store_true')
A = ap.parse_args()
ESP0 = int(A.esp0, 0)

k0 = kl[0]
insn0 = k0[0] + 1
ins0 = next(md.disasm(img_read_kur(k0[1], 16), k0[1]))
EIP0 = ins0.address + ins0.size
HEDEF = kl[1:1 + A.hedef]

cpu = CPU()
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b

GERCEK_MR = CPU.mem_read
TOHUM_HIT = [0, 0]
TOHUM_MISS = []
REP_SAYAC = []


def mr_tohumlu(self, addr, n, eip):
    a = addr & M32
    if n == 4 and 0x2f6000 <= a < 0x2f8000:
        v = GERCEK_OKUMA.get((self.insn, a))
        if v is not None:
            TOHUM_HIT[0] += 1
            return v
        v = GERCEK_OKUMA.get((self.insn + 1, a))
        if v is not None:
            TOHUM_HIT[1] += 1
            return v
        v2 = GERCEK_MR(self, addr, n, eip)
        TOHUM_MISS.append((self.insn, a, v2))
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

REP_CEKIRDEK = ('movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd',
                'lodsb', 'lodsw', 'lodsd')

FARK = None
iz = []
insn_say = insn0
ki = 0
t0 = time.time()
while insn_say < insn0 + A.n and ki < len(HEDEF):
    g = GERCEK.get(insn_say)
    if g is not None and g != cpu.eip:
        FARK = ('EIP', insn_say, cpu.eip, g)
        break
    ham = img_read_kur(cpu.eip, 16)
    if ham is None:
        FARK = ('ESLENMEMIS', insn_say, cpu.eip, 0)
        break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        FARK = ('DISASM', insn_say, cpu.eip, 0)
        break
    mn = insn.mnemonic
    # Y139: rep-string sayaç hizalaması — başlangıç ECX'i işlemden ÖNCE al
    rep_ek = 0
    if mn.startswith('rep') and mn.split()[-1] in REP_CEKIRDEK:
        rep_ek = cpu.R['ecx']
    if A.iz:
        iz.append((insn_say, cpu.eip, mn + ' ' + insn.op_str, dict(cpu.R)))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        hg = HEDEF[ki]
        if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
            FARK = ('KL', insn_say, (ebx_simdi, cpu.R['esi'], cpu.R['ebp']),
                    (hg[2], hg[3], hg[4], hg[0]))
            break
        ki += 1
        cpu._kl_last = ebx_simdi
    cpu.insn = insn_say
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        FARK = ('MOTOR', insn_say, str(ex), 0)
        break
    if rep_ek:
        REP_SAYAC.append((insn_say, mn, rep_ek))
        insn_say += rep_ek
        cpu.insn = insn_say
    insn_say += 1
    cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f"ESP0={ESP0:#x} — SONUÇ: {ki}/{len(HEDEF)} kayıt birebir, "
      f"insn +{insn_say-insn0} (#{insn_say:,}), {time.time()-t0:.1f} sn")
print(f"tohum: direkt={TOHUM_HIT[0]} insn+1={TOHUM_HIT[1]} miss={len(TOHUM_MISS)}")
print(f"rep-string sayaç hizalaması: {len(REP_SAYAC)} talimat "
      + (f"(ilk: #{REP_SAYAC[0][0]:,} {REP_SAYAC[0][1]} N={REP_SAYAC[0][2]})" if REP_SAYAC else ""))
if FARK:
    print(f"FARK tür={FARK[0]} @#{FARK[1]:,} (+{FARK[1]-insn0})")
    if FARK[0] == 'KL':
        print(f"  motor EBX/ESI/EBP: {FARK[2][0]:#x}/{FARK[2][1]:#x}/{FARK[2][2]:#x}")
        print(f"  kl#{FARK[3][3]:,} beklenen: {FARK[3][0]:#x}/{FARK[3][1]:#x}/{FARK[3][2]:#x}")
    elif FARK[0] == 'EIP':
        print(f"  motor EIP={FARK[2]:#x} gerçek={FARK[3]:#x}")
    else:
        print(f"  {FARK[2]}")
    if A.iz:
        print("--- FARK öncesi son 12 talimat ---")
        for (i, eip, txt, R) in iz[-12:]:
            print(f"  #{i:,} (+{i-insn0:>5}) {eip:08x}: {txt}")
            print(f"      EAX={R['eax']:08x} EBX={R['ebx']:08x} ECX={R['ecx']:08x} EDX={R['edx']:08x}"
                  f" ESI={R['esi']:08x} EDI={R['edi']:08x} EBP={R['ebp']:08x} ESP={R['esp']:08x}")
    if TOHUM_MISS:
        print(f"--- son 8 tohum-miss okuması ---")
        for (i, a, v) in TOHUM_MISS[-8:]:
            print(f"  #{i:,} [{a:#x}] = {v:#x}")
else:
    print("TÜM hedef kayıtlar BİREBİR — kurulum tamam!")
