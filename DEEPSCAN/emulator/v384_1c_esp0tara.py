#!/usr/bin/env python3
"""V384-1c: ESP0 taraması (kurulum fazı IV çözümü).
ESP0 default 0x2f7b58 bir TAHMİN. +202 `ja` gerçekle ALINIYOR ama motor
düşüyor ⟹ gerçek ESP, motor ESP'den >= 0x64 derin. Tarama: her ESP0 adayıyla
koş, GERÇEK izle (v378j) ilk EIP ayrılma insn'ini ölç. En geç ayrılan kazanır.
İkincil ölçüt: kl birebir kayıt sayısı.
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
HEDEF = kl[1:1201]  # kurulum ~1,025 kayıt

GERCEK_MR = CPU.mem_read


def koş(esp0, n_max=20000, kl_hedef=400):
    cpu = CPU()
    for i, b in enumerate(snap):
        if b:
            cpu.mem[0x2f6000 + i] = b

    def mr_tohumlu(self, addr, n, eip):
        a = addr & M32
        if n == 4 and 0x2f6000 <= a < 0x2f8000:
            v = GERCEK_OKUMA.get((self.insn, a))
            if v is not None:
                return v
        return GERCEK_MR(self, addr, n, eip)
    cpu.__class__.mem_read = mr_tohumlu

    cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k0[4], k0[2], k0[3]
    cpu.R['eax'], cpu.R['ecx'], cpu.R['edx'] = 0, 0, 0
    cpu.R['edi'] = 0x106ea6d7
    cpu.R['esp'] = esp0
    cpu.eip = EIP0
    cpu._kl_last = k0[2]
    cpu.insn = insn0 - 1
    insn_say = insn0
    ki = 0
    ilk_ayrilma = None
    while insn_say < insn0 + n_max and ki < kl_hedef:
        g = GERCEK.get(insn_say)
        if g is not None and g != cpu.eip:
            ilk_ayrilma = insn_say - insn0
            break
        ham = img_read_kur(cpu.eip, 16)
        if ham is None:
            ilk_ayrilma = insn_say - insn0
            break
        try:
            insn = next(md.disasm(ham, cpu.eip))
        except StopIteration:
            ilk_ayrilma = insn_say - insn0
            break
        ebx_simdi = cpu.R['ebx']
        if ebx_simdi != cpu._kl_last:
            hg = HEDEF[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                break
            ki += 1
            cpu._kl_last = ebx_simdi
        cpu.insn = insn_say
        try:
            devam = calistir(cpu, insn)
        except ValueError:
            break
        insn_say += 1
        cpu.insn = insn_say
        cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    return ilk_ayrilma, ki, insn_say - insn0


BASE = 0x2f7b58
print("ESP0 taraması: 0x2f7b58-0x800 .. +0x80, 4-bayt adım (kl 400 kayıt kapaklı)")
sonuç = []
for delta in range(-0x800, 0x84, 4):
    esp0 = (BASE + delta) & M32
    ay, ki, uz = koş(esp0)
    sonuç.append((esp0, ay, ki, uz))

sıra = sorted(sonuç, key=lambda t: (-(t[2]), (t[1] if t[1] is not None else 10**9)))
print(f"{'ESP0':>10} {'ilk-ayrılma':>12} {'kl-birebir':>10} {'uzunluk':>8}")
for (esp0, ay, ki, uz) in sıra[:15]:
    print(f"{esp0:#010x} {str(ay):>12} {ki:>10} {uz:>8}")

print("\n--- ayrılma=KOŞUL YOK (iz birebir sonuna kadar) olanlar ---")
yok = [s for s in sonuç if s[1] is None]
for (esp0, ay, ki, uz) in yok[:5]:
    print(f"{esp0:#010x} {'YOK':>12} {ki:>10} {uz:>8}")
if len(yok) > 5:
    print(f"  ... toplam {len(yok)} adet")
if yok:
    esp_min = min(s[0] for s in yok); esp_max = max(s[0] for s in yok)
    print(f"  plato aralığı: {esp_min:#x} .. {esp_max:#x} ({(esp_max-esp_max%4-esp_min)//4+1} aday)")
