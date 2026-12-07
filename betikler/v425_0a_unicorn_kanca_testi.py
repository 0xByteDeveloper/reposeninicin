#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V425-0a: Unicorn 2.1.4 kanca ateşleme diyagnostiği.
SORU: v424u1'de h.insn=97.1M ama iz satırı 61.5M — 35.55M talimat kancasız
koştu. Mekanizma adayları: (1) REP-önekli talimat: kanca 1 kez, sayı N?
(2) jmp far 0x33: (HG) 32-bit modda ne olur? (3) icount (emu_start count)
kanca çağrısından mı sayar?
Yöntem: minimal Uc örnekleri — kanca sayacı vs icount vs beklenen.
"""
from unicorn import *
from unicorn.x86_const import *
import struct

import unicorn as _uc
print(f"Unicorn sürümü: {_uc.__version__}")


def test_rep():
    print("\n=== TEST 1: rep movsb — kanca vs icount ===")
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0x1000, 0x2000)
    # kod: f3 a4 (rep movsb)
    uc.mem_write(0x1000, b"\xf3\xa4")
    # kaynak/hedef
    uc.mem_write(0x2000, b"\x41" * 64)
    uc.reg_write(UC_X86_REG_ESI, 0x2000)
    uc.reg_write(UC_X86_REG_EDI, 0x2400)
    uc.reg_write(UC_X86_REG_ECX, 64)
    say = [0]
    uc.hook_add(UC_HOOK_CODE, lambda u, a, s, d: say.__setitem__(0, say[0] + 1))
    try:
        uc.emu_start(0x1000, 0x1000 + 2, 0, 1000)
    except UcError as e:
        print("  hata:", e)
    print(f"  ECX=64 rep movsb: kanca={say[0]} (1 beklenir — talimat başına)")
    print(f"  kalan ECX={uc.reg_read(UC_X86_REG_ECX)} (0 = tamamlandı)")
    print(f"  kopyalanan: {bytes(uc.mem_read(0x2400, 8)).hex()}")


def test_rep_count():
    print("\n=== TEST 2: emu_start count — REP iterasyonu mu talimat mı? ===")
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0x1000, 0x2000)
    # kod: f3 a4 (rep movsb) sonra 90 (nop) x4
    uc.mem_write(0x1000, b"\xf3\xa4" + b"\x90" * 8)
    uc.mem_write(0x2000, b"\x41" * 64)
    uc.reg_write(UC_X86_REG_ESI, 0x2000)
    uc.reg_write(UC_X86_REG_EDI, 0x2400)
    uc.reg_write(UC_X86_REG_ECX, 64)
    say = [0]
    uc.hook_add(UC_HOOK_CODE, lambda u, a, s, d: say.__setitem__(0, say[0] + 1))
    # count=5: eğer iterasyon sayılıyorsa 5 iterasyon (ECX 59 kalır);
    # talimat sayılıyorsa 5 talimat (rep 1 talimat: ECX=0, 4 nop)
    try:
        uc.emu_start(0x1000, 0, 0, 5)
    except UcError as e:
        print("  hata:", e)
    print(f"  count=5 durduktan sonra: kanca={say[0]} · kalan ECX={uc.reg_read(UC_X86_REG_ECX)}")
    print(f"  EIP={uc.reg_read(UC_X86_REG_EIP):#x} (0x1002=rep bitti)")


def test_farjmp():
    print("\n=== TEST 3: jmp far 0x33:0x1000 — 32-bit modda? ===")
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0x1000, 0x2000)
    # jmp far 0x0033:0x00001000 — EA 00 10 00 00 33 00
    uc.mem_write(0x1000, b"\xea\x00\x10\x00\x00\x33\x00")
    uc.mem_write(0x1100, b"\x90" * 4)
    olaylar = []
    uc.hook_add(UC_HOOK_CODE, lambda u, a, s, d: olaylar.append((a, s)))
    try:
        uc.emu_start(0x1000, 0, 0, 20)
        print("  emu_start normal döndü")
    except UcError as e:
        print(f"  UcError: {e} (errno={e.errno})")
    print(f"  kanca olayları: {olaylar[:6]}")
    print(f"  EIP={uc.reg_read(UC_X86_REG_EIP):#x}")


def test_farjmp_gdt():
    print("\n=== TEST 4: far jmp — GDT tanımlı 64-bit kod segmentiyle ===")
    # QEMU kullanıcı modunda far jmp selector yüklemesi genelde #GP verir;
    # ama Unicorn'ın GDT'si yok — TEST 3'ün sonucuna bak.
    test_farjmp()


if __name__ == "__main__":
    test_rep()
    test_rep_count()
    test_farjmp()
