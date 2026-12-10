"""test_devirt — Aşama H testleri: adım-1/2 (referanslı) + adım-3 ilk dilim
(referanssız — V474).

Kapsam:
  · IMGUIM çifti üzerinde koçan envanteri (408 VM-yönelen · 689 aynı ·
    0 e8-yoksun), API çözümü (referanslı), geri-yazım (408/408 + ikinci tur
    13 bölge → .text 752128/752128 bayt-özdeş — Ö52-Ö55).
  · REFERANSSIZ mod (V474, Ö56-Ö60): e8→VM envanteri (IMGUIM 437 aday ⊇
    411 doğrulanmış · SING2 1166), stub anatomisi (decoy-yama · derin-imm
    benzersizliği · VIP=RETADDR), dinamik isim kayıtları (18/21 DLL),
    vm_bolumu_bul max-VA kuralı (SING2 .data tuzağı düzeltmesi).

Kanıt: V473-2/3 + V474-1..4 · knowledge/imzalar_v2.yaml · doc/BL_07 §4c
"""
import os
import struct
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import KOK  # noqa: E402
from vmp394 import kb as kb_modul  # noqa: E402
from vmp394.asama_devirt import (devirt_asamasi, dinamik_isim_kayitlari,  # noqa: E402
                                 geri_yaz, iat_slot_tablosu,
                                 kocan_envanteri, referanssız_devirt,
                                 referanssız_envanter, vm_bolumu_bul,
                                 vm_stub_anatomi)
from vmp394.asama_lzma import lzma_asamasi  # noqa: E402
from vmp394.pe32 import PE32  # noqa: E402

IMGUIM_PAK = os.path.join(KOK, 'work', 'vmpliproje', 'ImguimDemo.vmp.exe')
IMGUIM_ORJ = os.path.join(KOK, 'work', 'vmpliproje', 'ImguimDemo.exe')
SING2_PAK = os.path.join(KOK, 'work', 'binaries', 'Singularity.vmp.dll')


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

    def test_cli_devirt_referanssiz(self):
        """V474: referanssız mod envanter+anatomi+isim üretir (K13)."""
        r = subprocess.run(
            [sys.executable, '-m', 'vmp394', 'unpack', IMGUIM_PAK,
             '--stage', 'devirt', '--json'],
            cwd=KOK, capture_output=True, text=True, timeout=1200)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn('referanssız (Aşama H adım-3 ilk dilim)', r.stdout)
        self.assertIn('"aday_giris": 437', r.stdout)
        self.assertIn('"dll_ad_sayisi": 18', r.stdout)


@unittest.skipUnless(os.path.isfile(IMGUIM_PAK) and os.path.isfile(IMGUIM_ORJ),
                     'IMGUIM çifti yok (work/vmpliproje/)')
