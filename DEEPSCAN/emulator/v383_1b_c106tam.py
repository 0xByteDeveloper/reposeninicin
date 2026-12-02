#!/usr/bin/env python3
"""V383-1b: C(-106) TAM doğrulama koşusu — OKUMA-TOHUMLU rollback.
V382-1d'deki hata (EŞLENMEMİŞ 0x6 @ +11) EAX/ECX junk'ından DEĞİL:
rollback belleğinde [0x2f7058] C(0)'dan taşınan 0x6 idi; gerçek değer
0x1074a96c (olay_okuma #123,229,740 — ret dönüş adresi; yazma-log yok).
V383 okuma-tohumu: read-log değerleri rollback belleğine geri yazılır.
İz-kanıtı (v383_1a): +51'de kl[1026] yazarı 0x10623ee7 `xor ebx,ecx`
→ EBX/ESI/EBP üçlüsü birebir.
"""
import sys, json, time, importlib.util

spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
oc = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))
# V383 DİNAMİK OKUMA-TOHUMU: yazma-log yokken read-log ile ileri-hizalama.
# (insn, addr) → gerçek değer. Kanıt: +10/+32/+62 okuma insn'leri motor ile
# birebir örtüşüyor (kl[1026] yazarı da insn-hizalı). Görünmez yazmaların
# telafisi: motor aynı insn+adreste okuma yaptığında gerçek değeri döndür.
GERCEK_OKUMA = {}
for r in oc:
    GERCEK_OKUMA.setdefault((r[0], int(r[1], 16)), int(r[2], 16))
print(f'dinamik okuma-tohumu: {len(GERCEK_OKUMA)} (insn,addr) çifti')
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
J105 = 2119

# ---- C(0)-başı belleği (referans) ----
kM2 = kl[M - 2]
insn0_ref = kM2[0] + 1
ins0r = next(md.disasm(img_read(kM2[1], 16), kM2[1]))
EIP0r = ins0r.address + ins0r.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0_ref][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]


def api_emule(cpu, eip):
    import struct as _s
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
assert C0_BELLEK

# ---- rollback k=106 ----
K = 106


def dw(mem, addr, val):
    for i in range(4):
        mem[addr + i] = (val >> (8 * i)) & 0xFF


geri = dict(C0_BELLEK)
dw(geri, 0x2f708c, 0x6a - K)         # 0
dw(geri, 0x2f70ec, 0x6a - K)
dw(geri, 0x2f706c, 0x2f71f0 - 2 * K)  # 0x2f711c
dw(geri, 0x2f7088, 0x2f71f0 - 2 * K)
dw(geri, 0x2f70fc, 0x2f71f0 - 2 * K)
dw(geri, 0x2f7068, 0x2f7f69 - K)      # 0x2f7eff
dw(geri, 0x2f7070, 0x2f7f69 - K)
dw(geri, 0x2f7074, 0x93)
dw(geri, 0x2f70f8, 0x93)
# V383 OKUMA-TOHUMU (yazma-log yok → read-log tohum):
#   [0x2f7058] = 0x1074a96c  (ret dönüş adresi; gerçek okuma #123,229,740 —
#     insn0→+10 arası bu hücreye yazma yok → insn0 değeri = okunan değer)
#   [0x2f705c] = 0x0          (gerçek okuma #123,229,762 @ +32)
dw(geri, 0x2f7058, 0x1074a96c)
dw(geri, 0x2f705c, 0x0)
# V383 İMAJ-TOHUMU (retard1 runtime yazması — yazma-log görünmez):
# [0x10702e82] = 0x78915439 — geriye-çözüm: gerçek iz (v378d_tamiz) #123,229,828'de
#   EIP=0x10b846ce (jmp edi hedefi) → EAX=0xbe5c1d → zincir: [ebp]^ebx=0x9238e436
#   -0x149c67d9=0x7d9c7c5d → not=0x826383a2 → ^0x7d222041=0xff41a3e3 →
#   neg=0x00be5c1d ✓. Statik (UNPACKED) 0x78922439 — retard1'e HG-yazması farkı.
# [0x10702e7a]=0x10187ddf statik DOĞRU (kl[1026] ECX zinciri kanıtı) — seçici fark.
for p in range(0, 140):               # buffer TAMAMI sıfır (karakter 0 henüz yok)
    a = 0x2f711c + 2 * p
    geri[a] = 0
    geri[a + 1] = 0

