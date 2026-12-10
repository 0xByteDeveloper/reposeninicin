"""test_karsi_uretim — V470 karşı-üretim kapsülü: kapalı-döngü regresyonu.

Y24/Y25: üreticinin BİLDİĞİ gerçek (özgün içerikler, Y17 anahtarı, OEP,
bağımsız kodlanmış altın) ile araç çıktısı karşılaştırılır. Kabul (rehber §6
Aşama C): "yeni dosya × 5 ayar: teşhis doğru + unpack tam".

Çapraz-denetimler:
  · uretici._altin_kur (bağımsız V468-0d kodlaması) ↔ asama_bolum: bayt-özdeşlik
  · üretilmiş packed ↔ KB karsi_uretim.yaml sha256: drift imkânsız (K3)
  · altın dosya → ACILMIS teşhisi: kapalı döngünün dönüş yönü
"""
import hashlib
import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import KOK  # noqa: E402
from vmp394 import kb as kb_modul  # noqa: E402
from vmp394.asama_bolum import bolum_asamasi  # noqa: E402
from vmp394.asama_import import import_asamasi  # noqa: E402
from vmp394.asama_lzma import lzma_asamasi  # noqa: E402
from vmp394.asama_oep import oep_asamasi  # noqa: E402
from vmp394.asama_tespit import tespit_asamasi  # noqa: E402
from vmp394.asama_tohum import tohum_asamasi  # noqa: E402
from vmp394.cli import boru_hatti  # noqa: E402
from vmp394.pe32 import PE32  # noqa: E402
from vmp394.uretici import ayar_listesi, kapsul_uret  # noqa: E402

HAVUZ = os.path.join(KOK, 'work', 'karsi_uretim')


