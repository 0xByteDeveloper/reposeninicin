#!/usr/bin/env python3
"""V381-2: GÖREV 2 — hash2 döngüsü (0x10bca97f) motor üretimi.
V380 motor koşusu (kuyruk yürüyüşü + REGPATCH → verdict) yeniden koşulur;
0x10bca97f hash döngüsündeki VM-yığın (ptr,len) tüketimi loglanır ve
verdict anındaki EDX (hash2 sonucu = 0x28381adf beklenen) yakalanır."""
import sys, json, importlib.util, time
spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'
kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))

# V380 IV (kuyruk yürüyüşü): #128,050,025 dispatch (handler 0x10bd2aab)
IV = {'ebp': 0x10bd2aab, 'ebx': 0xe9103b4b, 'esi': 0x10b87f42,
      'edi': 0x2f70fc, 'esp': 0x2f705c, 'eax': 0, 'ecx': 0, 'edx': 0,
      'insn0': 128050025}
bayt_tohum = {}
okumalar = sorted(((int(i), int(a, 16), int(v, 16)) for i, a, v, e in yo
                   if int(i) >= 128050025 and 0x2f6000 <= int(a, 16) < 0x2f8000), key=lambda x: x[0])
for i, a, v in okumalar:
    for k in range(4):
        if (a + k) not in bayt_tohum:
            bayt_tohum[a + k] = (v >> (8 * k)) & 0xFF

cpu = CPU()
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = IV['ebp'], IV['ebx'], IV['esi'], IV['edi'], IV['esp']
cpu.R['eax'], cpu.R['ecx'], cpu.R['edx'] = 0, 0, 0
for a, v in bayt_tohum.items():
    cpu.mem[a] = v & 0xFF
cpu.eip = IV['ebp']
cpu._kl_last = IV['ebx']
insn_say = IV['insn0']

REGPATCH = (128066700, 'ebx', 0x8a231d78)
hash_log = []       # (insn, ptr, len) — 0x10bca97f çevresinde (ptr,len) çiftleri
verdict_edx = None
hedef = kl[1:]
ki = 0
hata = None
t0 = time.time()
while insn_say < IV['insn0'] + 120_000 and ki < len(hedef) + 5:
    if insn_say == REGPATCH[0]:
        cpu.R['ebx'] = (cpu.R['ebx'] ^ REGPATCH[2]) & M32
    ham = img_read(cpu.eip, 16)
    if ham is None: hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,}'; break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration: hata = f'disasm {cpu.eip:#x}'; break
    # hash döngüsü bölgesi: 0x10bca97f civarı (ptr,len) okumaları
    if 0x10bca900 <= insn.address <= 0x10bcaa00:
        # [0x2f7100] (ptr) ve [0x2f7104] (len) okumalarını yakala
        for par_ad in ('[ebp]', 'dword ptr [ebp]'):
            pass
        hash_log.append((insn_say, cpu.eip, insn.mnemonic + ' ' + insn.op_str,
                         cpu.R['eax'], cpu.R['ecx'], cpu.R['edx'], cpu.R['esi'], cpu.R['edi']))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            cpu.yazar_log.append((cpu._kl_prev[0], cpu._kl_prev[1], ebx_simdi, cpu.R['esi'], cpu.R['ebp']))
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex: hata = f'{ex} @ #{insn_say:,}'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    # verdict: el-sıkışma dispatch'ine ulaşınca dur (V380: 0x042bb869)
    if cpu.eip == 0x042bb869:
        verdict_edx = cpu.R['edx']
        print(f'EŞLEŞME NOKTASI: el-sıkışma 0x042bb869 @ #{insn_say:,}')
        print(f'  yazmaçlar: EAX={cpu.R["eax"]:#x} EBX={cpu.R["ebx"]:#x} ECX={cpu.R["ecx"]:#x} EDX={cpu.R["edx"]:#x} ESI={cpu.R["esi"]:#x} EDI={cpu.R["edi"]:#x}')
        break

dt = time.time() - t0
eslesen = 0
for j, (mo, k2) in enumerate(zip(cpu.yazar_log, hedef)):
    if (mo[2], mo[3], mo[4]) == (k2[2], k2[3], k2[4]): eslesen += 1
print(f'\nkeylog: {eslesen}/{min(len(cpu.yazar_log), len(hedef))} birebir, insn #{insn_say:,} ({dt:.0f} sn)')
if hata: print('HATA:', hata)
print(f'hash bölgesi iz kaydı: {len(hash_log)} talimat')
print(f'\nVERDICT EDX = {verdict_edx:#x}' if verdict_edx is not None else 'verdict EDX yakalanamadı')
print(f'beklenen hash2 EDX = 0x28381adf — {"✓ ÜRETİLDİ" if verdict_edx == 0x28381adf else "✗ farklı"}')

# hash döngüsü (ptr,len) tüketimi: 0x2f7100/0x2f7104 okuma desenleri
ptr_okuma = [(i, e, r) for (i, e, s, ea, ec, ed, esi, edi) in hash_log]  # basit — iz dökümü ayrıca
print('\nhash bölgesi ilk 12 iz:')
for (i2, e2, s2, ea, ec, ed, esi, edi) in hash_log[:12]:
    print(f'  #{i2:,} {e2:#x}: {s2}  [eax={ea:#x} ecx={ec:#x} edx={ed:#x} esi={esi:#x} edi={edi:#x}]')
