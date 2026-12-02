#!/usr/bin/env python3
"""V381-1c: insn0→yazar iz dökümü — hangi registerler yazar talimatına kadar
değişmiyor (junk IV) ve yazar 0x10bcb66d'nin boru girdisi ne?"""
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

# tohum (1b ile aynı)
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin','rb').read()[sOfs:sOfs+sSz]
cpu = CPU()
for i, b in enumerate(snap):
    if b: cpu.mem[0x2f6000+i] = b
for w in yo:
    if sInsn < w[0] < insn0:
        adr, sz, val = int(w[1],16), w[2], int(w[3],16)
        for k2 in range(sz): cpu.mem[adr+k2] = (val >> (8*k2)) & 0xFF

cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = kOnce2[4], kOnce2[2], kOnce2[3], 0x10b86630, 0x2f705c
cpu.R['eax'] = cpu.R['ecx'] = cpu.R['edx'] = 0
cpu.eip = EIP0
cpu._kl_last = kOnce2[2]
insn_say = insn0

# iz dökümü: yazar talimatına (0x10bcb66d) kadar — JUNK işaretle
yazilan = set()
print(f'--- iz #{insn0:,} → yazar 0x10bcb66d ---')
while insn_say < insn0 + 60:
    ham = img_read(cpu.eip, 16)
    insn = next(md.disasm(ham, cpu.eip))
    # hangi registerleri yazıyor (kaba)
    mn, par = m.parcala(insn)
    yazanlar = []
    for p in par[:1]:
        for r in ['eax','ebx','ecx','edx','esi','edi','ebp','esp','al','ah','bl','bh','cl','ch','dl','dh','ax','bx','cx','dx']:
            if p == r: yazanlar.append(r)
    marker = ' ← YAZAR' if insn.address == 0x10bcb66d else ''
    print(f'#{insn_say:,} {insn.address:#x}: {mn} {insn.op_str}   [regs önce: eax={cpu.R["eax"]:#x} ecx={cpu.R["ecx"]:#x} edx={cpu.R["edx"]:#x}]{marker}')
    if insn.address == 0x10bcb66d:
        print(f'\n  yazar ÖNCESİ EBX={cpu.R["ebx"]:#x} EAX={cpu.R["eax"]:#x} ECX={cpu.R["ecx"]:#x} EDX={cpu.R["edx"]:#x}')
        hedef_k = kl[M-1]
        print(f'  keylog hedef yeniEBX={hedef_k[2]:#x} → gereken işlem farkı: {hedef_k[2] ^ cpu.R["ebx"]:#x}')
        break
    for r in yazanlar: yazilan.add(r)
    devam = calistir(cpu, insn)
    insn_say += 1
    cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

print(f'\nyazardan önce yazılan registerler: {sorted(yazilan)}')
print('yazilmayan (IV junk taşıyıcıları): eax, ecx, edx hepsi mi?')
