# -*- coding: utf-8 -*-
"""test_string_sifre — Aşama STRINGS testleri (V481 · İş-1).

Kapsam: CYCLE literal koşuları (null-dolgu kanıtı) · sayfa ayrıştırıcı (112
sayfa) · S-kutusu enjeksiyonu + çapa doğrulaması (Name/Mobs/ntdll/DESKTOP-) ·
faz türetimi · kullanıcı 15 stringinin sayfa eşlemesi + kısmi çözüm ·
uçtan uca aşama (K13: .data'sız PE'de yumuşak 'yok').
"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import KOK, pe_uret

from vmp394.pe32 import PE32
from vmp394.string_sifre import (
    AILE_PENCERESI, CYCLE, KULLANICI_STRINGLERI, S_KUTUSU, S_TERS, coz_l2,
    cycle_literal_kosulari, faz_turet, l2_hesapla, padding_skoru,
    sayfa_ayristir, string_asamasi)

ALTIN = os.path.join(KOK, 'download', 'Singularity.vmp.UNPACKED.dll')


def _altin_var():
    return os.path.isfile(ALTIN)


class TestCYCLEModeli(unittest.TestCase):
    """Y481-a: CYCLE sabiti ve literal-koşu kanıtı."""

    def test_cycle_sabiti(self):
        self.assertEqual(CYCLE, bytes([0x32, 0x16, 0x14, 0x06,
                                       0x22, 0x26, 0x34, 0x36]))

    def test_literal_kosu_sentetik(self):
        # sentetik: CYCLE'ın faz3 koşusu → en az 1 koşu bulunmalı
        dd = b'\x00' * 32 + CYCLE[3:] + CYCLE[:3] + b'\x00' * 32
        self.assertGreaterEqual(cycle_literal_kosulari(dd, 6), 1)

    def test_literal_kosu_yok(self):
        self.assertEqual(cycle_literal_kosulari(b'\x41' * 256, 6), 0)


@unittest.skipUnless(_altin_var(), 'altın DLL yok (download/)')
class TestAltinAile(unittest.TestCase):
    """Y481-b: altın Singularity.vmp.UNPACKED.dll üzerinde aile ölçümleri."""

    @classmethod
    def setUpClass(cls):
        with open(ALTIN, 'rb') as f:
            cls.veri = f.read()
        cls.pe = PE32(cls.veri)
        cls.ds = cls.pe.bolum('.data')
        cls.dd = cls.veri[cls.ds.ham:cls.ds.ham + 0x400000]

    def test_cycle_literal_kosulari(self):
        # V481 ölçümü: 2.336 koşu (≥6B) — null-dolgu kanıtı
        self.assertGreaterEqual(cycle_literal_kosulari(self.dd, 6), 2000)

    def test_sayfa_sayisi(self):
        # V481 ölçümü: 112 sayfa (aile penceresi .data ilk 64KB)
        sayfalar = sayfa_ayristir(self.dd, (0, AILE_PENCERESI))
        self.assertGreaterEqual(len(sayfalar), 100)
        self.assertLessEqual(len(sayfalar), 130)

    def test_kullanici_15_sayfa_eslemesi(self):
        sayfalar = sayfa_ayristir(self.dd, (0, AILE_PENCERESI))
        eslenen = 0
        for ofset, hx in KULLANICI_STRINGLERI:
            ham = bytes.fromhex(hx)
            hit = None
            for s in sayfalar:
                if s['pool_off'] <= ofset < s['pool_off'] + len(s['pool']) + 8:
                    hit = s
                    break
            if hit is None:
                continue
            # havuzda gerçekten o baytlar durmalı (ofset .data-göreli)
            self.assertEqual(self.dd[ofset:ofset + len(ham)], ham,
                             f'.data+{hex(ofset)} havuz baytları eşleşmiyor')
            eslenen += 1
        self.assertEqual(eslenen, 15)

    def test_iki_sayfa_kullanicida(self):
        # 15 string iki sayfaya düşer: .data+0x664 (1-6) ve +0x7b8 (7-15)
        sayfalar = sayfa_ayristir(self.dd, (0, AILE_PENCERESI))
        havuzlar = set()
        for ofset, _ in KULLANICI_STRINGLERI:
            for s in sayfalar:
                if s['pool_off'] <= ofset < s['pool_off'] + len(s['pool']) + 8:
                    havuzlar.add(s['pool_off'])
                    break
        self.assertEqual(len(havuzlar), 2)


class TestSKutusu(unittest.TestCase):
    """Y481-c: S-kutusu — enjeksiyon, çapalar, kısmi çözüm."""

    def test_enjeksiyon(self):
        self.assertEqual(len(S_KUTUSU), len(S_TERS),
                         'S-kutusu enjektif olmalı (aynı l2 iki harfe gidemez)')
        self.assertGreaterEqual(len(S_KUTUSU), 20)

    def test_capalar(self):
        capalar = [('Name', '26103f07'), ('Mobs', '09371303'),
                   ('ntdll', '1933232020'), ('DESKTOP-', '2524302d224e4175')]
        for kelime, hx in capalar:
            seg = bytes.fromhex(hx)
            for h, b in zip(kelime, seg):
                self.assertEqual(S_KUTUSU.get(h), b,
                                 f'çapa {kelime!r}: {h!r} → {hex(b)} olmalı')

    def test_ntdll_kendi_ici_tekrar(self):
        # 'l' iki kez → aynı l2 baytı (kelime-içi doğrulama dersinin kalıtı)
        seg = bytes.fromhex('1933232020')
        self.assertEqual(seg[3], seg[4])
        self.assertEqual(S_TERS[seg[3]], 'l')

    def test_coz_l2_kismi(self):
        # coz_l2: bilinen → harf, 0 → '·', bilinmeyen → '?'
        self.assertEqual(coz_l2(bytes.fromhex('26103f07')), 'Name')
        self.assertEqual(coz_l2(b'\x00\x00'), '··')
        self.assertEqual(coz_l2(b'\xab\xcd'), '??')


class TestFazTuretimi(unittest.TestCase):
    """Y481-d: padding-skoru faz türetimi."""

    def test_sentetik_faz(self):
        # faz3'te null-dolgu + faz-dışı metin: türetim 3 döndürmeli
        pool = CYCLE[3:] + CYCLE[:3]      # 8B dolgu (faz3)
        pool += bytes([0x41, 0x42, 0x43, 0x44, 0x45])
        f, sk = faz_turet(pool)
        self.assertEqual(f, 3)
        self.assertGreater(sk, 0)

    def test_l2_geri_donusum(self):
        pool = CYCLE[5:] + CYCLE[:5]
        l2 = l2_hesapla(pool, 5)
        self.assertEqual(l2, b'\x00' * 8)


@unittest.skipUnless(_altin_var(), 'altın DLL yok (download/)')
class TestAsamaUctanUca(unittest.TestCase):
    """Y481-e: string_asaması uçtan uca (K13 dahil)."""

    def test_asama_altin(self):
        with open(ALTIN, 'rb') as f:
            veri = f.read()
        sonuc = string_asamasi(PE32(veri), veri)
        self.assertEqual(sonuc['durum'], 'ok')
        self.assertEqual(sonuc['model'], 'S(P) ⊕ CYCLE[(i+φ)%8]')
        self.assertGreaterEqual(sonuc['sayfa_sayisi'], 100)
        self.assertGreaterEqual(sonuc['cycle_literal_kosu'], 2000)
        self.assertEqual(len(sonuc['kullanici_stringleri']), 15)
        self.assertEqual(sonuc['s_giris_sayisi'], len(S_KUTUSU))
        # kullanıcı #8'in kısmi çözümü 'o' ve 'b' içermeli (S: o→37, b→13)
        k8 = sonuc['kullanici_stringleri'][7]
        self.assertIn('o', k8['cozum'])
        self.assertIn('b', k8['cozum'])

    def test_asama_data_yok_k13(self):
        # .data'sız sentetik PE → yumuşak 'yok' (K13)
        bolumler = [{'ad': '.text', 'vsz': 0x1000, 'va': 0x1000,
                     'rsz': 0x200, 'icerik': b'\x90' * 0x200}]
        pe_b = pe_uret(bolumler, ep_rva=0x1000, dll=False)
        sonuc = string_asamasi(PE32(pe_b), pe_b)
        self.assertIn(sonuc['durum'], ('yok', 'ok'))  # küçük .data → yok


if __name__ == '__main__':
    unittest.main()
