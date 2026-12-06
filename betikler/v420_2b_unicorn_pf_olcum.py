#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-2b: unicorn 2.1.4 BSF/BSR PF-SEMANTİĞİ ÖLÇÜMÜ (motor #11 için).

Y321 paradoksu: v414s3 izi (unicorn ile ÜRETİLDİ) bsf dx,di (di=0x6da8)
sonrası setp dh→dh=1 (PF=1) gösteriyor; ama V418-#9 ölçümü (unicorn) EFLAGS=0
(PF=0) diyordu. İzler unicorn'ün ürünü olduğundan motorun nihai hedefi İZLER —
unicorn'ün bsf-PF formülü neyse motor ona uyarlanmalı.

Bu ölçüm: unicorn 2.1.4'te bsf/bsr × (8/16/32-bit) × kaynak-değer matrisi —
PF çıkışını (a) doğrudan EFLAGS okuyarak, (b) setp dh ile dolaylı okuyarak
ölç. QEMU bayrakları TEMBEL hesaplar: EFLAGS doğrudan okunduğunda (reg_read)
helper üzerinden hesaplanır; setp gibi talimat bayrağı İÇ işleyişten okur.
İki yol farklı sonuç verebilir — V418-#9 ile iz arasındaki çelişkinin kökü
büyük olasılıkla budur.
"""
import struct
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

KOD = 0x40000000
md = Cs(CS_ARCH_X86, CS_MODE_32)


def olc(kod_bayt, giris_regler, eflags_giris, kaynak, boyut_bit=16):
    """Tek talimat çalıştır, çıkış EFLAGS + kayıtları döndür."""
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(KOD, 0x1000)
    uc.mem_write(KOD, kod_bayt + b'\x90' * 8)
    for r, v in giris_regler.items():
        uc.reg_write(getattr(sys.modules['unicorn.x86_const'],
                             f'UC_X86_REG_{r.upper()}'), v)
    uc.reg_write(UC_X86_REG_EFLAGS, eflags_giris)
    uc.emu_start(KOD, KOD + len(kod_bayt), count=1)
    return uc


import sys

PF = 0x4          # EFLAGS bit 2


def parite(v):
    return 1 if bin(v).count('1') % 2 == 0 else 0


print('=== A) bsf 16-bit: doğrudan EFLAGS okuma (reg_read) vs setp-dolaylı ===')
print(f'{"kaynak16":>8} {"src-par16":>10} {"PF_giriş":>8} {"EFLAGS-PF":>10} '
      f'{"setp-dh":>8} {"ZF":>3}')
vakalar = [0x6da8, 0x3dfb, 0xfda6, 0x0001, 0x0002, 0x0003, 0xffff, 0xaaaa,
           0x0000, 0x00ff, 0xff00, 0x8000, 0x7fff]
for s16 in vakalar:
    for pf_g in (0, 1):
        ef_g = 0x202 | (PF if pf_g else 0)     # bit1=1 her zaman
        # bsf dx, di ; setp dh ; nop
        kod = bytes.fromhex('660fbc d7'.replace(' ', '')) + \
            bytes([0x0f, 0x9a, 0xf4])          # 66 0f bc d7 = bsf dx,di
        uc = olc(bytes([0x66, 0x0f, 0xbc, 0xd7, 0x0f, 0x9a, 0xf4]),
                 {'edi': s16, 'eax': 0xdeadbe00}, ef_g, s16)
        ef = uc.reg_read(UC_X86_REG_EFLAGS)
        dh = (uc.reg_read(UC_X86_REG_EAX) >> 8) & 0xFF
        dx = uc.reg_read(UC_X86_REG_EDX) & 0xFFFF
        zf = 1 if ef & 0x40 else 0
        pf_direct = 1 if ef & PF else 0
        print(f'{s16:8x} {parite(s16):10d} {pf_g:8d} {pf_direct:10d} '
              f'{dh:8d} {zf:3d}  dx={dx:04x}')

print()
print('=== B) bsf 32-bit + bsR — kaynak 32 üst-yarı etkisi ===')
print(f'{"kaynak32":>8} {"p-16lo":>6} {"p-32":>5} {"PF_g":>4} {"setp":>4} {"sonuç":>8}')
for s32 in [0x00006da8, 0x106a3dfb, 0x1075fda6, 0xffff6da8, 0x12346da8,
            0x00000000, 0xffffffff, 0x80000000, 0x00000001]:
    for pf_g in (0, 1):
        ef_g = 0x202 | (PF if pf_g else 0)
        uc = olc(bytes([0x0f, 0xbc, 0xc7, 0x0f, 0x9a, 0xf4]),   # bsf eax,edi; setp dh
                 {'edi': s32, 'eax': 0x55555555}, ef_g, s32)
        dh = (uc.reg_read(UC_X86_REG_EAX) >> 8) & 0xFF
        ax = uc.reg_read(UC_X86_REG_EAX)
        print(f'{s32:8x} {parite(s32 & 0xFFFF):6d} {parite(s32):5d} {pf_g:4d} '
              f'{dh:4d} {ax:8x}')
        break     # pf_g=0 yeter (giriş etkisini altta tarayacağız)

print()
print('=== C) bsR 16-bit ===')
for s16 in [0x6da8, 0x3dfb, 0xfda6, 0x0001, 0x8000, 0x0000]:
    uc = olc(bytes([0x66, 0x0f, 0xbd, 0xd7, 0x0f, 0x9a, 0xf4]),   # bsr dx,di; setp dh
             {'edi': s16, 'eax': 0x0}, 0x202, s16)
    dh = (uc.reg_read(UC_X86_REG_EAX) >> 8) & 0xFF
    dx = uc.reg_read(UC_X86_REG_EDX) & 0xFFFF
    ef = uc.reg_read(UC_X86_REG_EFLAGS)
    print(f'bsr dx,di · di={s16:04x} → dx={dx:04x} · setp dh={dh} '
          f'· EFLAGS-PF={1 if ef & PF else 0} · parite16={parite(s16)}')

print()
print('=== D) giriş-PF etkisi: PF korunuyor mu? (bsf 16-bit, di=0x6da8) ===')
for pf_g in (0, 1):
    ef_g = 0x202 | (PF if pf_g else 0)
    uc = olc(bytes([0x66, 0x0f, 0xbc, 0xd7, 0x0f, 0x9a, 0xf4]),
             {'edi': 0x6da8, 'eax': 0}, ef_g, 0x6da8)
    dh = (uc.reg_read(UC_X86_REG_EAX) >> 8) & 0xFF
    ef = uc.reg_read(UC_X86_REG_EFLAGS)
    print(f'PF_giriş={pf_g} → setp dh={dh} · EFLAGS-PF={1 if ef & PF else 0}')

print()
print('=== E) 8-bit bsf (bsf bl, bh tarzı — 8-bit kaynak) ===')
# bsf ax, al olamaz (aynı yazmaç) — 'bsf bl, al' = 0f bc c3? hayır:
# 8-bit bsf yoktur! Intel bsf/bsr yalnız 16/32-bit. Boş bırakıldı.
print("(Intel'de 8-bit bsf/bsr yoktur — atlandi)")

print()
print('=== F) EFLAGS doğrudan okuma vs bayrak-kullanımı ARASINDAKİ fark ===')
# QEMU tembel bayrak: EFLAGS reg_read YÖNTEM 1, setp YÖNTEM 2 — B'de
# görülen fark var mı kontrol: di=0x6da8 PF_giriş=0
uc = olc(bytes([0x66, 0x0f, 0xbc, 0xd7]), {'edi': 0x6da8, 'eax': 0}, 0x202, 0x6da8)
ef1 = uc.reg_read(UC_X86_REG_EFLAGS)
uc2 = olc(bytes([0x66, 0x0f, 0xbc, 0xd7, 0x0f, 0x9a, 0xf4]),
          {'edi': 0x6da8, 'eax': 0}, 0x202, 0x6da8)
dh2 = (uc2.reg_read(UC_X86_REG_EAX) >> 8) & 0xFF
ef2 = uc2.reg_read(UC_X86_REG_EFLAGS)
print(f'yalnız-bsf EFLAGS=0x{ef1:08x} (PF={1 if ef1 & PF else 0}) · '
      f'bsf+setp: dh={dh2} · EFLAGS=0x{ef2:08x} (PF={1 if ef2 & PF else 0})')

import json
sonuc = {'olcum': 'unicorn 2.1.4 bsf/bsr PF (V420-2b)', 'notlar': [
    'A: 16-bit bsf matrisi (doğrudan EFLAGS + setp-dolaylı)',
    'B: 32-bit üst-yarı etkisi', 'C: bsr', 'D: giriş-PF korunumu',
    'F: tembel-bayrak farkı']}
json.dump(sonuc, open('/home/z/my-project/work/v393/v420_2b_unicorn_pf_olcum.json',
                      'w'), indent=1)
