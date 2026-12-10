"""test_emulatu — H4 emülatör birim testleri (V475).

Kapsam: bayrak semantiği (add/sub taşma · inc/dec CF koruması · shift/rotate
· 16-bit üst-yarı koruması · 8-bit yazmaç eşlemesi), yığın/decoy-yama,
modrm/SIB çözümleme, duruş koşulları (dolaylı jmp = VIP adayı), leke izi.
"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from vmp394.emulatu import (Bellek, Emulator, EmulasyonHata, CF, ZF, SF, OF,
                            _isaretli)


def kur(kod, **kw):
    """Küçük kod sayfası + emülatör; dönüş adresi 0x401000."""
    b = Bellek()
    b.ata(0x400000, bytes(kod) + b'\x90' * 64)
    e = Emulator(b, 0x400000, 0x401000, **kw)
    return e


class TestBayraklar(unittest.TestCase):
    def test_add_tasma(self):
        # mov eax,0x7fffffff; add eax,1 → OF=1 SF=1 ZF=0 CF=0
        e = kur([0xB8, 0xFF, 0xFF, 0xFF, 0x7F, 0x83, 0xC0, 0x01])
        e.adim(); e.adim()
        self.assertEqual(e.fl[OF], 1)
        self.assertEqual(e.fl[SF], 1)
        self.assertEqual(e.fl[ZF], 0)
        self.assertEqual(e.fl[CF], 0)

    def test_add_elde(self):
        # mov eax,0xffffffff; add eax,1 → CF=1 ZF=1
        e = kur([0xB8, 0xFF, 0xFF, 0xFF, 0xFF, 0x83, 0xC0, 0x01])
        e.adim(); e.adim()
        self.assertEqual(e.fl[CF], 1)
        self.assertEqual(e.fl[ZF], 1)

    def test_sub_odunc(self):
        # mov eax,0; sub eax,1 → CF=1 OF=0 SF=1
        e = kur([0xB8, 0, 0, 0, 0, 0x2D, 0x01, 0, 0, 0])
        e.adim(); e.adim()
        self.assertEqual(e.fl[CF], 1)
        self.assertEqual(e.fl[SF], 1)
        self.assertEqual(e.fl[OF], 0)

    def test_inc_cf_korunur(self):
        # stc; mov eax,0xffffffff; inc eax → CF hâlâ 1, ZF=1
        e = kur([0xF9, 0xB8, 0xFF, 0xFF, 0xFF, 0xFF, 0x40])
        e.adim(); e.adim(); e.adim()
        self.assertEqual(e.fl[CF], 1)
        self.assertEqual(e.fl[ZF], 1)

    def test_dec_cf_korunur(self):
        # clc; dec eax → CF 0 kalır
        e = kur([0xF8, 0x48])
        e.adim(); e.adim()
        self.assertEqual(e.fl[CF], 0)

    def test_rol_bayrak(self):
        # mov eax,0x80000001; rol eax,1 → 3, CF=1
        e = kur([0xB8, 0x01, 0x00, 0x00, 0x80, 0xD1, 0xC0])
        e.adim(); e.adim()
        self.assertEqual(e.r[0], 3)
        self.assertEqual(e.fl[CF], 1)

    def test_shl_sayi_maske(self):
        # mov eax,1; shl eax,33 → sayı &31 = 1 → 2
        e = kur([0xB8, 0x01, 0, 0, 0, 0xC1, 0xE0, 0x21])
        e.adim(); e.adim()
        self.assertEqual(e.r[0], 2)

    def test_sar_isaret(self):
        # mov eax,0x80000000; sar eax,4 → 0xF8000000
        e = kur([0xB8, 0, 0, 0, 0x80, 0xC1, 0xF8, 0x04])
        e.adim(); e.adim()
        self.assertEqual(e.r[0], 0xF8000000)

    def test_xor_bayraklar(self):
        # mov eax,5; xor eax,eax → ZF=1 CF=0 OF=0
        e = kur([0xB8, 5, 0, 0, 0, 0x31, 0xC0])
        e.adim(); e.adim()
        self.assertEqual(e.fl[ZF], 1)
        self.assertEqual(e.fl[CF], 0)
        self.assertEqual(e.fl[OF], 0)


class TestIslenenler(unittest.TestCase):
    def test_16bit_ust_yari_korunur(self):
        # mov eax,0x11223344; mov ax,0xAA55 → 0x1122AA55
        e = kur([0xB8, 0x44, 0x33, 0x22, 0x11,
                 0x66, 0xB8, 0x55, 0xAA])
        e.adim(); e.adim()
        self.assertEqual(e.r[0], 0x1122AA55)

    def test_8bit_ah_esleme(self):
        # mov ah,0x77 (B4 77) → eax üst-düşük bayt
        e = kur([0xB4, 0x77])
        e.adim()
        self.assertEqual((e.r[0] >> 8) & 0xFF, 0x77)

    def test_sib_sabit_iptali(self):
        # Ö59 mekanizması: mov ebx,0x718a95b2; xchg esi,[esp+ebx+0x8e756a5e]
        # ebx+disp mod 2^32 = 0x20010 → [esp+0x20010] — yığın-içi erişim,
        # hata YOK (sabitler aritmetik zincirde birbirini iptal eder)
        e = kur([0xBB, 0xB2, 0x95, 0x8A, 0x71,
                 0x87, 0xB4, 0x1C, 0x5E, 0x6A, 0x75, 0x8E],
                butce=4)
        r = e.calis()
        self.assertNotEqual(r['durum'], 'hata')
        if r['adim'] >= 2:
            self.assertEqual(e.r[6], 0)   # esi yığın değeriyle takaslandı

    def test_lea(self):
        # lea eax,[esp+0x10] (8D 44 24 10)
        e = kur([0x8D, 0x44, 0x24, 0x10])
        e.adim()
        self.assertEqual(e.r[0], e.r[4] + 0x10)

    def test_bswap(self):
        # mov eax,0x11223344; bswap eax → 0x44332211
        e = kur([0xB8, 0x44, 0x33, 0x22, 0x11, 0x0F, 0xC8])
        e.adim(); e.adim()
        self.assertEqual(e.r[0], 0x44332211)

    def test_imul_tasma(self):
        # mov eax,0x40000000; imul eax,eax → CF=OF=1
        e = kur([0xB8, 0, 0, 0, 0x40, 0x0F, 0xAF, 0xC0])
        e.adim(); e.adim()
        self.assertEqual(e.fl[CF], 1)
        self.assertEqual(e.fl[OF], 1)


class TestAkis(unittest.TestCase):
    def test_decoy_yama(self):
        # Ö56: pushfd; add [esp+4],imm32; popfd; ret → yamalı dönüş
        e = kur([0x9C, 0x81, 0x44, 0x24, 0x04, 0x40, 0, 0, 0, 0x9D, 0xC3])
        r = e.calis()
        self.assertEqual(r['durum'], 'ret')
        # yamalı hedef: 0x401000 + 0x40
        self.assertEqual(e.eip, 0x401040)

    def test_dolayli_jmp_durus(self):
        # mov eax,0x405000; jmp eax → VIP adayı duruşu
        e = kur([0xB8, 0x00, 0x50, 0x40, 0x00, 0xFF, 0xE0])
        r = e.calis()
        self.assertEqual(r['durum'], 'dolaylı-jmp')
        self.assertEqual(r['vip_aday'], 0x405000)

    def test_jcc_kosul_yolu(self):
        # mov eax,1; test eax,eax; jne +5; nop... → dal alınır
        e = kur([0xB8, 0x01, 0, 0, 0, 0x85, 0xC0, 0x75, 0x05])
        e.adim(); e.adim(); ad, hedef = e.adim()
        self.assertEqual(hedef, 0x400000 + 7 + 2 + 5)

    def test_leke_donus_adresi(self):
        # pop eax → eax = dönüş adresi, leke tam
        e = kur([0x58])
        e.adim()
        self.assertEqual(e.r[0], 0x401000)
        self.assertEqual(e.leke[0], 0xFFFFFFFF)

    def test_leke_aritmetik(self):
        # pop eax; add eax,0x40 → değer+leke taşınır
        e = kur([0x58, 0x83, 0xC0, 0x40])
        e.adim(); e.adim()
        self.assertEqual(e.r[0], 0x401040)
        self.assertEqual(e.leke[0], 0xFFFFFFFF)

    def test_leke_sifirlanir(self):
        # pop eax; xor eax,eax → leke 0 (kimlik zinciri kesildi)
        e = kur([0x58, 0x31, 0xC0])
        e.adim(); e.adim()
        self.assertEqual(e.leke[0], 0)

    def test_butce(self):
        e = kur([0x90] * 8, butce=4)
        r = e.calis()
        self.assertEqual(r['durum'], 'butce')

    def test_haritalanmamis(self):
        # mov eax,[0x900000] → hata duruşu
        e = kur([0xA1, 0x00, 0x00, 0x90, 0x00])
        r = e.calis()
        self.assertEqual(r['durum'], 'hata')
        self.assertIn('haritalanmamış', r['hata'])


class TestYardimcilar(unittest.TestCase):
    def test_isaretli(self):
        self.assertEqual(_isaretli(0xFFFFFFFF, 32), -1)
        self.assertEqual(_isaretli(0x8000, 16), -0x8000)
        self.assertEqual(_isaretli(5, 32), 5)


if __name__ == '__main__':
    unittest.main(verbosity=2)
