#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-4b: ROL/ROR/RCL/RCR — SAYI ≡ 0 (mod genişlik) CF SEMANTİĞİ (motor #12 adayı).

V420-4a sapma kökü: #123,339 `ror al, cl` (al=0x0b, cl=0x38 → maskeli sayı 24,
efektif 24%8=0) sonrası #123,341 `rcl eax,0xf0` izde CF=0 ile çalıştı; motor
CF'i koruyordu (önceki add'in CF=1'i taşıyordu) → sapma.
Hipotez: QEMU, maskeli-sayı ≠ 0 ama efektif döndürme 0 olduğunda bile CF yazar
(muhtemelen CF = sonucun/girdinin bir biti). Ölçüm matrisi:
  ROL/ROR × (8/16/32-bit) × sayı ∈ {8,16,24,32, 8k koleksiyonu} × CF_giriş ∈ {0,1}
  + RCL/RCR sayı ≡ 0 (mod genişlik+1) durumları
  + doğrulama: #123,339 birebir (al=0x0b, cl=0x38, CF_giriş=1 → iz CF_çıkış=0)
"""
import sys
from unicorn import *
from unicorn.x86_const import *

KOD = 0x40000000
CF = 1


def kos(kod, regs, eflags):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(KOD, 0x1000)
    uc.mem_write(KOD, kod + b'\x90' * 8)
    for r, v in regs.items():
        uc.reg_write(getattr(sys.modules['unicorn.x86_const'],
                             f'UC_X86_REG_{r.upper()}'), v)
    uc.reg_write(UC_X86_REG_EFLAGS, eflags)
    uc.emu_start(KOD, KOD + len(kod), count=1)
    return uc


def olc(mn_hex, regs, eflags, reg_oku, maske):
    uc = kos(mn_hex, regs, eflags)
    ef = uc.reg_read(UC_X86_REG_EFLAGS)
    return (uc.reg_read(getattr(sys.modules['unicorn.x86_const'],
                                f'UC_X86_REG_{reg_oku.upper()}')) & maske,
            1 if ef & CF else 0)


print('=== A) ROR 8-bit: sayı = 8k (efektif 0) — CF yazılıyor mu? ===')
print(f'{"al":>4} {"cl":>4} {"CF_g":>4} {"al_ç":>4} {"CF_ç":>4}')
for al in (0x0b, 0xff, 0x80, 0x01):
    for cl in (0x08, 0x10, 0x18, 0x20, 0x28, 0x38):    # 8,16,24,32,40,56
        for cf_g in (0, 1):
            ef = 0x202 | (CF if cf_g else 0)
            # ror al, cl = D0 C8
            al_c, cf_c = olc(bytes([0xd0, 0xc8]), {'eax': al, 'ecx': cl}, ef,
                             'eax', 0xFF)
            if cf_g == 1:      # sadece CF_giriş=1 satırları yazdır (kısa)
                print(f'{al:4x} {cl:4x} {cf_g:4d} {al_c:4x} {cf_c:4d}')

print()
print('=== B) ROL 8-bit: sayı = 8k — CF ===')
for al in (0x0b, 0xff):
    for cl in (0x08, 0x18, 0x38):
        ef = 0x202 | CF
        al_c, cf_c = olc(bytes([0xd0, 0xc0]), {'eax': al, 'ecx': cl}, ef,
                         'eax', 0xFF)
        print(f'rol al,{cl:#04x} al={al:#04x} CF_g=1 → al={al_c:#04x} CF={cf_c}')

print()
print('=== C) ROR/ROL 16/32-bit: sayı ≡ 0 mod genişlik ===')
# ror bx, cl = 66 D3 C8? hayır: D3 /1 r16 = 66 D3 C8; rol = 66 D3 C0
for (ad, kod, reg, maske, genislik) in [
        ('ror bx,cl (16b)', bytes([0x66, 0xd3, 0xc8]), 'ebx', 0xFFFF, 16),
        ('ror eax,cl (32b)', bytes([0xd3, 0xc8]), 'eax', 0xFFFFFFFF, 32)]:
    for deger in (0x1234 if genislik == 16 else 0x12345678,):
        for cl in (genislik, genislik * 2, 0x38 if genislik == 32 else 0x10):
            ef = 0x202 | CF
            v_c, cf_c = olc(kod, {'eax' if genislik == 32 else 'ebx':
                                  deger if genislik == 32 else deger,
                                  'ecx': cl}, ef,
                            reg, maske)
            print(f'{ad} · v={deger:#x} cl={cl:#x} CF_g=1 → v={v_c:#x} CF={cf_c}')

print()
print('=== D) İZ-PİNİ doğrulama: ror al,0x38 (al=0x0b, CF_giriş=1) ===')
# tam zincir: stc; ror al, cl — CF_çıkış izin gerektirdiği gibi 0 mı?
kod = bytes([0xf9, 0xd0, 0xc8])        # stc; ror al, cl
uc = kos(kod, {'eax': 0xffa7be0b, 'ecx': 0x38}, 0x202)
ef = uc.reg_read(UC_X86_REG_EFLAGS)
al = uc.reg_read(UC_X86_REG_EAX) & 0xFF
print(f'stc; ror al,cl (cl=0x38) · al={al:#04x} · CF_çıkış={1 if ef & CF else 0} '
      f'(iz gereksinimi: CF=0 → rcl eax,0xf0 sonucu 0x000b7fd3)')

print()
print('=== E) RCL/RCR: sayı ≡ 0 (mod genişlik+1) — değer/CF ===')
# rcl eax, 0x21 → maskeli 0x21&0x1F=1... 33'e bölen sayılar maskeli uzayda: 33 yok (5-bit max 31)
# 8-bit RCL: sayı mod 9 == 0 → sayı=0x12(18)? 18&0x1F=18, 18%9=0 ✓; 0x1B(27)? 27%9=0 ✓
for (etiket, kod, regs, reg, maske) in [
        ('rcl al, 0x12 (18%9=0)', bytes([0xc0, 0xd0, 0x12]),
         {'eax': 0xA5}, 'eax', 0xFF),
        ('rcr al, 0x12', bytes([0xc0, 0xd8, 0x12]), {'eax': 0xA5}, 'eax', 0xFF),
        ('rcl bx, 0x11 (17%17=0)', bytes([0x66, 0xc1, 0xd0, 0x11]),
         {'ebx': 0xB5A5}, 'ebx', 0xFFFF),
]:
    for cf_g in (0, 1):
        ef = 0x202 | (CF if cf_g else 0)
        v_c, cf_c = olc(kod, regs, ef, reg, maske)
        print(f'{etiket} · CF_g={cf_g} → v={v_c:#x} CF={cf_c}')
