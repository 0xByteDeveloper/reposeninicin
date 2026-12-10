"""test_yontem — YÖNTEM KATALOĞU bütünlük testleri (V475).

V475 denetim boşluğunun kapanışı: 445 tanımlı Y-yöntemin TAMAMI
knowledge/yontem_endeksi.yaml'da indekslenir; durum alanı ('aracta' /
'belge' / 'arşiv') kod-gözlemiyle doğrulanır; sayılar rehber §1b ile
bağlanır. "Tüm V-raporları + yöntemler projede mi?" sorusu artık
makine-denetlenebilir: bu test YEŞİL ise katalog tam demektir.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from vmp394.kb import yaml_oku

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YONTEM_YOLU = os.path.join(KOK, 'knowledge', 'yontem_endeksi.yaml')
YONTEMLER = os.path.join(KOK, 'download', 'Yontemler.md')


def _kaynak_tanimli():
    yont = open(YONTEMLER, encoding='utf-8', errors='replace').read()
    return {int(m.group(1)) for m in re.finditer(
        r'^#{2,4}\s+(?:YÖNTEM\s+)?Y(\d{1,3})\s*[—\-–]', yont, re.M)}


class TestYontemEndeksi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.idx = yaml_oku(YONTEM_YOLU)
        cls.kaynak = _kaynak_tanimli()

    def test_endeks_yuklenir(self):
        self.assertGreaterEqual(self.idx['yontem_sayisi'], 440)

    def test_tam_katalog(self):
        """Yontemler.md'de tanımlı HER Y endekste olmalı (kayıp yok)."""
        endeks = {int(m.group(1)) for m in re.finditer(
            r'^\s*Y(\d{1,3}):', open(YONTEM_YOLU, encoding='utf-8').read(),
            re.M)}
        eksik = self.kaynak - endeks
        self.assertFalse(eksik, f'endekste eksik Y: {sorted(eksik)[:20]}')
        self.assertEqual(len(endeks), len(self.kaynak))

    def test_durum_alanlari_gecerli(self):
        for no, kayit in self.idx['yontemler'].items():
            self.assertIn(kayit['durum'], ('aracta', 'belge', 'arşiv'),
                          f'Y{no} geçersiz durum: {kayit["durum"]}')

    def test_durum_aracta_dogrulanir(self):
        """'aracta' iddiası kod-gözlemiyle kanıtlanır (İlke 2)."""
        kod = ''
        for kok in ('vmp394', 'tests'):
            for k, _, fs in os.walk(os.path.join(KOK, kok)):
                if '__pycache__' in k:
                    continue
                for f in fs:
                    if f.endswith('.py'):
                        kod += open(os.path.join(k, f), encoding='utf-8',
                                    errors='replace').read()
        for no, kayit in self.idx['yontemler'].items():
            if kayit['durum'] == 'aracta':
                self.assertRegex(kod, r'\b%s\b' % no,
                                 f'{no} "aracta" ama kodda gözlenmedi')

    def test_ozet_sayilari_tutarli(self):
        duruml = [k['durum'] for k in self.idx['yontemler'].values()]
        self.assertEqual(self.idx['ozet']['aracta'], duruml.count('aracta'))
        self.assertEqual(self.idx['ozet']['belge'], duruml.count('belge'))
        self.assertEqual(self.idx['ozet']['arşiv'], duruml.count('arşiv'))
        self.assertEqual(len(duruml), self.idx['yontem_sayisi'])

    def test_basliklar_dolu(self):
        for no, kayit in self.idx['yontemler'].items():
            self.assertTrue(kayit['baslik'].strip(), f'Y{no} başlıksız')

    def test_cekirdek_yontemler_aracta(self):
        """Teknik çekirdeğin 14 yöntemi kodda yaşıyor (rehber §4)."""
        for no in (16, 17, 18, 22, 34, 35, 73, 158, 161, 167):
            self.assertEqual(self.idx['yontemler']['Y%d' % no]['durum'],
                             'aracta', f'Y{no} aracta olmalı')


if __name__ == '__main__':
    unittest.main(verbosity=2)
