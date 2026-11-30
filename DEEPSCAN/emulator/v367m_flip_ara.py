#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367m — TESPİT NOKTASI ARAMA (branch-flip):
  1) Temiz koşu: son 150K talimatın jcc listesini topla
  2) Her jcc'yi tek tek ters çevir → EAX TRUE olanı bul
"""
import struct, sys, time
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE, MAGIC_RET, STACK_BASE, STACK_SIZE
from unicorn import *
from unicorn.x86_const import *
from capstone import *

md = Cs(CS_ARCH_X86, CS_MODE_32)
DLL = '/home/z/my-project/download/Singularity_final.UNPACKED.dll'

JCC = {0x70,0x71,0x72,0x73,0x74,0x75,0x76,0x77,0x78,0x79,0x7A,0x7B,0x7C,0x7D,0x7E,0x7F,0x0F}

# ---- Faz 1: temiz koşu, jcc toplama ----
h = KHarness(DLL, verbose=False)
jcc_list = []
orig = h._on_code
STOP_AT = 2_469_021 - 150_000  # son 150K pencere
def collect(uc, addr, size, ud):
    if h.insn >= STOP_AT and size >= 2:
        try:
            b = bytes(uc.mem_read(addr, 2))
            if b[0] in JCC or (b[0] == 0x0F and 0x80 <= b[1] <= 0x8F):
                jcc_list.append((h.insn, addr, size))
        except: pass
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, collect)
h.run(h.pe.entry_rva, max_insn=20_000_000)
base_eax = h.uc.reg_read(UC_X86_REG_EAX)
print(f"Temiz koşu: EAX=0x{base_eax:x}, toplam {h.insn:,} insn")
print(f"Pencere içinde jcc sayısı: {len(jcc_list)}")

# benzersizleştir (aynı adres çok kez koşabilir — döngü)
uniq_addrs = sorted(set(a for _, a, _ in jcc_list))
print(f"Benzersiz jcc adresi: {len(uniq_addrs)}")

# ---- Faz 2: flip denemeleri (son 40 jcc adresi) ----
print("\nFlip denemeleri (her jcc'de bayrağı çevir):")
found = []
for jaddr in uniq_addrs[-40:]:
    h2 = KHarness(DLL, verbose=False)
    flipped = [False]
    def flipper(uc, addr, size, ud, ja=jaddr):
        if addr == ja and not flipped[0]:
            flipped[0] = True
            # ZF'yi ters çevir (jz/jnz için); diğer jcc'ler için CF/OF/SF de olabilir
            # basit yaklaşım: tüm ana bayrakları ters çevir → dal yönü değişir
            efl = uc.reg_read(UC_X86_REG_EFLAGS)
            # ZF(0x40), CF(0x1), SF(0x80), OF(0x800), PF(0x4) hepsini XOR'la
            new_efl = efl ^ 0x8C5
            uc.reg_write(UC_X86_REG_EFLAGS, new_efl)
        return h2._on_code(uc, addr, size, ud)
    h2.uc.hook_del(h2.hook_code)
    h2.uc.hook_add(UC_HOOK_CODE, flipper)
    h2.run(h2.pe.entry_rva, max_insn=20_000_000)
    eax = h2.uc.reg_read(UC_X86_REG_EAX)
    mark = " <<< TRUE!" if eax else ""
    print(f"  jcc @0x{jaddr:08x} (flip {'yapıldı' if flipped[0] else '-'}): EAX=0x{eax:08x} insn={h2.insn:,}{mark}")
    if eax:
        found.append((jaddr, eax, h2.insn))
    if len(found) >= 3:
        break

print(f"\nSONUÇ: {len(found)} jcc TRUE üretti: {[(hex(a), hex(e), i) for a,e,i in found]}")