class KarsiUretimTest(unittest.TestCase):
    """5 ayar × kapalı döngü — tek setUpClass'ta üretim + tam boru hattı."""

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        kb_modul.kb_dogrula(cls.kb)
        cls.dir = os.path.join(KOK, 'out', 'test_karsi_uretim')
        os.makedirs(cls.dir, exist_ok=True)
        cls.kapsuller = {}          # ayar → (packed, altin, beklenen)
        cls.dosyalar = {}           # ayar → packed dosya yolu
        cls.sonuc = {}              # ayar → aşama sonuçları
        for ad in ayar_listesi():
            packed, altin, beklenen = kapsul_uret(ad, cls.kb)
            cls.kapsuller[ad] = (packed, altin, beklenen)
            yol = os.path.join(cls.dir, f'{ad}_packed.dll')
            with open(yol, 'wb') as f:
                f.write(packed)
            cls.dosyalar[ad] = yol
            # --- tam boru hattı (cli.boru_hatti ile aynı aşama sırası) ---
            pe = PE32(packed)
            t = tespit_asamasi(pe, cls.kb)
            akislar, ldetay, _ = lzma_asamasi(pe, cls.kb)
            yeni, malz = bolum_asamasi(pe, akislar)
            pe_mat = PE32(yeni)
            imp = import_asamasi(pe_mat, akislar, cls.kb)
            oep = oep_asamasi(pe_mat, akislar, cls.kb)
            tohum = tohum_asamasi(pe_mat, cls.kb)
            cls.sonuc[ad] = {
                'tespit': t, 'lzma': ldetay, 'akislar': akislar,
                'yeni': yeni, 'malz': malz, 'import': imp, 'oep': oep,
                'tohum': tohum, 'altin': altin, 'beklenen': beklenen,
            }

    # ------------------------------------------------------------------ 1
    def test_01_tespit_packed_5_5(self):
        """Kabul 1 — her ayar: PACKED · VMProtect 3.9.4 AİLESİ · güven 5/5."""
        for ad, s in self.sonuc.items():
            t = s['tespit']
            self.assertTrue(t['teshis'].startswith('PACKED — VMProtect 3.9.4'),
                            f'{ad}: {t["teshis"]}')
            self.assertEqual(t['guven'], '5/5', f'{ad}: güven {t["guven"]}')
            self.assertTrue(t['imzalar']['S1_rsz0_deseni'], ad)

    # ------------------------------------------------------------------ 2
    def test_02_lzma_akislar_birebir(self):
        """Kabul 2 — PACKER_INFO RVA yorumuyla bulunur; akışlar altınla eş."""
        for ad, s in self.sonuc.items():
            b = s['beklenen']
            d = s['lzma']
            self.assertEqual(d['src_yorumu'], b['src_yorumu'], ad)
            self.assertEqual(d['tablo_ham'], b['tablo_ham'], ad)
            self.assertEqual(d['akis_sayisi'], b['akis_sayisi'], ad)
            olculen = {a['dst_rva']: a['uzunluk'] for a in d['akislar']}
            for va_hex, uz in b['akis_uzunluklari'].items():
                self.assertEqual(olculen[va_hex], uz,
                                 f'{ad} {va_hex} uzunluk sapması')
            # akış baytları ↔ altın bölüm içeriği (bayt-bayt)
            pe_altin = PE32(s['altin'])
            for va_hex, uz in b['akis_uzunluklari'].items():
                va = int(va_hex, 16)
                blg = next(x for x in pe_altin.bolumler
                           if x.va <= va < x.va + max(x.vsz, 1))
                altin_icerik = s['altin'][blg.ham:blg.ham + uz]
                self.assertEqual(s['akislar'][va], altin_icerik,
                                 f'{ad} {va_hex} akış ↔ altın eşitsiz')

    # ------------------------------------------------------------------ 3
    def test_03_bolum_altin_bayt_ozdes(self):
        """Kabul 3 — unpack TAM: yeniden-inşa ↔ bağımsız altın sha256 eşit."""
        for ad, s in self.sonuc.items():
            b = s['beklenen']
            sha = hashlib.sha256(s['yeni']).hexdigest()
            self.assertEqual(sha, b['altin_sha256'],
                             f'{ad}: asama_bolum ≠ uretici bağımsız altını')
            self.assertEqual(sha,
                             hashlib.sha256(s['altin']).hexdigest(), ad)
            self.assertEqual(len(s['malz']), b['malzelesen_sayisi'], ad)

    # ------------------------------------------------------------------ 4
    def test_04_akissiz_bolum_dokunulmaz(self):
        """Ayar E — akışı olmayan rsz=0 bölüm (.retard9) dokunulmaz kalır."""
        s = self.sonuc['E_akissiz_tuzak']
        b = s['beklenen']
        self.assertEqual(b['akissiz_bolum'], '.retard9')
        pe = PE32(s['yeni'])
        blg = next(x for x in pe.bolumler if x.ad == '.retard9')
        self.assertEqual(blg.rsz, 0, 'akışsız bölüm malzeleşmemeliydi')
        self.assertEqual(len(s['malz']), 4, 'yalnız 4 bölüm malzeleşmeli')

    # ------------------------------------------------------------------ 5
    def test_05_hizasiz_akis_yuvarlama(self):
        """Ayar D — 0x1234 baytlık akış → rsz 0x1400 + sıfır-dolgu yolu."""
        s = self.sonuc['D_hizasiz_coklu_aday']
        b = s['beklenen']['hizasiz']
        self.assertEqual(b['.data']['icerik'], 0x1234)
        self.assertEqual(b['.data']['rsz'], '0x1400')
        pe = PE32(s['yeni'])
        blg = next(x for x in pe.bolumler if x.ad == '.data')
        self.assertEqual(blg.rsz, 0x1400, 'hizalama yuvarlaması bozuk')
        kuyruk = s['yeni'][blg.ham + 0x1234:blg.ham + 0x1400]
        self.assertEqual(kuyruk, b'\x00' * (0x1400 - 0x1234),
                         'sıfır-dolgu kuyruğu bozuk')

    # ------------------------------------------------------------------ 6
    def test_06_import_mod_a_duzmetin(self):
        """Ayarlar A/B/D/E — Mod A: beklenen DLL adları akışlarda bulunur."""
        for ad in ('A_mob_temel', 'B_sing_iat', 'D_hizasiz_coklu_aday',
                   'E_akissiz_tuzak'):
            s = self.sonuc[ad]
            i = s['import']
            self.assertTrue(i['mod'].startswith('A'), f'{ad}: mod {i["mod"]}')
            beklenen = s['beklenen']['dll_adlari']
            olculen = {dst: sorted(adlar) for dst, adlar in
                       i['duzmetin_dll'].items()}
            # beklenen kesişimi (rastgele içerik ekstra isim üretemez)
            for dst, adlar in beklenen.items():
                va_hex = next(k for k in olculen if int(k, 16) ==
                              self._va_of(s, dst))
                self.assertEqual(olculen[va_hex], sorted(adlar),
                                 f'{ad}/{dst}: {olculen.get(va_hex)}')
            tumu = [x for lst in olculen.values() for x in lst]
            self.assertIn('sbiedll.dll', tumu, f'{ad}: sbiedll eksik')

    def _va_of(self, s, ad):
        b = s['beklenen']['akis_uzunluklari']
        pe = PE32(s['altin'])
        blg = next(x for x in pe.bolumler if x.ad == ad)
        return blg.va

    # ------------------------------------------------------------------ 7
    def test_07_import_mod_b_y17_key_geri_kazanimi(self):
        """Ayar C — Mod B: Y17 4-dilim saldırısı BİLİNEN key'i geri kazanır."""
        s = self.sonuc['C_y17_sifreli']
        b = s['beklenen']['y17']
        i = s['import']
        self.assertEqual(i['duzmetin_dll'], {}, 'Mod B ayarında düzmetin olmaz')
        self.assertTrue(i['mod'].startswith('B'), i['mod'])
        self.assertGreaterEqual(len(i['y17_saldırı']), 2)
        ilk = i['y17_saldırı'][0]
        self.assertEqual(ilk['key'], b['key'], 'key geri kazanılamadı')
        self.assertEqual(ilk['kaynak'], 'ham_dosya',
                         'V333 düzeni: ham kopya önce bulunmalı')
        self.assertEqual(ilk['konum'], int(b['ham_kopya_ham'], 16),
                         'ham kopya konumu saptı')
        self.assertEqual(ilk['metin'], 'api-ms-win-crt-environment-l1-1-0.dll')
        # akış-içi şifreli tablo da çözülebilmeli (özgün .rdata'daki kopya)
        akis_bulgu = [x for x in i['y17_saldırı']
                      if x['kaynak'] == b['akis_kaynak']]
        if akis_bulgu:                      # ham bulgu ≥2 ise erken dönüş — bilgi
            self.assertEqual(akis_bulgu[0]['key'], b['key'])

    # ------------------------------------------------------------------ 8
    def test_08_iat_sing_uzA1(self):
        """Ayar B — .UzA1 IAT işaretçi tablosu: 24 geçerli RVA dwordu."""
        s = self.sonuc['B_sing_iat']
        b = s['beklenen']['iat']
        self.assertEqual(s['import']['iat']['bolum'], b['bolum'])
        self.assertEqual(s['import']['iat']['gecerli_rva_dword'],
                         b['gecerli_rva_dword'])
        self.assertEqual(s['tespit']['parmak_izi']['iat_ipucu']['bolum'],
                         '.UzA1', 'tespit IAT ipucu .UzA1 olmalı')

    # ------------------------------------------------------------------ 9
    def test_09_oep_adaylar_ve_bilinen(self):
        """Kabul 4 — OEP aday listesi gerçekle eşit; aile-bilinen yolu ölçülür."""
        for ad, s in self.sonuc.items():
            b = s['beklenen']
            o = s['oep']
            self.assertEqual(sorted(o['adaylar']), sorted(b['adaylar']),
                             f'{ad}: aday listesi saptı')
            self.assertIn(b['oep_rva'], o['adaylar'],
                          f'{ad}: gerçek OEP adaylarda değil')
            self.assertEqual(o['bilinen_adayda'], b['oep_bilinen_eslesme'], ad)
            if b['oep_32_32']:
                self.assertTrue(o['dogrulama_32']['birebir_32'],
                                f'{ad}: 32/32 doğrulama başarısız')
                self.assertTrue(o['durum'].startswith('DOĞRULANDI'), ad)
            else:
                self.assertIn('insan onayı', o['durum'], f'{ad}: {o["durum"]}')

    # ------------------------------------------------------------------ 10
    def test_10_oep_duzurt_kabul(self):
        """Ayar A — doğrulanmış adayla --oep-duzurt: EP yazılır (0x9EB0)."""
        m, cikanlar = boru_hatti(
            self.dosyalar['A_mob_temel'],
            ('tespit', 'lzma', 'bolum', 'import', 'oep'), self.kb,
            self.dir + '_oep', True)
        self.assertNotIn('hata', m, m.get('hata'))
        self.assertIn('unpacked_oep.exe', cikanlar)
        with open(cikanlar['unpacked_oep.exe'], 'rb') as f:
            self.assertEqual(PE32(f.read()).ep_rva, 0x9EB0)

    # ------------------------------------------------------------------ 11
    def test_11_oep_duzurt_red(self):
        """Ayar D — doğrulanmamış çoklu adayla --oep-duzurt REDDEDİLİR (B6)."""
        m, cikanlar = boru_hatti(
            self.dosyalar['D_hizasiz_coklu_aday'],
            ('tespit', 'lzma', 'bolum', 'import', 'oep'), self.kb,
            self.dir + '_oep', True)
        self.assertIn('hata', m, 'reddedilmeliydi (yanlış EP riski)')
        self.assertEqual(m['hata']['asama'], 'oep')
        self.assertNotIn('unpacked_oep.exe', cikanlar)
        self.assertIn('unpacked.exe', cikanlar)   # unpack kendisi tamamdır

    # ------------------------------------------------------------------ 12
    def test_12_tohum_kosusu_saglam(self):
        """Aşama B bağımlılığı — tohum taraması üretilmiş dosyalarda da koşar."""
        for ad, s in self.sonuc.items():
            t = s['tohum']
            self.assertIn('site_sayisi', t, f'{ad}: tohum raporu yok')
            self.assertIsInstance(t['site_sayisi'], int, ad)
            self.assertGreaterEqual(t['site_sayisi'], 0, ad)
            self.assertIn(t.get('bolum_secimi', ''), ('aile-profili',
                                                      'otomatik'), ad)

    # ------------------------------------------------------------------ 13
    def test_13_altin_acilmis_teshisi(self):
        """Kapalı döngünün dönüş yönü — altın dosya ACILMIS teşhis edilir."""
        for ad, s in self.sonuc.items():
            t = tespit_asamasi(PE32(s['altin']), self.kb)
            self.assertTrue(t['teshis'].startswith('ACILMIS'),
                            f'{ad}: {t["teshis"]}')

    # ------------------------------------------------------------------ 14
    def test_14_cli_duman_tam_hat(self):
        """Tek komut: python3 -m vmp394 unpack <üretilmiş dosya> → rc 0."""
        r = subprocess.run(
            [sys.executable, '-m', 'vmp394', 'unpack',
             self.dosyalar['A_mob_temel'], '--stage', 'all',
             '--cikti-dizin', os.path.join(KOK, 'out', 'test_v470_cli')],
            cwd=KOK, capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)

    # ------------------------------------------------------------------ 15
    def test_15_kb_capraz_sha256(self):
        """K3 — KB karsi_uretim.yaml sha256'leri yeniden-üretimle eşit (drift yok)."""
        kayit = self.kb.get('karsi_uretim', {}).get('ayarlar', {})
        self.assertEqual(len(kayit), len(ayar_listesi()),
                         'KB ayar kaydı eksik/çok')
        for ad, (_, _, b) in self.kapsuller.items():
            self.assertIn(ad, kayit, f'KBde {ad} yok')
            k = kayit[ad]
            self.assertEqual(k['packed_sha256'], b['packed_sha256'],
                             f'{ad}: packed sha drift')
            self.assertEqual(k['altin_sha256'], b['altin_sha256'],
                             f'{ad}: altın sha drift')
            self.assertEqual(k['akis_sayisi'], b['akis_sayisi'], ad)

    # ------------------------------------------------------------------ 16
    def test_16_havuz_dosyalari_kararli(self):
        """Havuz dosyaları (work/karsi_uretim) üretime bayt-özdeş kalır."""
        if not os.path.isdir(HAVUZ):
            self.skipTest('havuz üretilmemiş (scripts/v470_karsi_uretim.py)')
        for ad, (packed, altin, b) in self.kapsuller.items():
            for ek, veri, sha_alan in (('packed', packed, 'packed_sha256'),
                                       ('altin', altin, 'altin_sha256')):
                yol = os.path.join(HAVUZ, f'{ad}_{ek}.dll')
                self.assertTrue(os.path.isfile(yol), f'{yol} yok')
                with open(yol, 'rb') as f:
                    self.assertEqual(hashlib.sha256(f.read()).hexdigest(),
                                     b[sha_alan], f'{ad}_{ek} havuz sapması')


if __name__ == '__main__':
    unittest.main(verbosity=2)
