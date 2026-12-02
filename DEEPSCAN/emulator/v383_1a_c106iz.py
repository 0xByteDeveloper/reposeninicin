#!/usr/bin/env python3
"""V383-1a: C(-106) iz-iterasyonu — ilk talimatların dökümlü izlenmesi.
Sorun (v382_1d): insn0 (#123,229,730) IV [EAX=0, ECX=0xB8] ile koşunca
#123,229,741'de EIP=0x6'ya dalıyor (11. talimat). Gerçek akış:
  #123,229,740 [0x2f7058]=0x1074a96c okunuyor (ret dönüş adresi)
  #123,229,762 [0x2f705c]=0x0 okunuyor
Bu script: ilk 80 talimatı dökümlü koşar, 0x6 düşüş NOKTASINI ve kaynağını
(yazmaç/bellek) bulur. --eax/--ecx ile aday iterasyonu.
"""
import sys, json, time, importlib.util, argparse

spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
oc = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))
# V383 dinamik okuma-tohumu tablosu
GERCEK_OKUMA = {}
for r in oc:
    GERCEK_OKUMA.setdefault((r[0], int(r[1], 16)), int(r[2], 16))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

M = next(i for i, k in enumerate(kl) if k[0] == 126779526)

ap = argparse.ArgumentParser()
ap.add_argument('--eax', default='0')
ap.add_argument('--ecx', default='0xB8')
ap.add_argument('--junk', default='0x93')       # [0x2f7074]=[0x2f70f8] rollback değeri
ap.add_argument('--n', type=int, default=80)
ap.add_argument('--sessiz', action='store_true')
A = ap.parse_args()

# ---- C(0)-başı belleği (referans, v382_1d kurulumu) ----
kM2 = kl[M - 2]
insn0_ref = kM2[0] + 1
ins0r = next(md.disasm(img_read(kM2[1], 16), kM2[1]))
EIP0r = ins0r.address + ins0r.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0_ref][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]


def api_emule(cpu, eip):
    esp = cpu.R['esp']
    ret = cpu.mem_read(esp, 4, eip)
    if eip == 0x77802b40:
        lpFn = cpu.mem_read(esp + 8, 4, eip)
        for i, by in enumerate("C:\\game\\metin2-mobware-v3.dll".encode('utf-16-le') + b'\x00\x00'):
            cpu.mem[(lpFn + i) & M32] = by
        cpu.R['eax'] = 29; cpu.R['esp'] = (esp + 4 + 12) & M32
    elif eip == 0x77a029f0:
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4) & M32
    elif eip == 0x77a02a60:
        import struct as _s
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
    if sInsn < w[0] < insn0_ref:
        adr, sz, val = int(w[1], 16), w[2], int(w[3], 16)
        for j in range(sz):
            cpu.mem[adr + j] = (val >> (8 * j)) & 0xFF
