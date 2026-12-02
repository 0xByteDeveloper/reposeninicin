#!/usr/bin/env python3
"""V381-1j: TAM SABİT FAZ KOŞUSU — motor ~96 çevrim koşar, her çevrimden
(enc_word, char_word) çifti toplar; çıktı dizesini write-log kuyruğu ve
V380 stack-dump mesajıyla karşılaştırır. K = enc_low ^ char deseni araştırılır."""
import sys, json, importlib.util, time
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

# sabit faz sonu: #127.4M civarı (faz haritası) — insn bütçesi
MAKS_INSN = 127_450_000 - insn0
MAKS_KAYIT = 1096 * 100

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

# yazma hook — karakter yazmaları (eip 0x10789d5a) + şifreli okuma yakalama
GERCEK_MW = CPU.mem_write
karakterler = []   # (insn, addr, val)
def mw_hook(self, addr, n, v):
    if self.eip == 0x10789d5a and n == 2:
        karakterler.append((self.insn + 1, addr, v))
    GERCEK_MW(self, addr, n, v)
CPU.mem_write = mw_hook

hedef = kl[M-1 : M-1 + MAKS_KAYIT]
ki = 0
t0 = time.time()
hata = None
while insn_say < insn0 + MAKS_INSN and ki < len(hedef):
    ham = img_read(cpu.eip, 16)
    if ham is None: hata = f'EŞLENMEMİŞ kod {cpu.eip:#x} @ #{insn_say:,} (kayıt {ki+1})'; break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration: hata = f'disasm {cpu.eip:#x}'; break
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                hata = f'FARK kayıt {ki+1}: keylog #{hg[0]:,} EBX={hg[2]:#x} vs motor EBX={ebx_simdi:#x}'
                break
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex: hata = f'{ex} @ #{insn_say:,}'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

dt = time.time() - t0
print(f'{ki}/{len(hedef)} kayıt birebir ({dt:.0f} sn, insn #{insn_say:,})' + (f' — DURDU: {hata}' if hata else ''))

# karakter dizesi
s = ''.join(chr(v) if 32 <= v < 127 else f'\\x{v:02x}' for (_, _, v) in karakterler)
print(f'\n=== MOTOR ÜRETTİĞİ DİZE ({len(karakterler)} karakter) ===')
print(repr(s))

# write-log gerçek karakter kuyruğu (eip 0x10789d5a)
gercek = [(w[0], int(w[1],16), int(w[3],16)) for w in yo if w[4] == '0x10789d5a' and w[2] == 2]
print(f'\n=== WRITE-LOG KUYRUĞU ({len(gercek)} karakter) ===')
gs = ''.join(chr(v) if 32 <= v < 127 else f'\\x{v:02x}' for (_, _, v) in gercek)
print(repr(gs))

# karşılaştırma (write-log insn aralığı motorun kapsadığı aralıkta)
mo_kume = {(i, a, v) for (i, a, v) in karakterler}
esles = sum(1 for g in gercek if insn0 <= g[0] < insn_say and g in mo_kume)
top = sum(1 for g in gercek if insn0 <= g[0] < insn_say)
print(f'\nwrite-log kuyruk kapsamı içinde birebir: {esles}/{top}')

# (enc, char) çiftleri: şifreli okuma 0x105e51dc/0x105c0ed0 eip'li, 0x10ba4c69+ adresli
sifreli_okuma = [(i, a, v) for (i, a, v, e) in cpu.okuma_log
                 if e in (0x105e51dc, 0x105c0ed0) and 0x10ba4c69 <= a < 0x10ba4e69]
print(f'\nşifreli okuma sayısı: {len(sifreli_okuma)} (benzersiz adres {len(set(a for _,a,_ in sifreli_okuma))})')
# hizala: her karakter yazmasından önceki SON şifreli okuma
ciftler = []
son_okuma = None
si = 0
for (i, a, v) in karakterler:
    while si < len(sifreli_okuma) and sifreli_okuma[si][0] < i:
        son_okuma = sifreli_okuma[si]; si += 1
    ciftler.append({'char_insn': i, 'hedef': a, 'char': v,
                    'enc': son_okuma[2] if son_okuma else None,
                    'enc_addr': son_okuma[1] if son_okuma else None})
print('\nilk 30 (enc → char):')
for c in ciftler[:30]:
    if c['enc'] is None: continue
    poz = (c['enc_addr'] - 0x10ba4c69) // 2
    e, ch = c['enc'], c['char']
    K = (e & 0xFF) ^ ch
    print(f"  poz={poz}  enc={e:#06x} → char={ch:#04x} ('{chr(ch) if 32<=ch<127 else '?'}')  K={K:#04x}")

json.dump({'karakterler': karakterler, 'ciftler': ciftler, 'eslesen_kayit': ki, 'hata': hata},
          open('/home/z/my-project/work/v380/v381_1j_tamfaz.json','w'))
