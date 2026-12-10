#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-4: H4-2b (b) — tam kayıt-dökümlü iz: V'den terminal'e veri akışı.

Deterministik ortam (rastgele YOK): çağıran yazmaçları = güvenli-VA,
yumuşak sayfalar sıfır. 49 adımlık MessageBoxA stub'u adım adım
yazmaçlarla dökülür; V'nin (0x9899a98a) hangi aritmetikle terminal
hedefine karıştığı okunur. x86mini anlamsız çözümlemeleri için ham
baytlar + yazmaç deltaları esas alınır.
"""
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import referanssız_envanter, vm_bolumu_bul
from vmp394.emulatu import bellek_gorseli, Emulator
from vmp394 import x86mini

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
pak_pe = PE32(pak_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)
IB = 0x400000
vm = vm_bolumu_bul(pak_pe, akislar)
b, _ = bellek_gorseli(pak_pe, akislar, IB)
kod_alani = (IB + vm.va, IB + vm.va + vm.vsz)
girisler, _ = referanssız_envanter(pak_pe, akislar)
G = {g['e8_rva']: g for g in girisler}

REG = ['eax', 'ecx', 'edx', 'ebx', 'esp', 'ebp', 'esi', 'edi']


def izle(e8_rva, adim_siniri=60, V_izle=None):
    g = G[e8_rva]
    e = Emulator(b, IB + g['vm_rva'], IB + e8_rva + 5, butce=2000,
                 arguman=0xAABBCCDD)
    e.kod_alani = kod_alani
    # deterministik: yazmaçlar güvenli-VA (emülatör varsayılanı)
    onceki = list(e.r)
    for n in range(adim_siniri):
        eski_eip = e.eip
        blob = bytes(b.oku8(eski_eip + i) for i in range(10))
        boy, tur, a, bb = x86mini.coz_hizli(blob, 0, eski_eip)
        adim, _ = e.adim()
        deltalar = []
        for k in range(8):
            if e.r[k] != onceki[k]:
                isaret = ''
                if V_izle is not None:
                    for ad in ('', '+', '^', '-'):
                        pass
                deltalar.append(f"{REG[k]}={hex(e.r[k])}")
        V_isaret = ''
        if V_izle is not None:
            # V'nin türevleri: V ile ikili ilişkiler
            for k in range(8):
                v = e.r[k]
                if v == V_izle:
                    V_isaret = ' <<<V'
                elif (v - V_izle) & 0xFFFFFFFF < 0x1000:
                    V_isaret = f' <<<V+{hex((v - V_izle) & 0xFFFFFFFF)}'
                elif (V_izle - v) & 0xFFFFFFFF < 0x1000:
                    V_isaret = f' <<<V-{hex((V_izle - v) & 0xFFFFFFFF)}'
        print(f"{n:3d} {hex(eski_eip - IB):>9}: "
              f"{blob[:boy].hex(' '):<30}{(' '.join(deltalar))[:80]}{V_isaret}")
        onceki = list(e.r)
        if e.durum:
            print(f"    ── terminal {e.durum}: eip={hex(e.eip)} "
                  f"(RVA {hex(e.eip - IB) if e.eip > IB else '-'})")
            print(f"    yazmaçlar: " +
                  ' '.join(f'{REG[k]}={hex(e.r[k])}' for k in range(8)))
            break


print('═' * 100)
print('MessageBoxA stub — V=0x9899a98a (tablo 0x6a6fdd)')
print('═' * 100)
izle(0xa6fd, V_izle=0x9899a98a)
print()
print('═' * 100)
print('UpdateWindow stub — V=0x5f0a6b3f (tablo 0x4a4f51)')
print('═' * 100)
izle(0x71b2, V_izle=0x5f0a6b3f)
