#!/usr/bin/env python3
"""V381R-edx: el-sıkışma EDX'inin üretim zinciri — son bölgede EDX yazan talimatlar.
Yama noktasından (#128,066,700) el-sıkışmaya kadar her EDX değişimi + girdiler."""
import sys, json, time, importlib.util

spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
klb = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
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
cpu.eip = EIP0
cpu._kl_last = k2[2]

hedef_a = kl[M - 1:]
i0b = next(i for i, k in enumerate(klb) if k[0] == 128058017)
hedef_b = klb[i0b:]
REGPATCH = (128066700, 'ebx', 0x8a231d78)

edx_iz = []       # (insn, eip, talimat, eski_yeni)
edx_son = 0
hash_kafa = 0     # 0x10bca97f çalışma sayısı
hedeftoplam_okuma = 0   # 0x10719ff1.. reads (tüm koşu)
GERCEK_MR = CPU.mem_read
OKUMA_IZ = []


def mr_hook(self, addr, n, eip):
    v = GERCEK_MR(self, addr, n, eip)
    a = addr & M32
    if 0x10719ff1 <= a < 0x1071a700:
        hedeftoplam_okuma += 1
        OKUMA_IZ.append((self.insn, a, v))
    return v


# python closure'a nonlocal gerek — sınıf tabanlı sayaç
class S:
    hash2_okuma = 0


def mr_hook2(self, addr, n, eip):
    v = GERCEK_MR(self, addr, n, eip)
    if 0x10719ff1 <= (addr & M32) < 0x1071a700:
        S.hash2_okuma += 1
        OKUMA_IZ.append((self.insn, addr & M32, v))
    return v


CPU.mem_read = mr_hook2

insn_say = insn0
ki = 0
kb = 0
gecis = False
hata = None
kontrat = None
MAKS = insn0 + 1_350_000
IZ_BASLANGIC = 128_066_000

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
    # EDX izleme (son bölge)
    if insn_say >= IZ_BASLANGIC:
        eski = cpu.R['edx']
        if cpu.eip == 0x10bca97f:
            hash_kafa += 1
        try:
            devam = calistir(cpu, insn)
        except ValueError as ex:
            hata = f'{ex} @ #{insn_say:,}'; break
        if cpu.R['edx'] != eski and 'edx' not in insn.op_str and 'dx' not in insn.op_str.split():
            pass  # edx bu talimatta görünmüyor ama değişti (mem yan etkisi olamaz) — atla
        elif cpu.R['edx'] != eski:
            edx_iz.append((insn_say, cpu.eip, f'{insn.mnemonic} {insn.op_str}', eski, cpu.R['edx']))
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    else:
        try:
            devam = calistir(cpu, insn)
        except ValueError as ex:
            hata = f'{ex} @ #{insn_say:,}'; break
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    if cpu.eip == 0x042bb869:
        kontrat = {r: cpu.R[r] for r in ('eax', 'ebx', 'ecx', 'edx', 'esi')}
        break

print(f'koşu: a={ki} b={kb}, hata={hata}, el-sıkışma @ #{insn_say:,}')
print(f'hash kafası (0x10bca97f) çalışma: {hash_kafa} | 0x10719ff1+ okuma: {S.hash2_okuma}')
print(f'kontrat: ' + ' '.join(f'{k.upper()}={v:#x}' for k, v in (kontrat or {}).items()))
print(f'\n=== son 40 EDX değişimi (el-sıkışmaya kadar) ===')
for (i, e, t, eski, yeni) in edx_iz[-40:]:
    print(f'  #{i:,} {e:#x}: {t}  EDX {eski:#x} → {yeni:#x}')
print(f'\n=== 0x10bca97f okumaları ([edi]/[edi+4] çiftleri — ilk 10) ===')
# EDI değerlerini de görmek için ayrı koşu gerekir — burada sadece okuma izi:
for (i, a, v) in OKUMA_IZ[:10]:
    print(f'  #{i:,} [{a:#x}]={v:#x}')
