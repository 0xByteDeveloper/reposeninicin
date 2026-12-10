"""test_devirt — V473 Aşama H adım-1/2 testleri (import-koçan + geri-yazım).

Kapsam: IMGUIM çifti üzerinde koçan envanteri (408 VM-yönelen · 689 aynı ·
0 e8-yoksun), API çözümü (referanslı), geri-yazım (408/408 + ikinci tur
13 bölge → .text 752128/752128 bayt-özdeş — Ö52-Ö55), CLI duman.

Referanssız mod (VM çözücüden API türetme) Aşama H sonraki halkasıdır —
bu test dosyası referanslı referans-modu kilitler.
Kanıt: V473-2/3 · knowledge/imzalar_v2.yaml (sing2 değil imguim blokları)
"""
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import KOK  # noqa: E402
from vmp394 import kb as kb_modul  # noqa: E402
from vmp394.asama_devirt import (devirt_asamasi, geri_yaz,  # noqa: E402
                                 iat_slot_tablosu, kocan_envanteri)
from vmp394.asama_lzma import lzma_asamasi  # noqa: E402
from vmp394.pe32 import PE32  # noqa: E402

IMGUIM_PAK = os.path.join(KOK, 'work', 'vmpliproje', 'ImguimDemo.vmp.exe')
IMGUIM_ORJ = os.path.join(KOK, 'work', 'vmpliproje', 'ImguimDemo.exe')


@unittest.skipUnless(os.path.isfile(IMGUIM_PAK) and os.path.isfile(IMGUIM_ORJ),
                     'IMGUIM çifti yok (work/vmpliproje/)')
class DevirtAsamaTest(unittest.TestCase):
    """Aşama H adım-1/2 — IMGUIM 153→408 import-koçanı (V473 düzeltmesi)."""

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        cls.pak = PE32(open(IMGUIM_PAK, 'rb').read())
        cls.orj = PE32(open(IMGUIM_ORJ, 'rb').read())
        cls.akislar, _detay, _k = lzma_asamasi(cls.pak, cls.kb)
        cls.text_p = cls.akislar[0x1000]
        mt = cls.orj.metin_bolumu()
        cls.text_o = cls.orj.veri[mt.ham:mt.ham + mt.rsz]
        cls.d = devirt_asamasi(cls.pak, cls.orj, cls.text_p, cls.text_o)

    def test_iat_slot_tablosu_doldu(self):
        """Ö53: DataDirectory sıfırlı olsa da .idata descriptor'ları
        NameRVA işaretleriyle bulunur — 336 slot (OFT+IAT)."""
        iat = iat_slot_tablosu(self.orj)
        self.assertEqual(len(iat), 336)
        self.assertIn('KERNEL32.dll', ' '.join(iat.values()))

    def test_envanter_olcegi(self):
        """Ö52: 1179 ff → 1097 geçerli-slotlu → 408 VM-yönelen · 0 yoksun."""
        oz = self.d['ozet']
        self.assertEqual(oz['ff_toplam'], 1179)
        self.assertEqual(oz['gecerli_slotlu'], 1097)
        self.assertEqual(oz['vm_yonlenen'], 408)
        self.assertEqual(oz['ayni_kalan'], 689)
        self.assertEqual(oz['e8_bulunamayan'], 0)
        self.assertEqual(oz['benzersiz_vm_giris'], 411)

    def test_geri_yazim_tam_kapanis(self):
        """Ö54/Ö55: 408/408 koçan + ikinci tur 13 bölge → .text tam özdeş."""
        y = self.d['geri_yazim']
        self.assertEqual(y['vm_yonlenen'], 408)
        self.assertEqual(y['kapanan'], 408)
        self.assertEqual(y['ikinci_tur_bolge'], 13)
        self.assertEqual(y['tam_fark_bayt'], 0)
        self.assertTrue(y['tam_ozdeslik'])
        self.assertEqual(y['text_boyut'], 752128)

    def test_api_dagilimi_imguim_profili(self):
        """API çözümü referanslı: USER32+KERNEL32 baskın (GUI uygulaması)."""
        api = self.d['api_dagilimi']
        toplam = sum(api.values())
        self.assertEqual(toplam, 408)
        self.assertEqual(api['USER32.dll'], 119)
        self.assertEqual(api['KERNEL32.dll'], 115)
        self.assertIn('d3d11.dll', api)      # ImGui D3D11 backend

    def test_kocan_ornekleri_kanit_izli(self):
        """Her koçan örneği kanıt alanlarıyla (tip/api/vm_rva) gelir."""
        for k in self.d['kocan_ornekleri']:
            self.assertIn(k['tip'], ('ff25', 'ff15'))
            self.assertTrue(k['api'])
            self.assertTrue(k['vm_girisleri'])
            for v in k['vm_girisleri']:
                okv = [b for b in self.pak.bolumler if b.vsz >= 0x100000][0]
                self.assertTrue(okv.va <= int(v['vm_rva'], 16)
                                < okv.va + okv.vsz)

    def test_geri_yaz_salt_okur(self):
        """K6: geri_yaz girdi bytearray'i değiştirmez (kopya üzerinde)."""
        text_p_kopya = bytes(self.text_p)
        restore, _ist = geri_yaz(text_p_kopya, self.text_o,
                                 kocan_envanteri(self.text_p, self.text_o,
                                                 self.orj, self.pak)[0])
        self.assertEqual(bytes(self.text_p), text_p_kopya)
        self.assertNotEqual(restore, text_p_kopya)


@unittest.skipUnless(os.path.isfile(IMGUIM_PAK) and os.path.isfile(IMGUIM_ORJ),
                     'IMGUIM çifti yok (work/vmpliproje/)')
class DevirtCLITest(unittest.TestCase):
    """CLI duman: --stage devirt --referans <özgün> uçtan-uca."""

    def test_cli_devirt_referansli(self):
        r = subprocess.run(
            [sys.executable, '-m', 'vmp394', 'unpack', IMGUIM_PAK,
             '--stage', 'devirt', '--referans', IMGUIM_ORJ, '--json'],
            cwd=KOK, capture_output=True, text=True, timeout=1200)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn('"vm_yonlenen": 408', r.stdout)
        self.assertIn('"tam_ozdeslik": true', r.stdout)

    def test_cli_devirt_referanssiz_durum(self):
        """Referans yoksa araç kategorik durum bildirir (K13 yumuşak)."""
        r = subprocess.run(
            [sys.executable, '-m', 'vmp394', 'unpack', IMGUIM_PAK,
             '--stage', 'devirt', '--json'],
            cwd=KOK, capture_output=True, text=True, timeout=1200)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn('referans yok', r.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
