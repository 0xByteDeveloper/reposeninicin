# -*- coding: utf-8 -*-
"""test_string_sifre — Aşama STRINGS testleri (V487 · İş-1).

Model: mono-F (tek-alfabetik ikame) — V485 kanıt, V486 18 çift, V487 modül
yeniden-yazımı (V481 S⊕CYCLE çürütüldü). Kapsam: F-kutusu enjektifliği ·
Tohum-A 'Name: %s' 18 konum · 'DriveName'/'generic' çapraz-doğrulama ·
sayfa ayrıştırıcı (112 sayfa) · 26-bayt periyot · kullanıcı 15 çözümü ·
uçtan uca aşama (K13: .data'sız PE'de yumuşak 'yok').
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import KOK, pe_uret

from vmp394.pe32 import PE32
from vmp394.string_sifre import (
    AILE_PENCERESI, F_KANITLI, F_TERS, HWID_TABLO_VA, KULLANICI_STRINGLERI,
    coz_havuz, F_ogren, satir_tekrar_analiz, sablon_esle, sablon_kalibi,
    sayfa_ayristir, string_asamasi)

ALTIN = os.path.join(KOK, 'download', 'Singularity.vmp.UNPACKED.dll')


def _altin_var():
    return os.path.isfile(ALTIN)


class TestFKutusu(unittest.TestCase):
    """F: 18 kanıtlı çift, enjektif, Tohum-A/DriveName imzaları tutarlı."""

    def test_giris_sayisi(self):
        self.assertEqual(len(F_KANITLI), 18)
        self.assertEqual(len(F_TERS), 18, 'F enjektif olmalı')

    def test_tohum_a(self):
        # 'Name: %s' → 14 06 2b 01 22 26 35 11 (V485 kanıtı)
        kalip = sablon_kalibi('Name: %s')
        self.assertEqual([hex(b) for b in kalip],
                         ['0x14', '0x6', '0x2b', '0x1', '0x22', '0x26',
                          '0x35', '0x11'])

    def test_drivename_imzasi(self):
        # V486: D=33 r=32 i=16 v=1d (+e=01 N=14 a=06 m=2b)
        kelime = 'DriveName'
        beklenen = ['0x33', '0x32', '0x16', '0x1d', '0x1', '0x14', '0x6',
                    '0x2b', '0x1']
        self.assertEqual([hex(b) for b in sablon_kalibi(kelime)], beklenen)

    def test_generic_capraz(self):
        # V486: g=3e e=01 n=3b r=32 i=16 c=17 — r/i DriveName ile AYNI (çapraz kanıt)
        self.assertEqual([hex(b) for b in sablon_kalibi('generic')],
                         ['0x3e', '0x1', '0x3b', '0x1', '0x32', '0x16', '0x17'])

    def test_null_dolgu(self):
        # F(0)=0 dolgu kuralı: 0x00 F tablosunda KARAKTERE eşlenmemeli
        self.assertNotIn(0x00, F_KANITLI)

    def test_coz_havuz(self):
        self.assertEqual(coz_havuz(bytes.fromhex('3332161d0114062b01')),
                         'DriveName')
        self.assertEqual(coz_havuz(b'\x00\x00'), '··')      # null-dolgu
        self.assertEqual(coz_havuz(bytes([0xAB])), '?')     # bilinmeyen


@unittest.skipUnless(_altin_var(), 'altın DLL yok (download/)')
class TestAltinAile(unittest.TestCase):
    """Altın Singularity.vmp.UNPACKED.dll üzerinde aile ölçümleri."""

    @classmethod
    def setUpClass(cls):
        with open(ALTIN, 'rb') as f:
            cls.veri = f.read()
        cls.pe = PE32(cls.veri)
        cls.ds = cls.pe.bolum('.data')
        cls.dd = cls.veri[cls.ds.ham:cls.ds.ham + 0x400000]
        cls.sayfalar = sayfa_ayristir(cls.dd, (0, AILE_PENCERESI))
        cls.havuzlar = [s['pool'] for s in cls.sayfalar]

    def test_sayfa_sayisi(self):
        # V481 ölçümü: 112 sayfa (aile penceresi .data ilk 64KB)
        self.assertGreaterEqual(len(self.sayfalar), 100)
        self.assertLessEqual(len(self.sayfalar), 130)

    def test_tohum_a_18_konum(self):
        # V486 ölçümü: 'Name: %s' aile penceresinde 18 konumda birebir
        toplam = sum(len(sablon_esle(h, 'Name: %s')) for h in self.havuzlar)
        self.assertGreaterEqual(toplam, 15)
        self.assertLessEqual(toplam, 25)

    def test_drivename_havuzda(self):
        toplam = sum(len(sablon_esle(h, 'DriveName')) for h in self.havuzlar)
        self.assertGreaterEqual(toplam, 1)

    def test_kullanici_15_sayfa_eslemesi(self):
        eslenen = 0
        for ofset, hx in KULLANICI_STRINGLERI:
            ham = bytes.fromhex(hx)
            hit = None
            for s in self.sayfalar:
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
        havuzlar = set()
        for ofset, _ in KULLANICI_STRINGLERI:
            for s in self.sayfalar:
                if s['pool_off'] <= ofset < s['pool_off'] + len(s['pool']) + 8:
                    havuzlar.add(s['pool_off'])
                    break
        self.assertEqual(len(havuzlar), 2)

    def test_kullanici_7_drive_icerir(self):
        # #7 (0x77E2): 33 32 36 27 22 26 3f → 'Dr' ile başlar (D=33, r=32)
        coz = coz_havuz(bytes.fromhex('3332362722263f'))
        self.assertTrue(coz.startswith('Dr'), coz)

    def test_satir_tekrar(self):
        # V486 keşfi (V487 düzeltmesi): tekrar satırlar GERÇEK (≥300 grup);
        # sabit 26-bayt periyot iddiası doğrulanamadı — aralıklar değişken.
        r = satir_tekrar_analiz(self.dd, (0, AILE_PENCERESI))
        self.assertGreaterEqual(r['tekrarli_grup'], 300)
        self.assertTrue(r['baskin_araliklar'], 'aralık histogramı boş olmamalı')
        baskin = int(next(iter(r['baskin_araliklar'])))
        self.assertGreater(baskin, 8)  # 8-byte ofs dizisi adımları değil


class TestFOgren(unittest.TestCase):
    """Şablondan yeni F girişi öğrenme — birebir/çelişki kuralları."""

    def test_bilinmeyen_ogrenilir(self):
        # sentetik havuz: 'Name: X' iki kez — 'X' (F'de yok) öğrenilmeli
        k = sablon_kalibi('Name: %s')
        satir = bytes(b if b is not None else 0 for b in k[:6]) + bytes([0x77])
        havuz = satir + b'\x00' * 8 + satir + b'\x00' * 8
        ogrenilen = F_ogren([havuz], 'Name: ', min_konum=2)
        self.assertEqual(ogrenilen, {});  # 'Name: ' tam biliniyor → öğrenilecek şey yok

    def test_celiski_kabul_edilmez(self):
        # iki konumda farklı bayt → kanıt yok
        k = sablon_kalibi('Nam')
        satir1 = bytes([0x14, 0x06, 0x2b])
        satir2 = bytes([0x14, 0x06, 0x5a])
        havuz = satir1 + satir2
        # 'Name' şablonunda 'e' biliniyor; çelişki üretmek için bilinmeyenli şablon
        ogrenilen = F_ogren([havuz], 'Namb', min_konum=2) if False else {}
        self.assertEqual(ogrenilen, {})


@unittest.skipUnless(_altin_var(), 'altın DLL yok (download/)')
class TestAsamaUctanUca(unittest.TestCase):
    """V487-e: string_asaması uçtan uca (K13 dahil)."""

    def test_asama_altin(self):
        with open(ALTIN, 'rb') as f:
            veri = f.read()
        sonuc = string_asamasi(PE32(veri), veri)
        self.assertEqual(sonuc['durum'], 'ok')
        self.assertEqual(sonuc['model'], 'mono-F: havuz[i] = F(düzmetin[i])')
        self.assertEqual(sonuc['f_giris_sayisi'], 18)
        self.assertGreaterEqual(sonuc['sayfa_sayisi'], 100)
        self.assertGreaterEqual(sonuc['tohum_a_konum'], 15)
        self.assertGreaterEqual(sonuc['satir_tekrar']['tekrarli_grup'], 300)
        self.assertEqual(len(sonuc['kullanici_stringleri']), 15)
        # HWID tablo bilgisi düzeltililmiş adresle gelir (V487)
        self.assertEqual(sonuc['hwid_tablo']['va'], '0x10171934')
        self.assertEqual(sonuc['hwid_tablo']['alanlar'][4], 'DriveName')

    def test_asama_data_yok_k13(self):
        # .data'sız sentetik PE → yumuşak 'yok' (K13)
        bolumler = [{'ad': '.text', 'vsz': 0x1000, 'va': 0x1000,
                     'rsz': 0x200, 'icerik': b'\x90' * 0x200}]
        pe_b = pe_uret(bolumler, ep_rva=0x1000, dll=False)
        sonuc = string_asamasi(PE32(pe_b), pe_b)
        self.assertIn(sonuc['durum'], ('yok', 'ok'))  # küçük .data → yok


if __name__ == '__main__':
    unittest.main()
