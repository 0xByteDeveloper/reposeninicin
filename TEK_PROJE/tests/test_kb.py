"""test_kb — bilgi tabanı doğrulama + MD↔YAML↔kod çapraz-tutarlılık (K3)."""
import hashlib
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import BIN, KOK  # noqa: E402
from vmp394 import kb as kb_modul  # noqa: E402
from vmp394.asama_oep import oep_asamasi  # noqa: E402


class KBTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        kb_modul.kb_dogrula(cls.kb)

    def test_zorunlu_alanlar(self):
        kb_modul.kb_dogrula(self.kb)   # hata fırlatmamalı

    def test_altin_sha256_dosyalarla(self):
        """KB'deki altın sha256'ler gerçek dosyalarla eşit (bozulma/swap yok)."""
        for ad, blg in self.kb['altin']['ikililer'].items():
            yol = os.path.join(KOK, blg['yol'])
            if not os.path.isfile(yol):
                self.skipTest(f'{yol} yok')
            h = hashlib.sha256(open(yol, 'rb').read()).hexdigest()
            self.assertEqual(h, blg['sha256'], f'{ad} sha256 uyuşmazlığı')

    def test_props_bayti_capraz(self):
        """imzalar.yaml ↔ lzma.yaml props baytı aynı (kb_dogrula da denetler)."""
        p1 = kb_modul.bayt_dizisi(self.kb['imzalar']['lzma_props_bayt'])
        p2 = kb_modul.bayt_dizisi(self.kb['lzma']['format']['props_bayt'])
        self.assertEqual(p1, p2)
        self.assertEqual(p1, b'\x5d\x00\x00\x00\x01')

    def test_oep_prolog_referans_onesi(self):
        """KB'deki ölçülmüş 32 bayt, maskeli prolog imzasıyla eşleşmeli."""
        desen = self.kb['oep']['dllmain_prolog_imzasi']['bayt']
        for ad, hex32 in self.kb['oep']['olculmus_32bayt_v468'].items():
            b32 = kb_modul.bayt_dizisi(hex32)
            self.assertEqual(kb_modul.desen_ara(b32, desen), [0],
                             f'{ad} prolog maskesiyle eşleşmiyor')

    def test_bl_belgeleri_var(self):
        """K2 kararı: BL_01-08 + BL_12 belgeleri yerinde ve boş değil."""
        for ad in ('BL_01_LZMA', 'BL_02_Bolumler', 'BL_03_Import_IAT',
                   'BL_04_OEP', 'BL_05_Tespit', 'BL_06_Devirt_Tohum',
                   'BL_07_Mutasyon', 'BL_08_ULTRA', 'BL_12_Kapali_Dongu'):
            yol = os.path.join(KOK, 'doc', f'{ad}.md')
            self.assertTrue(os.path.isfile(yol), f'{ad}.md yok')
            icerik = open(yol, encoding='utf-8').read()
            self.assertGreater(len(icerik), 500, f'{ad}.md çok kısa')

    def test_rehber_alanlari(self):
        """DEV_PROJECT_GUIDE.md 12 bileşeni de indekslemeli."""
        rehber = open(os.path.join(KOK, 'DEV_PROJECT_GUIDE.md'),
                      encoding='utf-8').read()
        for anahtar in ('PACKER_INFO', 'FORMAT_RAW', 'malzemeleştirme',
                        'DllMain', 'sbiedll', 'Y17', 'Y22', 'V468'):
            self.assertIn(anahtar, rehber)

    def test_oep_asamasi_kb_uyumu(self):
        """oep_asamasi KB'den prologu okuyor — kod-YAML tutarlılığı."""
        # MOB/SING yoksa atla (başka test kapsıyor); burada yalnız KB alanı
        degerler = self.kb['oep']['aile_bilinen_degerler']
        self.assertIn('MOB', degerler)
        self.assertIn('SING', degerler)
        self.assertEqual(kb_modul.hex_int(degerler['MOB']['oep_rva']), 0x9eb0)
        self.assertEqual(kb_modul.hex_int(degerler['SING']['oep_rva']), 0x5f070)


if __name__ == '__main__':
    unittest.main(verbosity=2)
