"""test_tespit — V467 7/7 tespit paketi devamlılığı (davranış kayması yasak)."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import BIN, temiz_pe  # noqa: E402
from vmp394 import kb as kb_modul  # noqa: E402
from vmp394.asama_tespit import tespit_asamasi  # noqa: E402
from vmp394.pe32 import PE32, PEHata  # noqa: E402

MOB = os.path.join(BIN, 'metin2-mobware-v3.dll')
SING = os.path.join(BIN, 'Singularity_final.dll')
MOB_A = os.path.join(BIN, 'metin2-mobware-v3.UNPACKED.dll')
SING_A = os.path.join(BIN, 'Singularity_final.UNPACKED.dll')


def tespit(yol_veya_veri):
    if isinstance(yol_veya_veri, (bytes, bytearray)):
        veri = bytes(yol_veya_veri)
    else:
        veri = open(yol_veya_veri, 'rb').read()
    try:
        pe = PE32(veri)
    except PEHata as e:
        return {'teshis': 'PE-DEGIL', 'guven': '0/5', 'not': str(e)}
    return tespit_asamasi(pe, kb_modul.kb_yukle())


class TespitTest(unittest.TestCase):

    def tp(self, yol, ad):
        if not os.path.isfile(yol):
            self.skipTest(f'{ad} yok')
        t = tespit(yol)
        self.assertTrue(t['teshis'].startswith('PACKED — VMProtect 3.9.4'),
                        f'{ad}: {t["teshis"]}')
        self.assertEqual(t['guven'], '5/5', f'{ad}: güven {t["guven"]}')

    def tn_acilmis(self, yol, ad):
        if not os.path.isfile(yol):
            self.skipTest(f'{ad} yok')
        t = tespit(yol)
        self.assertTrue(t['teshis'].startswith('ACILMIS'),
                        f'{ad}: {t["teshis"]}')

    def test_1_mob_packed(self):
        self.tp(MOB, 'MOB')

    def test_2_sing_packed(self):
        self.tp(SING, 'SING')

    def test_3_mob_acilmis(self):
        self.tn_acilmis(MOB_A, 'MOB-UNPACKED')

    def test_4_sing_acilmis(self):
        self.tn_acilmis(SING_A, 'SING-UNPACKED')

    def test_5_temiz_pe(self):
        t = tespit(temiz_pe())
        self.assertTrue(t['teshis'].startswith('TEMIZ'), t['teshis'])
        self.assertNotEqual(t['guven'], '5/5')

    def test_6_elf(self):
        t = tespit(sys.executable)
        self.assertTrue(t['teshis'].startswith('PE-DEGIL'), t['teshis'])

    def test_7_rastgele(self):
        r = random.Random(468)
        t = tespit(bytes(r.randrange(256) for _ in range(8192)))
        self.assertTrue(t['teshis'].startswith('PE-DEGIL'), t['teshis'])

    def test_mz_eksik(self):
        t = tespit(b'ELF\x02' + b'\x00' * 256)
        self.assertTrue(t['teshis'].startswith('PE-DEGIL'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