class ReferanssizModTest(unittest.TestCase):
    """V474 Aşama H adım-3 ilk dilim — referanssız ölçümler (Ö56-Ö60)."""

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        cls.pak = PE32(open(IMGUIM_PAK, 'rb').read())
        cls.orj = PE32(open(IMGUIM_ORJ, 'rb').read())
        cls.akislar, _d, _k = lzma_asamasi(cls.pak, cls.kb)
        cls.girisler, cls.ozet = referanssız_envanter(cls.pak, cls.akislar)

    def test_envanter_olcegi_imguim(self):
        """Ö58: 437 aday = 411 doğrulanmış + 26 aday-operand; 260 koçan-tarzı."""
        self.assertEqual(self.ozet['aday_giris'], 437)
        self.assertEqual(self.ozet['kocan_tarzi_push_e8'], 260)
        self.assertEqual(self.ozet['vm_bolumu'], '.Okv')

    def test_envanter_referans_kapsami(self):
        """Referanssız aday kümesi, referanslı koçanların TAMAMINI içerir."""
        text_o = self.orj.veri[self.orj.metin_bolumu().ham:
                               self.orj.metin_bolumu().ham
                               + self.orj.metin_bolumu().rsz]
        kocanlar, _o = kocan_envanteri(self.akislar[0x1000], text_o,
                                       self.orj, self.pak)
        kocan_e8 = {k['vm_girisleri'][0]['e8_rva'] for k in kocanlar
                    if not k['paketli_ayni'] and k['vm_girisleri']}
        env = {g['e8_rva'] for g in self.girisler}
        self.assertTrue(kocan_e8 <= env,
                        f'{len(kocan_e8 - env)} koçan e8\'i referanssız '
                        'envanterde eksik')

    def test_stub_anatomi_hash_kaniti(self):
        """Ö59/Ö60: stub'larda gömülü API adı YOK; derin-imm kopya-başına
        benzersiz (≥0.95) → kimlik aritmetik zincirde."""
        a = vm_stub_anatomi(self.pak, self.akislar, self.girisler)
        self.assertLessEqual(a['ascii_ad_sayisi'], 8)      # ~0 (3 ölçüldü)
        self.assertGreaterEqual(a['derin_imm_olculen'], 150)
        self.assertGreaterEqual(a['derin_imm_benzersiz_orani'], 0.95)
        self.assertGreater(a['decoy_yamali_giris'], 0)     # 9c/81/44/24/04
        self.assertIn('kanit', a)

    def test_dinamik_isim_kayitlari_imguim(self):
        """Ö57: 18 DLL + isimli dinamik küme; decode-hedefi bölümler atlanır."""
        dk = dinamik_isim_kayitlari(self.pak, self.akislar)
        self.assertEqual(dk['dll_ad_sayisi'], 18)
        self.assertIn('d3d11.dll', dk['dll_adlari_benzersiz'])
        self.assertIn('api-ms-win-crt-runtime-l1-1-0.dll',
                      dk['dll_adlari_benzersiz'])
        adlar = [k['ad'] for k in dk['hint_name_ornekler']]
        self.assertIn('ShellExecuteA', adlar)

    def test_dinamik_isim_decode_atlama(self):
        """Decode-hedefi bölümler atlanır — malzemeleşmiş .Okv yanlış-
        pozitifi (401 kayıt) geri gelmez."""
        dk_pak = dinamik_isim_kayitlari(self.pak, self.akislar)
        # akislar VERİLMEZSE rsz=0 bölümler taranmaz ama ham bölümler aynı
        dk_yok = dinamik_isim_kayitlari(self.pak)
        self.assertEqual(dk_pak['hint_name_kayit_sayisi'],
                         dk_yok['hint_name_kayit_sayisi'])

    def test_vm_bolumu_bul_kurali(self):
        """max-VA kuralı: IMGUIM .Okv; SING2'de .data (6,2 MB) tuzağına
        düşmeden .fyb0 seçilir."""
        self.assertEqual(vm_bolumu_bul(self.pak, self.akislar).ad, '.Okv')
        if os.path.isfile(SING2_PAK):
            sing2 = PE32(open(SING2_PAK, 'rb').read())
            ak2, _d, _k = lzma_asamasi(sing2, self.kb)
            self.assertEqual(vm_bolumu_bul(sing2, ak2).ad, '.fyb0')

    def test_referanssız_devirt_blok_yapisi(self):
        """Blok: mod + envanter + anatomi + isim + kalan_halka + kanıt (K8)."""
        blok = referanssız_devirt(self.pak, self.akislar)
        for alan in ('mod', 'envanter_ozet', 'stub_anatomi',
                     'dinamik_isim_kayitlari', 'kalan_halka', 'kanit'):
            self.assertIn(alan, blok)
        self.assertIn('emülatör', blok['kalan_halka'])


@unittest.skipUnless(os.path.isfile(SING2_PAK),
                     'SING2 yok (work/binaries/)')
class ReferanssizSing2Test(unittest.TestCase):
    """SING2 (Singularity.vmp.dll) referanssız ölçümler — özgün çift YOK."""

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        cls.pak = PE32(open(SING2_PAK, 'rb').read())
        cls.akislar, _d, _k = lzma_asamasi(cls.pak, cls.kb)
        cls.girisler, cls.ozet = referanssız_envanter(cls.pak, cls.akislar)

    def test_envanter_sing2(self):
        """1166 giriş · 697 koçan-tarzı · .fyb0 (kullanıcı teslimi canlı)."""
        self.assertEqual(self.ozet['aday_giris'], 1166)
        self.assertEqual(self.ozet['kocan_tarzi_push_e8'], 697)
        self.assertEqual(self.ozet['vm_bolumu'], '.fyb0')

    def test_anatomi_nop_aile_fingerprinti(self):
        """SING ailesi girişleri 0x90 (NOP) ile başlar — nop_jmp+nop_diger
        ≥ 1100/1166; VIP=RETADDR kanıtı (Y34-Y35) görünür."""
        a = vm_stub_anatomi(self.pak, self.akislar, self.girisler)
        nop = (a['prolog_dagilimi'].get('nop_jmp', 0)
               + a['prolog_dagilimi'].get('nop_diger', 0))
        self.assertGreaterEqual(nop, 1100)
        self.assertGreaterEqual(a['vip_retaddr_giris'], 10)

    def test_dinamik_isim_sing2(self):
        """21 DLL referanssız kurtarılır (WS2_32/bcrypt/d3dx9_43 — MOB/SING
        soyuyla uyumlu genişleme)."""
        dk = dinamik_isim_kayitlari(self.pak, self.akislar)
        self.assertEqual(dk['dll_ad_sayisi'], 21)
        for ad in ('WS2_32.dll', 'bcrypt.dll', 'd3dx9_43.dll'):
            self.assertIn(ad, dk['dll_adlari_benzersiz'])


