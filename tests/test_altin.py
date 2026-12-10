"""test_altin — en güçlü regresyon: packed → araç → altın dosya sha256 eşitliği.

MOB ve SING gerçek ikilileri; kabul = bayt-özdeşlik (V468-0d kuralı).
Ayrıca: OEP 32/32, import düzmetin bulguları, CLI duman testi.
"""
import hashlib
import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import BIN, KOK  # noqa: E402
from vmp394 import kb as kb_modul  # noqa: E402
from vmp394.cli import boru_hatti  # noqa: E402

MOB = os.path.join(BIN, 'metin2-mobware-v3.dll')
SING = os.path.join(BIN, 'Singularity_final.dll')
MOB_ALTIN = os.path.join(BIN, 'metin2-mobware-v3.UNPACKED.dll')
SING_ALTIN = os.path.join(BIN, 'Singularity_final.UNPACKED.dll')


def sha256_dosya(yol):
    h = hashlib.sha256()
    with open(yol, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


@unittest.skipUnless(os.path.isfile(MOB), 'altın ikililer yok (work/binaries)')
class AltinTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        kb_modul.kb_dogrula(cls.kb)
        cls.cikti_koku = os.path.join(KOK, 'out', 'test_altin')

    def boru(self, dosya):
        m, cikanlar = boru_hatti(dosya, ('tespit', 'lzma', 'bolum',
                                          'import', 'oep'), self.kb,
                                 self.cikti_koku, False)
        return m, cikanlar

    def test_mob_altin_sha256(self):
        m, c = self.boru(MOB)
        self.assertNotIn('hata', m, m.get('hata'))
        self.assertTrue(m['asamalar']['bolum']['sha256_altin_esit'],
                        'MOB yeniden-inşa altınla bayt-özdeş DEĞİL')
        self.assertEqual(
            m['asamalar']['bolum']['sha256'],
            sha256_dosya(MOB_ALTIN))

    def test_sing_altin_sha256(self):
        m, c = self.boru(SING)
        self.assertNotIn('hata', m, m.get('hata'))
        self.assertTrue(m['asamalar']['bolum']['sha256_altin_esit'],
                        'SING yeniden-inşa altınla bayt-özdeş DEĞİL')
        self.assertEqual(
            m['asamalar']['bolum']['sha256'],
            sha256_dosya(SING_ALTIN))

    def test_akis_uzunlulari_kb(self):
        for dosya, anahtar in ((MOB, 'MOB'), (SING, 'SING')):
            m, _ = self.boru(dosya)
            beklenen = self.kb['altin']['akis_bolum_eslemesi'][anahtar]
            olculen = {a['dst_rva']: a['uzunluk'] for a in
                       m['asamalar']['lzma']['akislar']}
            for blg in beklenen.values():
                self.assertEqual(olculen[blg['dst_rva']], blg['uzunluk'],
                                 f'{anahtar} {blg["bolum"]} uzunluk sapması')

    def test_oep_32_32(self):
        for dosya, profil in ((MOB, 'MOB'), (SING, 'SING')):
            m, _ = self.boru(dosya)
            oep = m['asamalar']['oep']
            self.assertTrue(oep['bilinen_adayda'],
                            f'{profil}: bilinen OEP adaylar arasında değil')
            self.assertTrue(oep['dogrulama_32']['birebir_32'],
                            f'{profil}: 32/32 doğrulama başarısız')

    def test_import_bulgulari(self):
        m, _ = self.boru(MOB)
        duz = m['asamalar']['import']['duzmetin_dll']
        tumu = [a for lst in duz.values() for a in lst]
        self.assertIn('ntdll.dll', tumu)
        self.assertIn('sbiedll.dll', tumu)      # Sandboxie tespiti (Y17)
        m2, _ = self.boru(SING)
        duz2 = m2['asamalar']['import']['duzmetin_dll']
        tumu2 = [a for lst in duz2.values() for a in lst]
        self.assertIn('sbiedll.dll', tumu2)
        self.assertIn('d3d9.dll', tumu2)

    def test_cli_duman(self):
        r = subprocess.run(
            [sys.executable, '-m', 'vmp394', 'unpack', MOB,
             '--cikti-dizin', os.path.join(KOK, 'out', 'test_cli')],
            cwd=KOK, capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
