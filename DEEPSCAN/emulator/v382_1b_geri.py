#!/usr/bin/env python3
"""V382-1b: GERİ ÜRETİM TESTİ — C(-1) çevrimi (#126,746,038, karakter 105).
Yöntem:
  Bellek: 1a'da yakalanan C(0)-başı durak belleği (v382_1a_deltalar.json'dan yeniden
          üretilir) 1 çevrim GERİ sarılır:
            [0x2f708c]=[0x2f70ec]: 0x6a→0x69   (karakter pozisyon sayacı)
            [0x2f706c]=[0x2f7088]=[0x2f70fc]: 0x2f71f0→0x2f71ee (tampon yazma-ptr)
            [0x2f7068]=[0x2f7070]: 0x2f7f69→0x2f7f68 (yardımcı ptr)
            [0x2f7074]=[0x2f70f8]: 0x93→0x87 (junk — GERÇEK LOGDAN: C(-1)baş=0x87)
            tampon WORD [0x2f71ee] (pozisyon 105): 0 (C(-1) onu yazacak)
  IV: kl[j-2] kaydından (j = #126,746,038 kayıt indexi); ECX=0xB8/EAX=0/EDX=0
      (redo insn0 deseni — başlangıç noktası önceki çevrimin sonu),
      EDI=0x10b86628, ESP=0x2f705c.
  Doğrulama: kl[j-1:] kayıtları (C(-1)+C(0)+C(1) başı) + YAZMALAR olay_yazma ile
      insn-bazlı (C(-1) kapsamda!) + redo çakışması (kl[M-1:] aynı üretilmeli).
"""
import sys, json, time, importlib.util

spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'
OUTD = f'{WORK}/v380'

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

M = next(i for i, k in enumerate(kl) if k[0] == 126779526)      # C(0) başı kaydı
J = next(i for i, k in enumerate(kl) if k[0] == 126746038)      # C(-1) başı kaydı
print(f'kl indexleri: C(-1)baş J={J} (#{kl[J][0]:,}), C(0)baş M={M} (#{kl[M][0]:,})')
print(f'kayıt aralığı C(-1)→C(0): {M-J} kayıt')
k2 = kl[J - 2]
insn0 = k2[0] + 1
ins0 = next(md.disasm(img_read(k2[1], 16), k2[1]))
EIP0 = ins0.address + ins0.size
print(f"başlangıç kl[J-2] #{k2[0]:,}: yazar {k2[1]:#x} `{ins0.mnemonic} {ins0.op_str}` "
      f"({ins0.size}B) → EIP0={EIP0:#x}")
print(f"  EBX={k2[2]:#x} ESI={k2[3]:#x} EBP={k2[4]:#x}")

# ---- 1a koşusunu yeniden üret: C(0)-başı belleği (duraklar[0]) ----
kM2 = kl[M - 2]
insn0_ref = kM2[0] + 1
ins0r = next(md.disasm(img_read(kM2[1], 16), kM2[1]))
EIP0r = ins0r.address + ins0r.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0_ref][-1]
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


def ref_kurulum():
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
    return cpu


# referans koşu: insn0_ref → C(0) kaydı anı (kl[M]) — bellek yakala
cpu = ref_kurulum()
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
                print(f'REF FARK kayıt {ki+1} kl #{hg[0]:,}'); break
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

assert C0_BELLEK is not None, 'C(0) başı belleği yakalanamadı'
print(f'\nC(0)-başı bellek yakalandı ({len(C0_BELLEK)} bayt) — REF koşu {ki} kayıt ✓')

# ---- GERİ SARMA: C(0)başı → C(-1)başı ----
def dword_yaz(mem, addr, val):
    for i in range(4):
        mem[addr + i] = (val >> (8 * i)) & 0xFF


def word_yaz(mem, addr, val):
    mem[addr] = val & 0xFF
    mem[addr + 1] = (val >> 8) & 0xFF


