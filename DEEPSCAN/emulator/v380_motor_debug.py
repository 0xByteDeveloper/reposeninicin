#!/usr/bin/env python3
"""Motor hata ayıklama: ilk 40 talimatın EIP izini ring ile karşılaştır."""
import sys, re, json
sys.path.insert(0, '/home/z/my-project/scripts')
import importlib.util
spec = importlib.util.spec_from_file_location('motor', '/home/z/my-project/scripts/v380_motor.py')
# __main__ bloğunu atlamak için modül olarak yükle
motor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(motor)

# ring gerçek izi
ring = {}
for l in open('/home/z/my-project/work/v378/v378b_olay_ring.txt', errors='replace'):
    m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
    if m: ring[int(m.group(1))] = (int(m.group(2), 16), m.group(3))

yo = json.load(open('/home/z/my-project/work/v378/v378a_olay_okuma.json'))
hucre_ilk = {}
for insn, ad, v, e in yo:
    i = int(insn); a = int(ad, 16)
    if i >= 128050025 and 0x2f7058 <= a <= 0x2f710c and a not in hucre_ilk:
        hucre_ilk[a] = int(v, 16)

IV = {'ebp': 0x10bd2aab, 'ebx': 0xe9103b4b, 'esi': 0x10b87f42,
      'edi': 0x2f70fc, 'esp': 0x2f705c, 'eax': 0, 'ecx': 0, 'edx': 0,
      'insn0': 128050025}

cpu = motor.CPU()
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = IV['ebp'], IV['ebx'], IV['esi'], IV['edi'], IV['esp']
for a, v in hucre_ilk.items():
    cpu.mem_write(a, 4, v)
cpu.eip = IV['ebp']
insn_say = IV['insn0']

for adim in range(40):
    ham = motor.img_read(cpu.eip, 16)
    if ham is None:
        print(f'#{insn_say:,} EŞLENMEMİŞ {cpu.eip:#x}')
        break
    insn = next(motor.md.disasm(ham, cpu.eip))
    gercek = ring.get(insn_say)
    uyum = '✓' if gercek and gercek[0] == cpu.eip else '✗✗✗ FARKLI'
    gercek_metin = gercek[1] if gercek else '?'
    print(f'#{insn_say:,} motor={cpu.eip:#x} {insn.mnemonic} {insn.op_str!r} | ring: {gercek_metin} {uyum}')
    if gercek and gercek[0] != cpu.eip:
        print(f'   → motor kayıtları: EBX={cpu.R["ebx"]:#x} ESI={cpu.R["esi"]:#x} EDI={cpu.R["edi"]:#x} ESP={cpu.R["esp"]:#x} EBP={cpu.R["ebp"]:#x} EAX={cpu.R["eax"]:#x} ECX={cpu.R["ecx"]:#x} EDX={cpu.R["edx"]:#x}')
        break
    devam = motor.calistir(cpu, insn)
    insn_say += 1
    cpu.insn = insn_say
    if not devam:
        cpu.eip = cpu.eip & motor.M32
    else:
        cpu.eip = (insn.address + insn.size) & motor.M32
