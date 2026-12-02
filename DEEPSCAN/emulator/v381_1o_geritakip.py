#!/usr/bin/env python3
"""V381-1o: OTOMATİK GERİ-TAKİP — karakter 0x20'nin kopya zinciri:
[0x2f7102] ←word— dx ←word [esp+eax] ← ... ← İMAJ (şifreli word).
Her adım: hedef hücreye yazan talimat → o talimatın kaynak okuması → kaynağa yazan talimat...
Zincir tamamlandığında: şifreli word'den karaktere TAM BORU (talimat dizisi)."""
import sys, json, importlib.util
spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'
kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])
M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
kOnce2 = kl[M-2]
insn0 = kOnce2[0] + 1
ham0 = img_read(kOnce2[1], 16); ins0 = next(md.disasm(ham0, kOnce2[1]))
EIP0 = ins0.address + ins0.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin','rb').read()[sOfs:sOfs+sSz]

GERCEK_MW = CPU.mem_write
tum_yazma = []   # (insn, eip, addr, n, val)
def mw_hook(self, addr, n, v):
    tum_yazma.append((self.insn + 1, self.eip, addr, n, v))
    GERCEK_MW(self, addr, n, v)
CPU.mem_write = mw_hook

cpu = CPU()
for i, b in enumerate(snap):
    if b: cpu.mem[0x2f6000+i] = b
for w in yo:
    if sInsn < w[0] < insn0:
        adr, sz, val = int(w[1],16), w[2], int(w[3],16)
        for k2 in range(sz): cpu.mem[adr+k2] = (val >> (8*k2)) & 0xFF
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = kOnce2[4], kOnce2[2], kOnce2[3], 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'] = 0, 0
cpu.R['ecx'] = 0xB8
cpu.eip = EIP0
cpu._kl_last = kOnce2[2]
insn_say = insn0
hedef = kl[M-1 : M-1 + 2194]
ki = 0
karakter_okuma_insn = 126803742   # mov cx, word [ebp+4] anı
while insn_say < insn0 + 80_000 and ki < len(hedef) and insn_say <= karakter_okuma_insn:
    ham2 = img_read(cpu.eip, 16)
    if ham2 is None: break
    insn = next(md.disasm(ham2, cpu.eip))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']): break
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f'koşu: {ki} kayıt, #{insn_say:,}; yazma: {len(tum_yazma)}, okuma: {len(cpu.okuma_log)}')

# ---- geri takip ----
KARAKTER = 0x20
HUCRE = 0x2f7102
OKUMA = cpu.okuma_log   # (insn, addr, value, eip)

def yazanlar(hucre, deger_mask=0xFFFF):
    """hücreye 'deger_mask' maskesiyle uyumlu yazan talimatlar (insn artan)"""
    out = []
    for (i2, e2, a2, n2, v2) in tum_yazma:
        if a2 <= hucre < a2 + n2 and (v2 >> (8 * (hucre - a2))) & deger_mask == (KARAKTER & deger_mask if deger_mask == 0xFFFF else KARAKTER):
            out.append((i2, e2, a2, n2, v2))
    return out

def talimat_disasm(eip):
    ham3 = img_read(eip, 16)
    ins3 = next(md.disasm(ham3, eip))
    return f'{ins3.mnemonic} {ins3.op_str}'

# zincir: her adımda yazma talimatının ÖNCEKİ 8 okumasından hücreyi bul
zincir = []
hucre, hedef_insn = HUCRE, karakter_okuma_insn
for adim in range(12):
    yaz = [y for y in yazanlar(hucre) if y[0] < hedef_insn]
    if not yaz:
        print(f'\n[ADIM {adim}] hücre {hucre:#x} için yazıcı yok — SNAPSHOT/ara-tohum kaynağı'); break
    (i2, e2, a2, n2, v2) = yaz[-1]
    tal = talimat_disasm(e2)
    zincir.append((adim, hucre, i2, e2, tal))
    print(f'[ADIM {adim}] hücre {hucre:#x} ← #{i2:,} @ {e2:#x}: {tal}')
    # yazma talimatından önceki 12 talimattaki okumalar — değeri KARAKTER olan yığın okuması
    okumalar = [o for o in OKUMA if i2 - 40 <= o[0] < i2]
    yigin_okuma = [o for o in okumalar if 0x2f6000 <= o[1] < 0x2f8000 and (o[2] & 0xFFFF) == KARAKTER]
    imaj_okuma = [o for o in okumalar if o[1] >= 0x10000000 and o[1] < 0x2f000000]
    if imaj_okuma and not yigin_okuma and any((o[2] & 0xFFFF) == KARAKTER or (o[2] & 0xFF) == KARAKTER for o in imaj_okuma):
        print(f'    ↳ İMAJ OKUMASI: {[(hex(o[1]), hex(o[2])) for o in imaj_okuma]} — ZİNCİR İMAJA ULAŞTI!')
        zincir.append((adim + 0.5, 'İMAJ', i2, e2, str([(hex(o[1]), hex(o[2])) for o in imaj_okuma])))
        break
    if not yigin_okuma:
        print(f'    ↳ yığın okuması yok — okumalar: {[(hex(o[1]), hex(o[2])) for o in okumalar]}')
        break
    # kaynak hücre: son yığın okuması
    o = yigin_okuma[-1]
    print(f'    ↳ kaynak okuma: [{o[1]:#x}] = {o[2]:#x} @ {e2:#x}')
    if o[2] & 0xFFFF != KARAKTER:
        print(f'    ↳ değer uyuşmazlığı (okunan {o[2] & 0xFFFF:#x} ≠ {KARAKTER:#x}) — başka okuma denenmeli')
    hucre, hedef_insn = o[1], i2

json.dump({'zincir': [(a, (h if isinstance(h, str) else hex(h)), i, hex(e), t) for (a, h, i, e, t) in zincir]},
          open('/home/z/my-project/work/v380/v381_1o_zincir.json','w'), indent=1)
