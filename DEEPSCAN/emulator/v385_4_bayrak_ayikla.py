#!/usr/bin/env python3
"""V385-4: BAYRAK AYIKLAMA — v378k'deki 6 yazma farkının (4 pushfd EFLAGS:
3× PF-bit + 1× OF-bit + 2 yayılım) üretici talimatlarını bulur.
v378k son_yazma farkları: #124,304,121/#125,375,737/#126,447,353 [0x2f7058]=6
(pushfd @0x10564720 — PF=1 bekleniyor, motor 0) ve #128,171,145 [0x2f7014]=0x802
(pushfd @0x105c915a — OF=1 bekleniyor, motor 0).
Yöntem: c-kanalı tek-koşusu; hedef insn'lerde (pushfd anında) bayrak durumu +
önceki talimat dökülür; sonra üretici talimat sınıfları tanımlanır.
"""
import sys, json, time, importlib.util

sys.path.insert(0, '/home/z/my-project/scripts')
spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
from v367b_fake_modules import build_fake_module, U32_EXPORTS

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

kla = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
kld = json.load(open(f'{WORK}/v378/v378d_keylog.json'))
oca = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))
occ = json.load(open(f'{WORK}/v378/v378c_olay_okuma.json'))
ocb = json.load(open(f'{WORK}/v378/v378b_olay_okuma.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
ycb = json.load(open(f'{WORK}/v378/v378b_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])
FORK = 128058031

GERCEK_OKUMA = {}
for r in oca:
    GERCEK_OKUMA.setdefault((r[0], int(r[1], 16)), int(r[2], 16))
for r in occ:
    if r[0] >= FORK:
        GERCEK_OKUMA[(r[0], int(r[1], 16))] = int(r[2], 16)

HEDEF = kla[1:159938] + kld[280:]
YSON = 128_141_564

USER32_IMG, _ = build_fake_module(0x77a00000, 'user32.dll', [(a,) for a in U32_EXPORTS])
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
    elif eip in (0x6f6732, 0x77802e30):
        for i, by in enumerate(USER32_IMG):
            cpu.mem[(0x77a00000 + i) & M32] = by
        cpu.R['eax'] = 0x77a00000; cpu.R['esp'] = (esp + 4 + 4) & M32
    elif eip == 0x77a02bc0:
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4 + 16) & M32
    elif eip == 0x778029b0:
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4 + 4) & M32
    else:
        raise ValueError(f'thunk {eip:#x}')
    return ret


cpu = CPU()
sInsn, sOfs, sSz = snap_idx[0]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b
k0 = kla[0]
insn0 = k0[0] + 1
ins0 = next(md.disasm(img_read_kur(k0[1], 16), k0[1]))
EIP0 = ins0.address + ins0.size
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k0[4], k0[2], k0[3]
cpu.R['eax'], cpu.R['ecx'], cpu.R['edx'] = 0, 0, 0
cpu.R['edi'] = 0x106ea6d7
cpu.R['esp'] = 0x2f7a64
cpu.tsc_tohum = {128059696: 0x1e8834c7,
                 128099478: 0x1e8aa260, 128102753: 0x1e8ad58b,
                 128105108: 0x1e8afa5a,  128107971: 0x1e8b2716,
                 128108213: 0x1e8b2adb, 128114383: 0x1e8b8b46,
                 128121922: 0x1e8c0112, 128169575: 0x1e8ee9a3}
cpu.eip = EIP0
cpu._kl_last = k0[2]
cpu.insn = insn0 - 1

GERCEK_MR = CPU.mem_read
GERCEK_MW = CPU.mem_write


def mr_tohumlu(self, addr, n, eip):
    a = addr & M32
    if n == 4 and 0x2f6000 <= a < 0x2f8000:
        v = GERCEK_OKUMA.get((self.insn, a))
        if v is not None:
            return v
        v = GERCEK_OKUMA.get((self.insn + 1, a))
        if v is not None:
            return v
    return GERCEK_MR(self, addr, n, eip)


CPU.mem_read = mr_tohumlu
CPU.mem_write = lambda self, a, n, v: GERCEK_MW(self, a, n, v)

BAYRAK_ANLARI = {124304115: ('SHLD-oncesi', None), 125375731: ('SHLD-oncesi', None),
                 126447347: ('SHLD-oncesi', None), 128171144: ('OF-pushfd', 0x802)}
kayitlar = []
onceki_pencere = []      # son 24 talimat
REP_CEKIRDEK = ('movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd',
                'lodsb', 'lodsw', 'lodsd')
MAKS = 128_178_900
insn_say = insn0
ki = 0
onceki = None
t0 = time.time()
hata = None
while insn_say < MAKS:
    if insn_say in BAYRAK_ANLARI:
        bayrak, gv_word = BAYRAK_ANLARI[insn_say]
        kayitlar.append({
            'insn': insn_say, 'eip': cpu.eip, 'tur': bayrak,
            'regs': {r: cpu.R[r] for r in ('eax', 'ecx', 'edx', 'esi')},
            'flags': {'cf': cpu.cf, 'pf': cpu.pf, 'af': cpu.af,
                      'zf': cpu.zf, 'sf': cpu.sf, 'of': cpu.of},
            'pencere': list(onceki_pencere)})
        print(f"#{insn_say:,} @ {cpu.eip:#x} [{bayrak}]: EAX={cpu.R['eax']:#x} "
              f"ECX={cpu.R['ecx']:#x} EDX={cpu.R['edx']:#x} ESI={cpu.R['esi']:#x} | "
              f"CF={cpu.cf} PF={cpu.pf} ZF={cpu.zf} SF={cpu.sf} OF={cpu.of}", flush=True)
        if bayrak == "OF-pushfd":
            for (pi, pe, pt) in onceki_pencere:
                print(f"    önceki #{pi:,} {pe:#x}: {pt}", flush=True)
    if insn_say == 128_145_470:
        cpu.mem_write(0x105cd088, 4, 0x778029b0)
    if (0x77000000 <= cpu.eip < 0x78000000) or cpu.eip == 0x6f6732:
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    ham = img_read_kur(cpu.eip, 16)
    if ham is None:
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,}'
        break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x}'
        break
    mn = insn.mnemonic
    rep_ek = 0
    if mn.startswith('rep') and mn.split()[-1] in REP_CEKIRDEK:
        rep_ek = cpu.R['ecx']
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if ki < len(HEDEF):
            hg = HEDEF[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                hata = f'kl FARK @{insn_say:,}'
                break
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu.insn = insn_say
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,}'
        break
    onceki = (insn_say, cpu.eip if not devam else (insn.address + insn.size) & M32,
              f'{mn} {insn.op_str}')
    onceki_pencere.append(onceki)
    if len(onceki_pencere) > 24:
        onceki_pencere.pop(0)
    if rep_ek:
        insn_say += rep_ek
    insn_say += 1
    cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f"\nkoşu sonu: {hata} · {time.time()-t0:.0f} sn · kl {ki:,}/{len(HEDEF):,}")
json.dump(kayitlar, open(f'{WORK}/v380/v385_4_bayrak.json', 'w'), indent=1)
