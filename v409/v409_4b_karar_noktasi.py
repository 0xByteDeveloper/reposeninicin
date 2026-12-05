#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-4b: Karar noktası 0x1076d2d6 (ja ×58 alınmış) bağlamı + dispatch
noktalarının envanteri + uyuşmazlık sınıflandırmasının rafine edilmesi."""
import json
import struct
from collections import Counter
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
d = open(DLL, 'rb').read()
e_lfanew = struct.unpack_from('<I', d, 0x3c)[0]
nsec = struct.unpack_from('<H', d, e_lfanew + 6)[0]
opt_sz = struct.unpack_from('<H', d, e_lfanew + 20)[0]
secs = []
off = e_lfanew + 24 + opt_sz
for i in range(nsec):
    nm = d[off:off+8].rstrip(b'\0').decode('latin1')
    vsz, va, rsz, ro = struct.unpack_from('<IIII', d, off + 8)
    secs.append((nm, va, max(vsz, rsz), ro, rsz))
    off += 40

def bayt(a, n=64):
    r = a - BASE
    for nm, va, sz, ro, rsz in secs:
        if va <= r < va + sz:
            o = ro + (r - va)
            return d[o:o+n] if o < len(d) else b''
    return b''

md = Cs(CS_ARCH_X86, CS_MODE_32)

# --- 0x1076d2d6 bağlamı: önceki 12 talimat ---
print('=== 0x1076d2d6 ÇEVRESİ (statik) ===')
bas = 0x1076d2b0
for ins in md.disasm(bayt(bas), bas):
    isaret = ' <<< ja (58× alınmış)' if ins.address == 0x1076d2d6 else ''
    print(f'  0x{ins.address:08x}  {ins.mnemonic:<8} {ins.op_str}{isaret}')
    if ins.address >= 0x1076d2e0:
        break

# ja hedefi nereye?
by = bayt(0x1076d2d6)
ins = next(md.disasm(by, 0x1076d2d6))
print(f'\nja operand: {ins.op_str}')

# --- izde ja anındaki yazmaçlar ---
iz = json.load(open('/home/z/my-project/work/v387/v408k2_izp_iz.json'))
def R(x):
    return int(x, 16) if isinstance(x, str) else x
ja_anlari = [q for q in iz if R(q[1]) == 0x1076d2d6]
print(f'\nizde ja anı: {len(ja_anlari)}')
for q in ja_anlari[:6] + ja_anlari[-3:]:
    print(f'  #{q[0]:>7} eax={q[2]} ebx={q[3]} ecx={q[4]} edx={q[5]} esi={q[6]} edi={q[7]} ebp={q[8]} esp={q[9]}')

# ja'dan önceki kayıt (cmp/test anındaki yazmaçlar) — ja anındaki CMP çifti
insno = {q[0]: i for i, q in enumerate(iz)}
print('\n=== DISPATCH (jmp reg) NOKTALARI ===')
disp = []
for i in range(len(iz) - 1):
    q, w = iz[i], iz[i + 1]
    e1, e2 = R(q[1]), R(w[1])
    ins = next(md.disasm(bayt(e1), e1), None)
    if ins and ins.mnemonic == 'jmp' and ins.op_str[0] in 'eE':
        disp.append((q, w, ins.op_str))
print(f'dispatch sayısı: {len(disp)}')
opsc = Counter(x[2] for x in disp)
print('jmp operandları:', dict(opsc))
for q, w, ops in disp[:8]:
    print(f'  #{q[0]:>7} 0x{R(q[1]):08x} jmp {ops} → 0x{R(w[1]):08x} '
          f'(esi={q[6]} edi={q[7]})')

# --- 'kesinti' geçişleri (sınıflandırılmamış) ---
print('\n=== SINIFLANDIRILAMAYAN GEÇİŞLER ===')
for i in range(len(iz) - 1):
    q, w = iz[i], iz[i + 1]
    e1, e2 = R(q[1]), R(w[1])
    ins = next(md.disasm(bayt(e1), e1), None) if bayt(e1) else None
    if ins is None:
        print(f'  #{q[0]} 0x{e1:08x} → 0x{e2:08x} (kod çözülemedi)')
        continue
    m = ins.mnemonic
    if m in ('jmp', 'call', 'ret') or m.startswith('j') or m.startswith('loop'):
        continue
    if e1 + ins.size == e2:
        continue
    print(f'  #{q[0]} 0x{e1:08x} {m} {ins.op_str} (uzun {ins.size}) → 0x{e2:08x}')
