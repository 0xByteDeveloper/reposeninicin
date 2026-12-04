#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-4b: SING verdict adaylarını SIKI filtrele:
(a) yazmaçlardan biri w'nin ADRESİNE işaret ediyor mu? ([reg] == w — MOB deseni:
    esi=0x10615b63 → [esi]=w). (b) Δk_sing == Δk_MOB (0x8a231d78) aile testi.
"""
import json, struct

SP = open('/home/z/my-project/work/binaries/Singularity_final.dll', 'rb').read()
BASE = 0x10000000
M = 0xFFFFFFFF
UZ2_VA, UZ2_RA, UZ2_RSZ = 0x506000, 0xc00, 0x6f0200
def dword_at(va):
    rva = va - BASE
    if UZ2_VA <= rva < UZ2_VA + UZ2_RSZ:
        return int.from_bytes(SP[UZ2_RA + rva - UZ2_VA:UZ2_RA + rva - UZ2_VA + 4], 'little')
    return None

def ror1(x): return ((x >> 1) | (x << 31)) & M
C_MOB = 0x4b994f98
DK_MOB = 0x8a231d78

d = json.load(open('/home/z/my-project/work/v380/v401_sing_deger_akisi.json'))
hitler = d['hitler']
print(f"aday havuzu: {len(hitler)}")

sklar = []
for h in hitler:
    insn, addr, op, rsol, R, rk, k, ws, Ss, kds, dks = h
    w, S, kd, dk = int(ws, 16), int(Ss, 16), int(kds, 16), int(dks, 16)
    # (a) adres-işaret filtresi: cmp_log kaydındaki yazmaçlar → [reg] == w?
    # hitler yazmaç anlık görüntüsü taşımıyor — cmp_log'dan bul
    sklar.append((insn, addr, op, rsol, R, rk, k, w, S, kd, dk))

# cmp_log'u yeniden yükle — anlık görüntülerle eşle
cmp_log = json.load(open('/home/z/my-project/work/v379/v401b_cmp_log.json'))
by_insn = {}
for kay in cmp_log:
    by_insn.setdefault(kay[0], []).append(kay)

print("\nSIKI FİLTRE (a): [reg] == w (yazmaç w-adresine işaret ediyor):")
güclü = []
for insn, addr, op, rsol, R, rk, k, w, S, kd, dk in sklar:
    for kay in by_insn.get(insn, []):
        if kay[2] != op:
            continue
        regs = kay[3]
        for rad, rv in regs.items():
            if not (0x10506000 <= rv < 0x10bf7000):
                continue
            if dword_at(rv) == w:
                güclü.append((insn, addr, op, rsol, R, rk, k, w, S, kd, dk, rad, rv))
                break
        else:
            continue
        break
print(f"  güçlü aday: {len(güclü)}")
for g in güclü[:15]:
    insn, addr, op, rsol, R, rk, k, w, S, kd, dk, rad, rv = g
    print(f"  #{insn:,} {op}: R({rsol})=0x{R:08x} k({rk})=0x{k:08x} · {rad}=0x{rv:08x} → [..]=w=0x{w:08x}")
    print(f"      S=0x{S:08x} → k_design=0x{kd:08x} · Δk_sing=0x{dk:08x}"
          f" {'  *** Δk == Δk_MOB! ***' if dk == DK_MOB else ''}")

print(f"\n(b) Δk_sing == 0x{DK_MOB:08x} (aile) testi:")
es = [g for g in sklar if g[10] == DK_MOB]
print(f"  eşleşen: {len(es)}")
for g in es[:10]:
    print(f"  #{g[0]:,} {g[2]}: R({g[3]})=0x{g[4]:08x} k({g[5]})=0x{g[6]:08x} w=0x{g[7]:08x} S=0x{g[8]:08x}")
