#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V425-0b: kancasız icount adayları — egzotik talimat sınıfları.
v424u1: 35.55M icount-birimi kancasız ilerledi (satır yok, h.insn bütçeye
eşit). Adaylar: LOCK öneki, x87, SSE, kendine-jmp, call/ret döngüsü,
string talimatları (rep test edildi — iterasyon-başına kanca ATEŞLİYOR).
Ölçüm: emu_start(count=N) sonrası kanca sayısı vs EIP/ECX durumu.
"""
from unicorn import *
from unicorn.x86_const import *

print("Aday testi: her biri count=1000 ile — kanca sayısı ve durdurulma anı\n")


def koş(ad, kod, hazir, n=1000):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0x1000, 0x4000)
    uc.mem_write(0x1000, kod)
    uc.mem_write(0x2000, b"\x01\x00\x00\x00" * 8)
    hazir(uc)
    say = [0, None]
    def kanca(u, a, s, d):
        say[0] += 1
        if say[1] is None:
            say[1] = a
    uc.hook_add(UC_HOOK_CODE, kanca)
    try:
        uc.emu_start(0x1000, 0, 0, n)
        hata = None
    except UcError as e:
        hata = str(e)
    print(f"  {ad}: kanca={say[0]} (count={n}) · EIP={uc.reg_read(UC_X86_REG_EIP):#x} "
          f"ECX={uc.reg_read(UC_X86_REG_ECX):#x}{' · HATA: ' + hata if hata else ''}")
    return say[0]


def h_none(uc):
    pass


# 1) x87 döngüsü: fild [mem]; fadd st0,st0; fistp [mem]; jmp geri
uc1 = Uc(UC_ARCH_X86, UC_MODE_32)
print("1) x87 döngüsü (fild/fadd/fistp + jmp):")
koş("x87", b"\xdb\x06\x00\x20\x00\x00"      # fild dword [0x12000]
    b"\xdc\xc0"                              # fadd st0, st0
    b"\xdb\x1e\x00\x20\x00\x00"              # fistp dword [0x12000]
    b"\xeb\xee", h_none)                     # jmp -18

# 2) SSE döngüsü
print("2) SSE döngüsü (movdqa/paddd + jmp):")
koş("sse", b"\x66\x0f\x6f\x05\x00\x20\x00\x00"   # movdqa xmm0, [0x12000]
    b"\x66\x0f\xfe\x05\x00\x20\x00\x00"           # paddd xmm0, [0x12000]
    b"\x66\x0f\x7f\x05\x00\x20\x00\x00"           # movdqa [0x12000], xmm0
    b"\xeb\xe9", h_none)                          # jmp geri

# 3) LOCK önekli döngü
print("3) LOCK önekli (lock xadd + jmp):")
koş("lock", b"\xf0\x0f\xc1\x05\x00\x20\x00\x00"   # lock xadd [0x12000], eax
    b"\xeb\xf3", h_none)

# 4) call/ret döngüsü
print("4) call/ret döngüsü:")
koş("callret", b"\xe8\x05\x00\x00\x00"       # call +5
    b"\xf4"                                   # hlt (çağıran devam — asla)
    b"\xc3"                                   # ret (hedef)
    b"\xeb\xf5", h_none)                      # jmp geri (0x1000+5+1+1+2 = 0x100b? dene)

# 5) kendine jmp (1-adres döngüsü)
print("5) kendine-jmp döngüsü:")
koş("selfjmp", b"\xeb\xfe", h_none)

# 6) int döngüsü (olay kancasız istisna — Unicorn davranışı)
print("6) int3 döngüsü (istisna — kanca davranışı):")
koş("int3", b"\xcc\xeb\xfc", h_none)

print("\nSONUÇ: hepsi kanca=count çıkarsa kancasız icount bu sınıflardan değil.")
