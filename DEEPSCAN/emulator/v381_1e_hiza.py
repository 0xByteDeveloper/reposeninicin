#!/usr/bin/env python3
"""V381-1e: insn# hizası — motor kayıtlarının insn#'lerini keylog ile karşılaştır,
ilk sapma noktasını bul (değerler birebir olsa bile insn# sapması yol ayrımını ele verir)."""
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
cpu = CPU()
for i, b in enumerate(snap):
    if b: cpu.mem[0x2f6000+i] = b
for w in yo:
    if sInsn < w[0] < insn0:
        adr, sz, val = int(w[1],16), w[2], int(w[3],16)
        for k2 in range(sz): cpu.mem[adr+k2] = (val >> (8*k2)) & 0xFF

cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = kOnce2[4], kOnce2[2], kOnce2[3], 0x10b86628, 0x2f705c
cpu.R['eax'] = cpu.R['ecx'] = cpu.R['edx'] = 0
cpu.eip = EIP0
cpu._kl_last = kOnce2[2]
insn_say = insn0

hedef = kl[M-1 : M+30]
iz = []   # (insn_say, eip, mnemonic) — sapma noktası analizi için
ilk_insn_sapma = None
ki = 0    # keylog kayıt indeksi
while insn_say < insn0 + 45_000 and ki < len(hedef):
    ham = img_read(cpu.eip, 16)
    insn = next(md.disasm(ham, cpu.eip))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            cpu.yazar_log.append((cpu._kl_prev[0], cpu._kl_prev[1], ebx_simdi, cpu.R['esi'], cpu.R['ebp']))
            # insn# hizası kontrolü
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) == (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                if cpu._kl_prev[0] != hg[0] and ilk_insn_sapma is None:
                    ilk_insn_sapma = (ki, cpu._kl_prev[0], hg)
            else:
                print(f'DEĞER FARKI kayıt {ki+1}: motor EBX={ebx_simdi:#x} ESI={cpu.R["esi"]:#x} EBP={cpu.R["ebp"]:#x} (#{cpu._kl_prev[0]:,})')
                print(f'                  keylog EBX={hg[2]:#x} ESI={hg[3]:#x} EBP={hg[4]:#x} (#{hg[0]:,})')
                break
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    iz.append((insn_say, cpu.eip, insn.mnemonic + ' ' + insn.op_str))
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f'\nüretilen kayıt: {ki}/{len(hedef)}, insn #{insn_say:,}')
if ilk_insn_sapma:
    ki2, mo_insn, hg = ilk_insn_sapma
    print(f'İLK İNSN# SAPMASI: kayıt {ki2+1} — motor #{mo_insn:,} keylog #{hg[0]:,} (fark {mo_insn-hg[0]:+,})')
    # sapma anındaki iz (motor): mo_insn civarındaki talimatlar
    print('\nmotor izi sapma civarı:')
    for (i2, e2, s2) in iz:
        if mo_insn - 8 <= i2 <= mo_insn + 2:
            print(f'  #{i2:,} {e2:#x}: {s2}')
    # keylog kayıt ki2-1 ve ki2 yazar insn# arasındaki hedef aralık
    hOnce = hedef[ki2-1][0]; hSimdi = hg[0]
    print(f'\nkeylog: kayıt {ki2} yazar #{hOnce:,} → kayıt {ki2+1} yazar #{hSimdi:,} ({hSimdi-hOnce} insn arası)')
else:
    print('insn# hizası: sapma yok (kayıtlar insn# dahil birebir)')

json.dump({'uretilen': ki, 'ilk_insn_sapma': ilk_insn_sapma},
          open('/home/z/my-project/work/v380/v381_1e_sonuc.json','w'))
