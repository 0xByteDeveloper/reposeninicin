#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V419-3d: RCR/RCL çok-sayı OF semantiği — unicorn ölçüm matrisi.
SAPMA PİNİ (SING iz @#141.100.065→066): rcr al,cl (al=0xC1, cl=7, CF=0)
sonrası cmovl ALINDI → gerçek CPU OF=1. Aday formüller:
  (a) motor (sonuç-tabanlı): OF = sonuc[bits-1] ^ sonuc[bits-2]  → 0 ✗
  (b) sayı=1-eşdeğer:        OF = orig[bits-1] ^ CF_giriş        → 1 ✓
Ölçüm: unicorn'da 8/16/32-bit × sayı(1..8,31) × (değer, CF) matrisi —
hangi formül unicorn'la (ve iz piniyle) tutarlı?"""
import json
import time

from unicorn import *
from unicorn.x86_const import *

t0 = time.time()
BAS = 0x400000


def olc(bit_genislik, talimat_kodu, deger, cf, sayi):
    """tek talimat çalıştır, OF'yi oku (cmovl ile yakala)."""
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(BAS, 0x1000)
    # kod: <talimat> ; pushf ; pop eax ; and eax, 0x800  (OF bayrağı bit11)
    # ; sonuç: eax bit11 = OF  → cmovo al, ah gibi... daha basit:
    # yöntem: talimat + pushfd + pop eax → eax bit8=OF? hayır:
    # EFLAGS: OF=bit11. pushfd/pop eax → eax. OF = (eax>>11)&1.
    kod = talimat_kodu + b'\x9c\x58'  # pushfd; pop eax
    mu.mem_write(BAS, bytes(kod))
    mu.mem_write(BAS + 0x800, b'\x00' * 16)
    if bit_genislik == 8:
        mu.reg_write(UC_X86_REG_EAX, deger)
        mu.reg_write(UC_X86_REG_ECX, sayi)
    elif bit_genislik == 16:
        mu.reg_write(UC_X86_REG_EAX, deger)
        mu.reg_write(UC_X86_REG_ECX, sayi)
    else:
        mu.reg_write(UC_X86_REG_EAX, deger)
        mu.reg_write(UC_X86_REG_ECX, sayi)
    # CF'yi kurmak için önce: stc (CF=1) veya clc (CF=0)
    mu.mem_write(BAS, (b'\xf9' if cf else b'\xf8') + bytes(kod))
    mu.emu_start(BAS, BAS + 1 + len(kod), count=2)
    eax = mu.reg_read(UC_X86_REG_EAX)
    return eax


def rcr_of(bits, deger, cf, sayi):
    """RCR çalıştır ve OF + sonucu döndür."""
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(BAS, 0x1000)
    if bits == 8:
        kod = bytes([0xd2, 0xd8])       # rcr al, cl
        reg = UC_X86_REG_EAX
        maske = 0xFF
    elif bits == 16:
        kod = bytes([0x66, 0xd3, 0xd8])  # rcr ax, cl
        reg = UC_X86_REG_EAX
        maske = 0xFFFF
    else:
        kod = bytes([0xd3, 0xd8])        # rcr eax, cl
        reg = UC_X86_REG_EAX
        maske = 0xFFFFFFFF
    tam = b'\xf9' if cf else b'\xf8'      # stc/clc
    tam += kod + b'\x9c\x58'              # pushfd; pop eax — YIK: eax'i bozar!
    # sorun: pop eax sonucu eziyor → OF'yi başka yazmaçta topla:
    # pushfd; pop ebx yerine (5b)
    tam = b'\xf9' if cf else b'\xf8'
    tam += kod + b'\x9c\x5b'              # pushfd; pop ebx
    mu.mem_write(BAS, tam)
    mu.reg_write(reg, deger)
    mu.reg_write(UC_X86_REG_ECX, sayi)
    mu.reg_write(UC_X86_REG_ESP, BAS + 0x800)
    mu.emu_start(BAS, BAS + len(tam), count=4)
    sonuc = mu.reg_read(reg) & maske
    eflags = mu.reg_read(UC_X86_REG_EBX)
    of = (eflags >> 11) & 1
    cf_out = eflags & 1
    return sonuc, cf_out, of


def rcl_of(bits, deger, cf, sayi):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(BAS, 0x1000)
    if bits == 8:
        kod = bytes([0xd2, 0xd0])        # rcl al, cl
        reg, maske = UC_X86_REG_EAX, 0xFF
    elif bits == 16:
        kod = bytes([0x66, 0xd3, 0xd0])  # rcl ax, cl
        reg, maske = UC_X86_REG_EAX, 0xFFFF
    else:
        kod = bytes([0xd3, 0xd0])        # rcl eax, cl
        reg, maske = UC_X86_REG_EAX, 0xFFFFFFFF
    tam = (b'\xf9' if cf else b'\xf8') + kod + b'\x9c\x5b'
    mu.mem_write(BAS, tam)
    mu.reg_write(reg, deger)
    mu.reg_write(UC_X86_REG_ECX, sayi)
    mu.reg_write(UC_X86_REG_ESP, BAS + 0x800)
    mu.emu_start(BAS, BAS + len(tam), count=4)
    sonuc = mu.reg_read(reg) & maske
    eflags = mu.reg_read(UC_X86_REG_EBX)
    return sonuc, eflags & 1, (eflags >> 11) & 1


# ---- matris ----
SONUC = {'rcr': {}, 'rcl': {}}
DEGERLER = {8: [0x00, 0x01, 0x05, 0x41, 0x81, 0xC1, 0xFF],
            16: [0x0001, 0x4001, 0x8001, 0xC001, 0xFFFF],
            32: [0x00000001, 0x40000001, 0x80000001, 0xC0000001,
                 0xFFFFFFFF]}
for bits in (8, 16, 32):
    for mn, fn in (('rcr', rcr_of), ('rcl', rcl_of)):
        kayit = []
        for deger in DEGERLER[bits]:
            for cf in (0, 1):
                for sayi in (1, 2, 3, 7, 8, 9, 16, 31):
                    s, cf_c, of = fn(bits, deger, cf, sayi)
                    # formüller
                    fa = ((s >> (bits - 1)) ^ (s >> (bits - 2))) & 1
                    fb = ((deger >> (bits - 1)) & 1) ^ cf
                    kayit.append({'bits': bits, 'deger': deger, 'cf': cf,
                                  'sayi': sayi, 'sonuc': s, 'cf_out': cf_c,
                                  'of': of, 'fa_sonuc': fa, 'fb_orig_cf': fb})
        SONUC[mn][bits] = kayit

# özet: unicorn hangi formüle uyuyor?
ozet = {}
for mn in ('rcr', 'rcl'):
    ozet[mn] = {}
    for bits in (8, 16, 32):
        ka = SONUC[mn][bits]
        # efektif sayı 0 olanlar (no-op) hariç
        etk = [k for k in ka if (k['sayi'] & 0x1F) % (bits + 1) != 0 or
               (mn == 'rcl' and (k['sayi'] & 0x1F) % (bits + 1) != 0)]
        fa_ok = sum(1 for k in etk if k['of'] == k['fa_sonuc'])
        fb_ok = sum(1 for k in etk if k['of'] == k['fb_orig_cf'])
        of_bir = sum(1 for k in etk if k['of'] == 1)
        ozet[mn][bits] = {'n': len(etk), 'fa_uyum': fa_ok, 'fb_uyum': fb_ok,
                          'of1': of_bir}
print(json.dumps(ozet, indent=1))
print(f'süre: {time.time()-t0:.0f} sn')

# iz pini kontrol: rcr al(0xC1), cl=7, CF=0 → OF=1 mi?
s, cf_c, of = rcr_of(8, 0xC1, 0, 7)
print(f'İZ PİNİ: rcr al=0xC1, cl=7, CF=0 → sonuc=0x{s:02x} CF={cf_c} '
      f'OF={of} (iz: sonuc=0x05 CF=1 OF=1 beklenir)')
s, cf_c, of = rcl_of(8, 0xC1, 0, 7)
print(f'karşılaştırma rcl al=0xC1, cl=7, CF=0 → sonuc=0x{s:02x} OF={of}')

json.dump(SONUC, open('/home/z/my-project/work/v393/'
                      'v419_3d_rcr_rcl_of_olcum.json', 'w'))
print('→ v419_3d_rcr_rcl_of_olcum.json')