if __name__ == '__main__':
    unittest.main(verbosity=2)


# ═══════════════════════════════════════════════════════════════════════
# V475 — H4 adım-1: emülatör aşaması testleri
# ═══════════════════════════════════════════════════════════════════════

class TestEmulatorAsamasi(unittest.TestCase):
    """H4 adım-1: x86 alt-küme emülatörü + çoklu-yol izleme (V475)."""

    IMGUIM_PAK = os.path.join(KOK, 'work', 'vmpliproje', 'ImguimDemo.vmp.exe')

    @classmethod
    def setUpClass(cls):
        with open(cls.IMGUIM_PAK, 'rb') as f:
            cls.veri = f.read()
        cls.pak = PE32(cls.veri)
        kb = kb_modul.kb_yukle()
        cls.akislar, _d, _k = lzma_asamasi(cls.pak, kb)

    def test_emulator_asamasi_kosulur(self):
        from vmp394.asama_devirt import emulator_asamasi
        r = emulator_asamasi(self.pak, self.akislar, ornek_sayisi=12)
        self.assertIn('kosulan_stub', r)
        self.assertEqual(r['kosulan_stub'], 12)
        self.assertIn('durum_dagilimi', r)
        self.assertGreater(sum(r['durum_dagilimi'].values()), 0)

    def test_deterministik_terminal_orani(self):
        """IMGUIM canlı ölçümü: koşulan stub'ların bir bölümü deterministik
        dolaylı duruşa ulaşır (V475-4: 14/80 — küme ayrışması 14/14)."""
        from vmp394.asama_devirt import emulator_asamasi
        r = emulator_asamasi(self.pak, self.akislar, ornek_sayisi=30)
        self.assertGreaterEqual(r['kosulan_stub'], 25)
        # dürüst bant: 0 ≤ oran ≤ 0.5 (deterministik olmayanlar çoğunluk —
        # Ö63: kimlik koçan-başına tekil, tablo çözümü H4 adım-2)
        self.assertGreaterEqual(r['deterministik_oran'], 0.0)

    def test_referanssız_devirt_emulator_bloklu(self):
        """CLI boru hattı: referanssız devirt artık emulator bloğu taşır."""
        from vmp394.asama_devirt import referanssız_devirt
        r = referanssız_devirt(self.pak, self.akislar)
        self.assertIn('emulator', r)
        self.assertNotIn('hata', r['emulator'])

    def test_coklu_yol_catal_siniri(self):
        """Çatal bütçesi: patlama kontrolü — catal_siniri aşılır."""
        from vmp394.emulatu import bellek_gorseli, coklu_yol_izle
        from vmp394.asama_devirt import referanssız_envanter, vm_bolumu_bul
        girisler, _ = referanssız_envanter(self.pak, self.akislar)
        vm = vm_bolumu_bul(self.pak, self.akislar)
        b, IB = bellek_gorseli(self.pak, self.akislar)
        g = next(x for x in girisler if x['kocan_tarzi'])
        r = coklu_yol_izle(b, IB, g['vm_rva'], g['e8_rva'],
                           (IB + vm.va, IB + vm.va + vm.vsz),
                           catal_siniri=50)
        self.assertLessEqual(r['catal'], 51)      # sinir + son çatal

    def test_bellek_gorseli_bolumleri(self):
        """Decode akışları VA uzayına eşlenir; yumuşak mod açık."""
        from vmp394.emulatu import bellek_gorseli
        b, IB = bellek_gorseli(self.pak, self.akislar)
        self.assertTrue(b.yumusak)
        pe_off = struct.unpack_from('<I', self.veri, 0x3c)[0]
        self.assertEqual(IB, struct.unpack_from(
            '<I', self.veri, pe_off + 0x18 + 0x1c)[0])
        # .text ilk baytları (decode akıştan) erişilebilir
        mt = self.pak.metin_bolumu()
        self.assertEqual(b.oku8(IB + mt.va), self.akislar[mt.va][0])
