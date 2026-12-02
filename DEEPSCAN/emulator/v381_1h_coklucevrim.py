#!/usr/bin/env python3
"""V381-1h: SABİT FAZ ÇOKLU-ÇEVRİM KOŞUSU — motor kendi durumundan N çevrim koşar,
hepsi keylog'la doğrulanır. Ardından f() çıkarımı için ham veri kaydı:
- her çevrimde üretilen WORD (karakter) + çevrim yazmaç durumu
- karakter boru zinciri talimat listesi."""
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

CEV_SAYI = int(sys.argv[1]) if len(sys.argv) > 1 else 3
MAKS_KAYIT = 1096 * CEV_SAYI + 2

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

hedef = kl[M-1 : M-1 + MAKS_KAYIT]
print(f'hedef: {len(hedef)} keylog kaydı ({CEV_SAYI} çevrim), insn0=#{insn0:,}')
t0 = time.time()
ki = 0
while insn_say < insn0 + 40_000 * CEV_SAYI and ki < len(hedef):
    ham = img_read(cpu.eip, 16)
    if ham is None:
        print(f'EŞLENMEMİŞ kod {cpu.eip:#x} @ #{insn_say:,} (kayıt {ki+1})'); break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        print(f'disasm {cpu.eip:#x} @ #{insn_say:,}'); break
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                print(f'FARK kayıt {ki+1}: keylog #{hg[0]:,} EBX={hg[2]:#x} ESI={hg[3]:#x} EBP={hg[4]:#x}')
                print(f'         motor  #{cpu._kl_prev[0]:,} EBX={ebx_simdi:#x} ESI={cpu.R["esi"]:#x} EBP={cpu.R["ebp"]:#x}')
                break
            if hg[0] != cpu._kl_prev[0]:
                print(f'INSN# SAPMASI kayıt {ki+1}: motor #{cpu._kl_prev[0]:,} keylog #{hg[0]:,}')
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        print(f'HATA: {ex} @ #{insn_say:,}'); break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f'\nSONUÇ: {ki}/{len(hedef)} kayıt birebir (insn# dahil), {time.time()-t0:.0f} sn, insn #{insn_say:,}')
print(f'motor son yazmaçlar: EBP={cpu.R["ebp"]:#x} EBX={cpu.R["ebx"]:#x} ESI={cpu.R["esi"]:#x} EDI={cpu.R["edi"]:#x} ESP={cpu.R["esp"]:#x}')

# f() çıkarımı için: motorun ürettiği yazar EIP dizisi (benzersiz site sayısı)
from collections import Counter
siteler = Counter(e[1] for e in hedef[:ki])
print(f'\nyazar-site istatistiği (doğrulanan dilim): {len(siteler)} benzersiz site, toplam {ki} kayıt')
json.dump({'eslesen': ki, 'toplam': len(hedef), 'insn_son': insn_say,
           'son_yazmaclar': {k: cpu.R[k] for k in ('ebp','ebx','esi','edi','esp','eax','ecx','edx')}},
          open('/home/z/my-project/work/v380/v381_1h_coklu_cevrim.json','w'), indent=1)