cpu.mem_write(0x105cd070, 4, 0x77802b40)
cpu.mem_write(0x105cd09c, 4, 0x77a029f0)
cpu.mem_write(0x105cd0a0, 4, 0x77a02a60)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = kM2[4], kM2[2], kM2[3]
cpu.R['edi'], cpu.R['esp'] = 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = 0, 0, 0xB8
cpu.tsc_tohum = {128059696: 0x1e8834c7}
cpu.eip = EIP0r
cpu._kl_last = kM2[2]
hedef_ref = kl[M - 1:]
insn_say = insn0_ref
ki = 0
C0_BELLEK = None
while insn_say < insn0_ref + 2000:
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    ham = img_read(cpu.eip, 16)
    if ham is None:
        break
    insn = next(md.disasm(ham, cpu.eip))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None and ki < len(hedef_ref):
            hg = hedef_ref[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                print(f'REF FARK {ki+1}'); sys.exit(1)
            ki += 1
            if hg[0] == kl[M][0]:
                C0_BELLEK = dict(cpu.mem)
                break
        else:
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
assert C0_BELLEK, 'referans koşu C(0) belleğini üretmedi'

# ---- rollback k=106 ----
K = 106


def dw(mem, addr, val):
    for i in range(4):
        mem[addr + i] = (val >> (8 * i)) & 0xFF


geri = dict(C0_BELLEK)
dw(geri, 0x2f708c, 0x6a - K)          # sayaç 0
dw(geri, 0x2f70ec, 0x6a - K)
dw(geri, 0x2f706c, 0x2f71f0 - 2 * K)  # 0x2f711c
dw(geri, 0x2f7088, 0x2f71f0 - 2 * K)
dw(geri, 0x2f70fc, 0x2f71f0 - 2 * K)
dw(geri, 0x2f7068, 0x2f7f69 - K)      # 0x2f7eff
dw(geri, 0x2f7070, 0x2f7f69 - K)
_J = int(A.junk, 0)
dw(geri, 0x2f7074, _J)
dw(geri, 0x2f70f8, _J)
# V383 OKUMA-TOHUMU: write-log yokken read-log tohum olarak kullanılır.
# [0x2f7058] = ret dönüş adresi — gerçek okuma #123,229,740 (olay_okuma logu);
# insn0→+10 arası bu hücreye yazma yok → insn0 anındaki değeri = okunan değer.
dw(geri, 0x2f7058, 0x1074a96c)
# [0x2f705c] = 0x0 — gerçek okuma #123,229,762 (+32)
dw(geri, 0x2f705c, 0x0)
# V383 imaj-tohumu: [0x10702e82] gerçek 0x78915439 (retard1 runtime; geriye-çözüm
# v378d_tamiz #123,229,828 EIP=0x10b846ce üzerinden — statik 0x78922439 yanlış)
for p in range(0, 140):
    a = 0x2f711c + 2 * p
    geri[a] = 0
    geri[a + 1] = 0

# ---- C(-106) iz koşusu ----
k2 = kl[1025]
insn0 = k2[0] + 1
ins0 = next(md.disasm(img_read(k2[1], 16), k2[1]))
EIP0 = ins0.address + ins0.size
if not A.sessiz:
    print(f"C(-106) insn0 #{insn0:,} — kl[1025] yazar {k2[1]:#x} "
          f"`{ins0.mnemonic} {ins0.op_str}` → EIP0={EIP0:#x}")
    print(f"  kl[1025] IV: EBX={k2[2]:#x} ESI={k2[3]:#x} EBP={k2[4]:#x}")
    print(f"  türetilen: EDX=0x25c16 ESP=0x2f7058 EDI=0x1054853b")
    print(f"  deneme: EAX={int(A.eax,0):#x} ECX={int(A.ecx,0):#x} junk={_J:#x}")
    print(f"  hedef: kl[1026] #{kl[1026][0]:,} yazar {kl[1026][1]:#x} "
          f"EBX={kl[1026][2]:#x} (insn0+{kl[1026][0]-insn0})")

# okuma izleme kancası (yığın) + DİNAMİK TOHUM (insn+addr eşleşirse gerçek değer)
GERCEK_MR = CPU.mem_read
OKUMA_IZ = []
TOHUM_IZ = []    # (insn, addr, gerçek_değer) — tohumun devreye girdiği anlar


def mr_hook(self, addr, n, eip):
    a = addr & M32
    if n == 4 and 0x2f6000 <= a < 0x2f8000:
        v = GERCEK_OKUMA.get((self.insn, a))
        if v is not None:
            OKUMA_IZ.append((self.insn, a, v))
            TOHUM_IZ.append((self.insn, a, v))
            return v
    v = GERCEK_MR(self, addr, n, eip)
    if n == 4 and 0x2f6000 <= a < 0x2f8000:
        OKUMA_IZ.append((self.insn, a, v))
    return v


CPU.mem_read = mr_hook

cpu = CPU()
CPU.mem_read = mr_hook if False else CPU.mem_read   # (kanca kurulum altta)
cpu.mem.update(geri)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k2[4], k2[2], k2[3]
cpu.R['edi'], cpu.R['esp'] = 0x10724d56, 0x2f7058
cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = int(A.eax, 0), 0x00025c16, int(A.ecx, 0)
cpu.eip = EIP0
cpu._kl_last = k2[2]
insn_say = insn0
IZIN = []
hata = None
while insn_say < insn0 + A.n:
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    ham = img_read(cpu.eip, 16)
    if ham is None:
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,} (insn0+{insn_say-insn0})'
        break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x}'
        break
    if not A.sessiz:
        R = cpu.R
        tohum = next((t for t in TOHUM_IZ if t[0] == insn_say), None)
        isaret = f'  <<< TOHUM [{tohum[1]:#x}]={tohum[2]:#x}' if tohum else ''
        print(f'  #{insn_say:,} (+{insn_say-insn0:>3}) {cpu.eip:08x}: {insn.mnemonic} {insn.op_str}'
              f'  | EAX={R["eax"]:08x} ECX={R["ecx"]:08x} EDX={R["edx"]:08x} EBX={R["ebx"]:08x}'
              f' ESI={R["esi"]:08x} EDI={R["edi"]:08x} EBP={R["ebp"]:08x} ESP={R["esp"]:08x}{isaret}')
    IZIN.append((insn_say, cpu.eip, insn.mnemonic, insn.op_str))
    cpu.insn = insn_say
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,}'
        break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print()
if hata:
    print(f'HATA: {hata}')
else:
    print(f'{len(IZIN)} talimat izlendi, hata yok')
print('yığın okumaları (motor):')
for (i, a, v) in OKUMA_IZ:
    print(f'  #{i:,} [{a:#x}] = {v:#x}')
print('gerçek (log): #123,229,740 [0x2f7058]=0x1074a96c | #123,229,762 [0x2f705c]=0x0')
print('tohum devreye girenler:', len(TOHUM_IZ))
