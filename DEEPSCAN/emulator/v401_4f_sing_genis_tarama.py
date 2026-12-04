#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-4f: SING verdict avı — GENİŞ w-havuzu (tüm imaj, hizasız) + aile-C.
Ek filtre: (a) hit anında herhangi bir yazmaç w'nin ADRESİNE işaret ediyorsa
([reg]==w) GÜÇLÜ aday; (b) Δk_sing == 0x8a231d78 aile testi."""
import json, struct
import numpy as np

SP = open('/home/z/my-project/work/binaries/Singularity_final.dll', 'rb').read()
BASE = 0x10000000
M = 0xFFFFFFFF
pe = struct.unpack_from('<I', SP, 0x3C)[0]
ns = struct.unpack_from('<H', SP, pe + 6)[0]
opt = struct.unpack_from('<H', SP, pe + 20)[0]
st0 = pe + 24 + opt
SS = [(SP[st0+40*k:st0+40*k+8].decode(errors='replace').rstrip('\x00'),
       *struct.unpack_from('<IIII', SP, st0 + 40*k + 8)) for k in range(ns)]
# tüm imaj bellek düzeni (RSZ>0 bölümler + PE başlık)
img = bytearray(0xC03000)
img[0:0x400] = SP[:0x400]
for nm, vsz, sva, rsz, ra in SS:
    if rsz > 0:
        lo, hi = sva, min(sva + max(vsz, rsz), 0xC03000)
        img[lo:hi] = SP[ra:ra+(hi-lo)][:hi-lo]
arr = np.frombuffer(bytes(img), dtype=np.uint8)
nmax = len(arr) - 3
deger = (arr[0:nmax].astype(np.uint64) | arr[1:nmax+1].astype(np.uint64) << 8 |
         arr[2:nmax+2].astype(np.uint64) << 16 | arr[3:nmax+3].astype(np.uint64) << 24)
havuz = np.unique(deger)
havuz_set = set(int(x) for x in havuz)
print(f"w-havuzu (tüm imaj, hizasız): {len(havuz):,} tekil")

def dword_at(va):
    o = va - BASE
    if 0 <= o <= len(img) - 4:
        return int.from_bytes(img[o:o+4], 'little')
    return None
def ror1(x): return ((x >> 1) | (x << 31)) & M
C_MOB, DK_MOB = 0x4b994f98, 0x8a231d78

cmp_log = json.load(open('/home/z/my-project/work/v379/v401b_cmp_log.json'))
print(f"cmp kaydı: {len(cmp_log):,}")
hitler, guclu, aile = [], [], []
for kay in cmp_log:
    insn, addr, op, regs = kay[0], kay[1], kay[2], kay[3]
    parca = op.split()
    if parca[0] not in ('cmp', 'test') or ',' not in op: continue
    sol, sag = [x.strip() for x in ' '.join(parca[1:]).split(',', 1)]
    if not sag.startswith('0x'): continue
    try: S = int(sag, 16)
    except ValueError: continue
    if S < 0x10000: continue
    ri = {'eax': 'EAX', 'ebx': 'EBX', 'ecx': 'ECX', 'edx': 'EDX', 'esi': 'ESI',
          'edi': 'EDI', 'ebp': 'EBP', 'esp': 'ESP'}.get(sol.lower())
    if ri is None: continue
    R = regs[ri]
    for ka in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP'):
        k = regs[ka]
        if k == R or k == 0: continue
        w = ((ror1(~R & M) + C_MOB) & M) ^ k
        if w in havuz_set:
            kd = (w ^ (ror1(~S & M) + C_MOB)) & M
            dk = k ^ kd
            hitler.append((insn, addr, op, sol.lower(), R, ka.lower(), k, w, S, kd, dk, regs))
            if dk == DK_MOB:
                aile.append(hitler[-1])
            # güçlü: bir yazmaç w adresine işaret ediyor
            for rad in ('ESI', 'EDI', 'EBP', 'EBX', 'EAX', 'ECX', 'EDX'):
                rv = regs[rad]
                if 0x10000000 <= rv < 0x10c03000 and dword_at(rv) == w:
                    guclu.append((insn, addr, op, sol.lower(), R, ka.lower(), k, w, S, kd, dk, rad, rv))
                    break
print(f"hit: {len(hitler)} · güçlü ([reg]==w): {len(guclu)} · Δk==MOB: {len(aile)}")
for g in guclu[:10]:
    insn, addr, op, rs, R, rk, k, w, S, kd, dk, rad, rv = g
    print(f"  GÜÇLÜ #{insn:,} {op}: R({rs})=0x{R:08x} k({rk})=0x{k:08x} · {rad}=0x{rv:08x} → [..]=w=0x{w:08x}")
    print(f"       S=0x{S:08x} k_design=0x{kd:08x} Δk_sing=0x{dk:08x}")
for a in aile[:6]:
    insn, addr, op, rs, R, rk, k, w, S, kd, dk, regs = a
    print(f"  AİLE-Δk #{insn:,} {op}: R({rs})=0x{R:08x} k({rk})=0x{k:08x} w=0x{w:08x} S=0x{S:08x} k_design=0x{kd:08x}")
json.dump([(h[0], h[1], h[2], h[3], hex(h[4]), h[5], hex(h[6]), hex(h[7]), hex(h[8]), hex(h[9]), hex(h[10]))
           for h in hitler], open('/home/z/my-project/work/v380/v401_sing_verdict_hitler.json', 'w'))
