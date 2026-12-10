"""test_fikstur — sentetik packed-PE roundtrip + Y17 saldırı roundtrip.

Amaç: aile dışına genelleme kabiliyeti — üretilen herhangi bir 'packed' dosya
5-adım reçeteyle geri açılmalı (kapalı döngünün mini hali, Y25).
"""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import BIN, KOK, lzma_sikistir, paketli_pe_uret, temiz_pe  # noqa: E402
from vmp394 import kb as kb_modul  # noqa: E402
from vmp394.asama_import import (_kayit_coz, _saldiri_3dilim,  # noqa: E402
                                   _saldiri_4dilim, _rotl32)
from vmp394.asama_lzma import lzma_asamasi  # noqa: E402
from vmp394.asama_bolum import bolum_asamasi  # noqa: E402
from vmp394.asama_oep import oep_asamasi  # noqa: E402
from vmp394.asama_tespit import tespit_asamasi  # noqa: E402
from vmp394.pe32 import PE32  # noqa: E402


class FiksturTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        kb_modul.kb_dogrula(cls.kb)

    def _icerik_uret(self, uz, tohum):
        r = random.Random(tohum)
        return bytes(r.randrange(256) for _ in range(uz))

    def test_roundtrip_tam(self):
        """Sentetik packed PE: tespit PACKED + akışlar birebir + malzemeleşme."""
        icerikler = {
            'text': {'ad': '.text', 'vsz': 0x3000, 'va': 0x1000,
                     'icerik': self._icerik_uret(0x2800, 1)},
            'rdata': {'ad': '.rdata', 'vsz': 0x1000, 'va': 0x4000,
                      'icerik': self._icerik_uret(0xc00, 2)},
            'vmp0': {'ad': '.vmp0', 'vsz': 0x2000, 'va': 0x5000,
                     'icerik': self._icerik_uret(0x1800, 3)},
        }
        pe_veri, props_rva, tablo_ham, akis_srcleri, vmp1_ham = \
            paketli_pe_uret(icerikler)
        pe = PE32(pe_veri)

        # tespit: 3 rsz0 + props + EP .vmp1'de + .vmp* adı + DLL → 5/5
        t = tespit_asamasi(pe, self.kb)
        self.assertTrue(t['teshis'].startswith('PACKED — VMProtect 3.9.4'),
                        t['teshis'])
        self.assertEqual(t['guven'], '5/5')

        # lzma: tablo bulunmalı, 3 akış çözülmeli
        akislar, detay, _ = lzma_asamasi(pe, self.kb)
        self.assertEqual(len(akislar), 3)
        self.assertEqual(detay['tablo_ham'], hex(tablo_ham))
        for ad, blg in icerikler.items():
            self.assertEqual(akislar[blg['va']], blg['icerik'],
                             f'{ad} akışı birebir değil')

        # malzemeleştirme: içerik geri gelmeli
        yeni, malzelesenler = bolum_asamasi(pe, akislar)
        self.assertEqual(len(malzelesenler), 3)
        for ad, blg in icerikler.items():
            b = next(x for x in PE32(yeni).bolumler if x.ad == blg['ad'])
            aralik = yeni[b.ham:b.ham + len(blg['icerik'])]
            self.assertEqual(aralik, blg['icerik'], f'{ad} malzemeleşme')

    def test_y17_4dilim_roundtrip(self):
        """Bilinen metni Y17 ile şifrele → saldırı key'i geri kazanmalı."""
        key = 0x7114E936
        pt = b'api-ms-win-crt-runtime-l1-1-0.dll'
        enc = bytes(pt[i] ^ ((_rotl32(key, i) + i) & 0xFF)
                    for i in range(len(pt)))
        buf = self._icerik_uret(0x1000, 42) + enc + self._icerik_uret(
            0x1000, 43)
        bulgular = _saldiri_4dilim(buf, pt, sinir=2)
        self.assertTrue(bulgular, 'saldırı key bulamadı')
        self.assertEqual(bulgular[0]['key'], hex(key))

    def test_y17_3dilim_bruteforce_roundtrip(self):
        """Kısa bilinen metin (17-24 B): 3 dilim + zincir-filtre (V334).

        Matematiksel bulgu (V468): kayıtlar <24 bayt olduğu sürece key[1]'in
        düşük 6 biti YAPISAL OLARAK BELİRSİZDİR (rotl32 LSB penceresi j=24'e
        kadar bits 8-13'e ulaşamaz) — eşdeğer key sınıfı. Tabloda ≥25 baytlık
        tek kayıt (ör. api-ms-win-crt-runtime-l1-1-0.dll, 33 B) belirsizliği
        kaldırır ve key tam geri kazanılır.
        """
        key = 0xADF33A3C

        def sifrele(metin):
            b = metin.encode('ascii')
            return bytes(b[i] ^ ((_rotl32(key, i) + i) & 0xFF)
                         for i in range(len(b))) + bytes(
                [((_rotl32(key, len(b)) + len(b)) & 0xFF)])  # NUL da şifreli

        # bilinen metin 18 B (3-dilim zorunlu) + zincirde UZUN kayıt (33 B)
        tablo = (sifrele('D3DCOMPILER_43.dll')
                 + sifrele('api-ms-win-crt-runtime-l1-1-0.dll')
                 + sifrele('xinput1_3.dll'))
        buf = self._icerik_uret(0x800, 7) + tablo
        bulgular = _saldiri_3dilim(buf, b'D3DCOMPILER_43.dll', sinir=1)
        self.assertTrue(bulgular, '3-dilim saldırısı key bulamadı')
        self.assertEqual(bulgular[0]['key'], hex(key))
        self.assertEqual(bulgular[0]['konum'], 0x800)

    def test_y17_kisa_kayit_belirsizligi(self):
        """Tüm kayıtlar <24 B ise key[1] altı biti belirsiz — eşdeğer key."""
        key = 0xADF33A3C

        def sifrele(metin):
            b = metin.encode('ascii')
            return bytes(b[i] ^ ((_rotl32(key, i) + i) & 0xFF)
                         for i in range(len(b))) + bytes(
                [((_rotl32(key, len(b)) + len(b)) & 0xFF)])

        tablo = (sifrele('D3DCOMPILER_43.dll') + sifrele('xinput1_3.dll')
                 + sifrele('imagehlp.dll'))          # en uzun kayıt 18 B
        buf = self._icerik_uret(0x800, 7) + tablo
        bulgular = _saldiri_3dilim(buf, b'D3DCOMPILER_43.dll', sinir=1)
        self.assertTrue(bulgular)
        esdeger = int(bulgular[0]['key'], 16)
        self.assertNotEqual(esdeger, key)             # eşdeğer key döner
        self.assertEqual(esdeger & 0xFFFFC0FF, key & 0xFFFFC0FF)  # bits 8-13 dışında eşit
        # ve eşdeğer key tabloyu özdeş çözer:
        p, cozulen = 0x800, []
        while True:
            r = _kayit_coz(buf, p, esdeger)
            if r is None:
                break
            cozulen.append(r[0].decode())
            p += r[1]
        self.assertEqual(cozulen, ['D3DCOMPILER_43.dll', 'xinput1_3.dll',
                                   'imagehlp.dll'])

    def test_y17_yanlis_metin_bulmamalı(self):
        """Yanlış bilinen metin → saldırı bulgu üretmemeli (yanlış-pozitif yok)."""
        key = 0x11223344
        pt = b'api-ms-win-crt-runtime-l1-1-0.dll'
        enc = bytes(pt[i] ^ ((_rotl32(key, i) + i) & 0xFF)
                    for i in range(len(pt)))
        buf = self._icerik_uret(0x400, 9) + enc
        b2 = _saldiri_4dilim(buf, b'api-ms-win-crt-heap-l1-1-0.dll', sinir=1)
        self.assertEqual(b2, [])

    def test_lzma_sikistir_format_aile(self):
        """Fikstür sıkıştırıcısı aile formatında (FORMAT_RAW ile çözülmeli)."""
        import lzma
        icerik = self._icerik_uret(0x5000, 5)
        akis = lzma_sikistir(icerik)
        d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW,
                                  filters=[{'id': lzma.FILTER_LZMA1,
                                            'dict_size': 1 << 24, 'lc': 3,
                                            'lp': 0, 'pb': 2}])
        self.assertEqual(d.decompress(akis), icerik)


if __name__ == '__main__':
    unittest.main(verbosity=2)
