#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-4c (v2): RCR 8/16-bit sayı-kuralı ölçümü (unicorn).
Dizilim: [stc|clc] + rcr r,imm + mov bh,ah (sonucu BH'ye) + pushfd + pop eax.
Sayının tüm değerleri (0x00-0xFF) × kaynak değerleri × CF → etkin sayı modeli.
Referans model: k'=count&0x1F; g=k'%(bits+1); g=0 → no-op; değilse
(bits+1)-bit döndürme, CF=(x>>(g-1))&1."""
from unicorn import *
from unicorn.x86_const import *
import json

BASE = 0x10000000
STACK = 0x00200000

uc = Uc(UC_ARCH_X86, UC_MODE_32)
uc.mem_map(BASE, 0x1000)
uc.mem_map(STACK, 0x10000)


def olc(kod, eax_giris, cf):
    uc.mem_write(BASE, bytes([0xF9 if cf else 0xF8]) + bytes(kod) +
                 bytes([0x88, 0xE7,        # mov bh, ah
                        0x9C, 0x58]))     # pushfd; pop eax
    uc.reg_write(UC_X86_REG_EAX, eax_giris)
    uc.reg_write(UC_X86_REG_EBX, 0)
    uc.reg_write(UC_X86_REG_ESP, STACK + 0x8000)
    uc.emu_start(BASE, BASE + 1 + len(kod) + 4, count=6)
    return uc.reg_read(UC_X86_REG_EBX) & 0xFF, uc.reg_read(UC_X86_REG_EAX) & 1


def rcr_ref(v, cf, k, bits):
    """Referans RCR modeli — v380'unkiyle aynı."""
    if k == 0:
        return v, cf
    tam = bits + 1
    g = k % tam
    if g == 0:
        return v, cf
    x = v | (cf << bits)
    sonuc = ((x >> g) | (x << (tam - g))) & ((1 << bits) - 1)
    yeni_cf = (x >> (g - 1)) & 1
    return sonuc, yeni_cf


def matris(bits, opcode_bytes, degerler):
    """opcode_bytes: sayı IMM hariç talimat öneki (son bayt IMM olarak eklenir)."""
    sonuc = {}
    for sayi in range(256):
        kod = list(opcode_bytes) + [sayi]
        kayit = []
        for d in degerler:
            for cf in (0, 1):
                if bits == 8:
                    eax_g = 0x12340000 | (d << 8)   # AH=d
                else:
                    eax_g = d                        # AX=d
                try:
                    r, cfout = olc(kod, eax_g, cf)
                except Exception:
                    r, cfout = None, None
                kayit.append((d, cf, r, cfout))
        sonuc[sayi] = kayit
    return sonuc


def etkin_bul(sonuc, bits, alt_limit=None):
    """Her sayı için referans modelin hangi k değeri eşleşir?"""
    tablo = {}
    for sayi, kayit in sonuc.items():
        eslesen = []
        for k in range(0, bits + 2):
            if all(rcr_ref(d, cf, k, bits) == (r, cfout)
                   for (d, cf, r, cfout) in kayit if r is not None):
                eslesen.append(k)
        tablo[sayi] = eslesen
    return tablo


print('=== RCR 8-bit (AH) — c0 dc ib ===')
s8 = matris(8, [0xC0, 0xDC], (0x00, 0xFF, 0xA5, 0x01, 0x80))
t8 = etkin_bul(s8, 8)
ozet8 = {}
for sayi in sorted(t8):
    e = t8[sayi]
    ozet8[sayi] = e
    if sayi in (0x00, 0x01, 0x08, 0x09, 0x10, 0x11, 0x18, 0x1F, 0x20, 0x21,
                0x28, 0x3F, 0x40, 0x80, 0xC8, 0xC9, 0xE4, 0xE5, 0xF8, 0xFF):
        print(f'  sayı 0x{sayi:02x}: etkin k = {e}')

print('\n=== RCR 16-bit (AX) — 66 c1 d8 ib ===')
s16 = matris(16, [0x66, 0xC1, 0xD8], (0x0000, 0xFFFF, 0xA5A5, 0x0001))
t16 = etkin_bul(s16, 16)
for sayi in sorted(t16):
    if sayi in (0x00, 0x01, 0x0F, 0x10, 0x11, 0x1F, 0x20, 0x21, 0x30, 0x3F,
                0x40, 0x79, 0xC8, 0xFF):
        print(f'  sayı 0x{sayi:02x}: etkin k = {t16[sayi]}')

json.dump({'rcr8': {str(k): v for k, v in s8.items()},
           'rcr8_etkin': {str(k): v for k, v in t8.items()},
           'rcr16': {str(k): v for k, v in s16.items()},
           'rcr16_etkin': {str(k): v for k, v in t16.items()}},
          open('/home/z/my-project/work/v393/v418_4c_rcr_olcum.json', 'w'))
print('\n→ v418_4c_rcr_olcum.json')