geri = dict(C0_BELLEK)
dword_yaz(geri, 0x2f708c, 0x69)      # sayaç 106→105
dword_yaz(geri, 0x2f70ec, 0x69)
dword_yaz(geri, 0x2f706c, 0x2f71ee)  # tampon ptr -2
dword_yaz(geri, 0x2f7088, 0x2f71ee)
dword_yaz(geri, 0x2f70fc, 0x2f71ee)
dword_yaz(geri, 0x2f7068, 0x2f7f68)  # aux ptr -1
dword_yaz(geri, 0x2f7070, 0x2f7f68)
dword_yaz(geri, 0x2f7074, 0x87)      # junk — GERÇEK LOG (C(-1)baş)
dword_yaz(geri, 0x2f70f8, 0x87)
word_yaz(geri, 0x2f71ee, 0)          # pozisyon-105 hücresi henüz yazılmadı
print('geri sarma: 10 hücre ayarlandı (sayaç/ptr/junk/buffer)')

# ---- C(-1) ÜRETİMİ ----
cpu = CPU()
cpu.mem.update(geri)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k2[4], k2[2], k2[3]
cpu.R['edi'], cpu.R['esp'] = 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = 0, 0, 0xB8
cpu.tsc_tohum = {128059696: 0x1e8834c7}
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

hedef = kl[J - 1: M + 2 * 1096]     # C(-1) + C(0) + C(1) başı (~3 çevrim)
insn_say = insn0
ki = 0
hata = None
t0 = time.time()
MAKS = insn0 + 110_000
asamalar = {M - J: 'C(0) BAŞI (redo çakışma bölgesi)', 2 * 1096: '2 çevrim'}

while insn_say < MAKS and ki < len(hedef):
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
        if cpu._kl_last is not None and ki < len(hedef):
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                hata = (f'FARK kayıt {ki+1}/{len(hedef)}: kl #{hg[0]:,} '
                        f'EBX={hg[2]:#x}/{ebx_simdi:#x} ESI={hg[3]:#x}/{cpu.R["esi"]:#x} '
                        f'EBP={hg[4]:#x}/{cpu.R["ebp"]:#x} @#{cpu._kl_prev[0]:,}')
                break
            ki += 1
            if ki == M - J:
                print(f'  >>> C(0) BAŞINA ULAŞILDI — redo çakışma bölgesi doğrulanıyor... (#{insn_say:,})')
            if ki == 2 * 1096:
                print(f'  >>> 2 çevrim tamam (#{insn_say:,})')
        else:
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,}'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

dt = time.time() - t0
print(f'\nC(-1) ÜRETİMİ: {ki}/{len(hedef)} kayıt birebir — insn #{insn_say:,}, {dt:.0f} sn')
print(f'  hata: {hata}')

# ---- yazma karşılaştırması (olay_yazma, C(-1) kapsamında) ----
gercek = {}
for w in yo:
    if insn0 <= w[0] < insn_say:
        gercek.setdefault(w[0], []).append((int(w[1], 16), w[2], int(w[3], 16)))
motor = {}
for (i, e, a, n, v) in yazma_iz:
    if insn0 <= i < insn_say:
        motor.setdefault(i, []).append((a, n, v))

eslesen = 0
fark_say = 0
ilk_fark = None
for i in sorted(set(gercek) | set(motor)):
    g = sorted(gercek.get(i, []))
    mo = sorted(motor.get(i, []))
    if g == mo:
        eslesen += 1
    else:
        fark_say += 1
        if ilk_fark is None:
            ilk_fark = (i, g, mo)
print(f'\nYAZMA DOĞRULAMASI: {eslesen} insn birebir, {fark_say} fark '
      f'(gerçek insn-aralığı: {len(gercek):,})')
if ilk_fark:
    i, g, mo = ilk_fark
    print(f'  İLK FARK #{i:,}: gerçek {[(hex(a), s, hex(v)) for (a, s, v) in g]}')
    print(f'              motor  {[(hex(a), s, hex(v)) for (a, s, v) in mo]}')

json.dump({'kayit': ki, 'toplam': len(hedef), 'hata': hata,
           'yazma_eslesen': eslesen, 'yazma_fark': fark_say,
           'ilk_yazma_fark': ilk_fark, 'sure_sn': round(dt, 1)},
          open(f'{OUTD}/v382_1b_geri.json', 'w'), indent=1)
print(f'→ {OUTD}/v382_1b_geri.json')
