#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V372 ön-test: Unicorn'ta SYSENTER INSN hook + int3 INTR hook çalışıyor mu?"""
from unicorn import *
from unicorn.x86_const import *

# --- Test 1: int3 → UC_HOOK_INTR ---
uc = Uc(UC_ARCH_X86, UC_MODE_32)
uc.mem_map(0x1000, 0x1000)
uc.mem_write(0x1000, b'\xCC\xC3')  # int3; ret
gelen = []
def intr(uc, intno, ud):
    gelen.append(intno)
    print(f"[INTR] intno={intno}")
    # EIP'yi int3'ten sonra ata (int3 = 1 bayt)
    eip = uc.reg_read(UC_X86_REG_EIP)
    uc.reg_write(UC_X86_REG_EIP, eip + 1)
uc.hook_add(UC_HOOK_INTR, intr)
try:
    uc.emu_start(0x1000, 0x1002, 0, 100)
    print("int3 testi: temiz bitti, gelen:", gelen)
except UcError as e:
    print("int3 testi HATA:", e, "gelen:", gelen)

# --- Test 2: sysenter → UC_HOOK_INSN (UC_X86_INS_SYSENTER) ---
uc2 = Uc(UC_ARCH_X86, UC_MODE_32)
uc2.mem_map(0x1000, 0x1000)
# mov edx, esp (8B D4) ; sysenter (0F 34) ; ret (C3)
uc2.mem_write(0x1000, b'\x8B\xD4\x0F\x34\xC3')
sysenter_yakalandi = []
def insn_cb(uc, ud):
    sysenter_yakalandi.append(uc.reg_read(UC_X86_REG_EIP))
    print(f"[SYSENTER] yakalandı @0x{uc.reg_read(UC_X86_REG_EIP):x} EAX=0x{uc.reg_read(UC_X86_REG_EAX):x}")
    uc.reg_write(UC_X86_REG_EIP, uc.reg_read(UC_X86_REG_EIP) + 2)  # sysenter'ı atla
try:
    uc2.hook_add(UC_HOOK_INSN, insn_cb, None, 1, 0, UC_X86_INS_SYSENTER)
    uc2.emu_start(0x1000, 0x1004, 0, 100)
    print("sysenter testi: temiz bitti, yakalanan:", [hex(x) for x in sysenter_yakalandi])
except UcError as e:
    print("sysenter testi HATA:", e, "yakalanan:", sysenter_yakalandi)

# --- Test 3: syscall (x86 modda) ---
uc3 = Uc(UC_ARCH_X86, UC_MODE_32)
uc3.mem_map(0x1000, 0x1000)
uc3.mem_write(0x1000, b'\x0F\x05\xC3')
sc = []
def sc_cb(uc, ud):
    sc.append(1)
    uc.reg_write(UC_X86_REG_EIP, uc.reg_read(UC_X86_REG_EIP) + 2)
try:
    uc3.hook_add(UC_HOOK_INSN, sc_cb, None, 1, 0, UC_X86_INS_SYSCALL)
    uc3.emu_start(0x1000, 0x1003, 0, 100)
    print("syscall(x86) testi: OK", sc)
except UcError as e:
    print("syscall(x86) testi HATA:", e)