# ---- dinamik okuma-tohumu kancası ----
GERCEK_MR = CPU.mem_read
TOHUM_ISTAT = [0, 0]   # [kullanılan tohum, normal okuma]


def mr_tohumlu(self, addr, n, eip):
    a = addr & M32
    if n == 4 and 0x2f6000 <= a < 0x2f8000:
        v = GERCEK_OKUMA.get((self.insn, a))
        if v is not None:
            TOHUM_ISTAT[0] += 1
            return v
    TOHUM_ISTAT[1] += 1
    return GERCEK_MR(self, addr, n, eip)


CPU.mem_read = mr_tohumlu

# ---- C(-106) koşusu ----
k2 = kl[1025]
insn0 = k2[0] + 1
ins0 = next(md.disasm(img_read(k2[1], 16), k2[1]))
EIP0 = ins0.address + ins0.size
print(f"C(-106) başlangıç: kl[1025] #{k2[0]:,} yazar {k2[1]:#x} `{ins0.mnemonic} {ins0.op_str}` → EIP0={EIP0:#x}")
print(f"  IV: EBX={k2[2]:#x} ESI={k2[3]:#x} EBP={k2[4]:#x}")

cpu = CPU()
cpu.mem.update(geri)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k2[4], k2[2], k2[3]
# ESP türetimi: gerçek ilk okuma #123,229,740 [0x2f7058]=0x1074a96c eip=0x1056e151=`ret`
# → ret [ESP]'i okur → ESP(C(-106) başı) = 0x2f7058 (dönüş 0x1074a96c — rollback belleğinde hazır)
cpu.R['edi'], cpu.R['esp'] = 0x10724d56, 0x2f705c
# EDX türetimi: kl[1024].EBX=0xefada156 → kl[1025].EBX=0xefaffd40 (yazar `xor ebx,edx`)
# → EDX = 0xefaffd40 ^ 0xefada156 = 0x00025c16 (xor çalıştıktan sonra EDX değişmez)
cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = 0, 0x00025c16, 0xB8
cpu.eip = EIP0
cpu._kl_last = k2[2]
cpu.insn = insn0 - 1   # ilk calistir'da cpu.insn = insn0 olacak
# cpu.insn hizası: insn0'dan say
hedef = kl[1026:2121]
print(f"hedef: {len(hedef)} kayıt (#{hedef[0][0]:,} → #{hedef[-1][0]:,})")
insn_say = insn0
ki = 0
hata = None
t0 = time.time()
while insn_say < insn0 + 80_000 and ki < len(hedef):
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
                        f'EBP={hg[4]:#x}/{cpu.R["ebp"]:#x} @#{cpu._kl_prev[0]:,} yazar {cpu._kl_prev[1]:#x}')
                break
            ki += 1
        else:
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    cpu.insn = insn_say                      # okuma-tohum kancası için talimat hizası
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,}'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

dt = time.time() - t0
print(f'\nC(-106) SONUÇ: {ki}/{len(hedef)} kayıt birebir — insn #{insn_say:,}, {dt:.0f} sn')
print(f'  hata: {hata}')
print(f'  okuma-tohum istatistiği: {TOHUM_ISTAT[0]} tohumlu / {TOHUM_ISTAT[1]} normal')
json.dump({'kayit': ki, 'toplam': len(hedef), 'hata': hata,
           'tohumlu_okuma': TOHUM_ISTAT[0], 'normal_okuma': TOHUM_ISTAT[1]},
          open(f'{WORK}/v380/v383_1b_c106.json', 'w'), indent=1)
