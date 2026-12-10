"""test_surum — V471/V473 sürüm matrisi testleri.

Kapsam: KB yapısı · matris komutu (4 gerçek örnek + 1 özgün) · IMGUIM çift
doğrulaması (GENELLEME KANITI: ilk aile-dışı dosyada veri bölümleri bayt-özdeş
+ .text dif sabitleri + CRT 32/32) · SING2 iç-tutarlılık (özgün çift YOK —
V473) · profil sınıflaması · universalAllver bekleyen slotları · CLI duman.
Kanıt: V471-0a/0b/0c (Ö27-Ö43) + V473-0/1 (Ö44-Ö51) · imzalar_v2.yaml · altin.yaml
"""
import json
import os
import struct
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import KOK  # noqa: E402
from vmp394 import kb as kb_modul  # noqa: E402
from vmp394.asama_oep import oep_asamasi  # noqa: E402
from vmp394.asama_surum import matris_olustur, parmak_izi, profil_siniflandir  # noqa: E402
from vmp394.asama_tespit import tespit_asamasi  # noqa: E402
from vmp394.asama_lzma import lzma_asamasi  # noqa: E402
from vmp394.pe32 import PE32  # noqa: E402

IMGUIM_PAK = os.path.join(KOK, 'work', 'vmpliproje', 'ImguimDemo.vmp.exe')
IMGUIM_ORJ = os.path.join(KOK, 'work', 'vmpliproje', 'ImguimDemo.exe')
MOB = os.path.join(KOK, 'work', 'binaries', 'metin2-mobware-v3.dll')
SING = os.path.join(KOK, 'work', 'binaries', 'Singularity_final.dll')
SING2 = os.path.join(KOK, 'work', 'binaries', 'Singularity.vmp.dll')


class SurumKBTest(unittest.TestCase):
    """Yapısal testler — ikili gerektirmez (fresh clone'da da koşar)."""

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        kb_modul.kb_dogrula(cls.kb)

    def test_imzalar_v2_yapi(self):
        iv2 = self.kb['imzalar_v2']
        self.assertEqual(set(iv2['profiller']), {'MOB', 'SING', 'SING2', 'IMGUIM'})
        self.assertEqual(len(iv2['ornekler']), 5)
        for ad, blg in iv2['ornekler'].items():
            for alan in ('yol', 'sha256', 'profil', 'tespit'):
                self.assertIn(alan, blg, f'{ad}.{alan} eksik')

    def test_sing2_olcumler_yapi(self):
        """SING2 ölçüm bloğu (V473) — iç-tutarlılık kanıtı alanları tam."""
        s2 = self.kb['imzalar_v2']['sing2_olcumler']
        self.assertEqual(s2['akis_uzunluklari'],
                         {'text': 837120, 'rdata': 700928,
                          'data': 6191616, 'fyb0': 3585024})
        self.assertEqual(s2['oep']['aday_rva'], '0xc81a0')
        self.assertEqual(s2['kalici_iat_fyb1']['gecerli_rva'], 32)
        self.assertEqual(s2['kalici_iat_fyb1']['hepsi_ep_bolumu_fyb2'], 32)
        self.assertEqual(s2['reloc']['tip3_highlow'], s2['reloc']['eski_sing_tip3'])
        self.assertEqual(s2['tohum']['site_sayisi'], 2719)

    def test_motor_degismezleri(self):
        sabitler = self.kb['imzalar_v2']['motor_uyumlulugu']['sabitler']
        self.assertGreaterEqual(len(sabitler), 5)
        # props baytı çapraz: imzalar ↔ lzma ↔ imzalar_v2 sabitleri
        birlesik = ' '.join(sabitler)
        self.assertIn('5d 00 00 00 01', birlesik)

    def test_universalallver_slot(self):
        ua = self.kb['imzalar_v2']['universalallver']
        self.assertEqual(ua['durum'], 'bekliyor')
        self.assertEqual(ua['gereken_ornek'], 12)

    def test_imguim_cift_sabitleri_altinla_capraz(self):
        """imzalar_v2 ↔ altin.yaml IMGUIM sabitleri eşit (K3 çapraz-tutarlılık)."""
        iv2 = self.kb['imzalar_v2']['imguim_cift_dogrulama']
        alt = self.kb['altin']['imguim_cift_kabul_v471']
        self.assertEqual(iv2['text_dif']['ham_fark_bayt'],
                         alt['text_dif_sabitleri']['ham_fark_bayt'])
        self.assertEqual(iv2['text_dif']['islev_bolge_sayisi'],
                         alt['text_dif_sabitleri']['islev_bolge_sayisi'])
        self.assertEqual(iv2['text_dif']['import_jmp_ff25'],
                         alt['text_dif_sabitleri']['import_jmp_ff25'])
        self.assertEqual(iv2['text_dif']['import_call_ff15'],
                         alt['text_dif_sabitleri']['import_call_ff15'])
        self.assertEqual(iv2['crt']['rva'], alt['crt_rva'])

    def test_oep_exe_imzasi_kb(self):
        """exe-crt imzası desen_ara motoruyla koşulabilir biçimde."""
        desen = self.kb['oep']['exe_crt_imzasi']['bayt']
        ornek = bytes.fromhex('e8950df5ffe9b1fdffff') + b'\xcc\xcc'
        self.assertEqual(kb_modul.desen_ara(ornek, desen), [0])
        # imza-zayıf kontrol: e9-e9 zinciri eşleşmemeli
        yanlis = b'\xe9\x00\x00\x00\x00\xe9\x00\x00\x00\x00\xcc\xcc'
        self.assertEqual(kb_modul.desen_ara(yanlis, desen), [])


@unittest.skipUnless(os.path.isfile(IMGUIM_PAK) and os.path.isfile(IMGUIM_ORJ),
                     'IMGUIM çifti yok (work/vmpliproje)')
class ImguimCiftTest(unittest.TestCase):
    """GENELLEME KANITI — ilk aile-dışı canlı örnek (V471-0b/0c)."""

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        kb_modul.kb_dogrula(cls.kb)
        cls.pe_pak = PE32(open(IMGUIM_PAK, 'rb').read())
        cls.akislar, cls.detay, _ = lzma_asamasi(cls.pe_pak, cls.kb)
        cls.pe_orj = PE32(open(IMGUIM_ORJ, 'rb').read())
        cls.orj = open(IMGUIM_ORJ, 'rb').read()
        cls.text = cls.akislar[0x1000]

    def test_akis_sayisi_ve_uzunluklar(self):
        self.assertEqual(len(self.akislar), 7)
        uz = {hex(dst): len(a) for dst, a in self.akislar.items()}
        self.assertEqual(uz['0x1000'], 752128)      # .text
        self.assertEqual(uz['0xe8000'], 10378752)   # .Okv (sıkıştırılmış VM bölümü)

    def test_veri_bolumleri_bayt_ozdes(self):
        """Ö27/Ö28 — .data/.tls/.00cfg akışları özgün bölüm içerikleriyle eşit."""
        for ad, dst in (('.data', 0xdc000), ('.tls', 0xe6000),
                        ('.00cfg', 0xe7000)):
            b = next(x for x in self.pe_orj.bolumler if x.ad == ad)
            icerik = self.orj[b.ham:b.ham + b.rsz]
            self.assertEqual(self.akislar[dst], icerik,
                             f'{ad} akış↔özgün bayt-özdeş değil')

    def test_text_dif_sabitleri(self):
        """Ö35/Ö40 — .text difi ölçülmüş sabitlere eşit (drift = sapma)."""
        o_text = self.orj[0x400:0x400 + 0xb7a00]
        self.assertEqual(len(o_text), len(self.text))
        ham, i, n = [], 0, len(o_text)
        while i < n:
            if o_text[i] != self.text[i]:
                j = i
                while j < n and o_text[j] != self.text[j]:
                    j += 1
                ham.append([i, j - i])
                i = j
            else:
                i += 1
        self.assertEqual(sum(u for _, u in ham), 2284)
        bolgeler = []
        for s, u in ham:
            if bolgeler and s - (bolgeler[-1][0] + bolgeler[-1][1]) <= 32:
                bolgeler[-1][1] = s + u - bolgeler[-1][0]
            else:
                bolgeler.append([s, u])
        self.assertEqual(len(bolgeler), 162)
        ff25 = sum(1 for s, _ in bolgeler
                   if o_text[s:s + 2] == b'\xff\x25')
        ff15 = sum(1 for s, _ in bolgeler
                   if o_text[s:s + 2] == b'\xff\x15')
        self.assertEqual((ff25, ff15), (4, 149))

    def test_crt_32_bayt_saglam(self):
        """Ö41 — CRT başlangıcı (0xb1dcd) çözülmüş .text'te bayt-özdeş."""
        referans = kb_modul.bayt_dizisi(
            self.kb['oep']['bilinen_dosyalar']['IMGUIM_paketli']
            ['dogrulama_32bayt'])
        off = 0xb1dcd - 0x1000
        self.assertEqual(self.text[off:off + 32], referans)

    def test_tespit_muhtemel_3_5(self):
        """Aile-dışı dosyada doğru davranış: S1-S3 evet, S4-S5 hayır."""
        t = tespit_asamasi(self.pe_pak, self.kb)
        self.assertTrue(t['teshis'].startswith('PACKED'))
        self.assertEqual(t['guven'], '3/5')
        self.assertTrue(t['imzalar']['S1_rsz0_deseni'])
        self.assertTrue(t['imzalar']['S2_lzma_props'])
        self.assertTrue(t['imzalar']['S3_ep_vm_akisinda'])
        self.assertFalse(t['imzalar']['S4_ad_ailesi'])
        self.assertFalse(t['imzalar']['S5_32bit_dll'])

    def test_parmak_izi_ve_profil(self):
        oz = parmak_izi(self.pe_pak, self.akislar, self.kb)
        self.assertEqual(oz['dll_bayragi'], 0)
        self.assertEqual(oz['akis_sayisi'], 7)
        self.assertEqual(oz['ad_ailesi'], 'yok')
        self.assertEqual(oz['kalici_iat_bolumu'], 1)
        self.assertEqual(oz['idata_bolumu'], 1)
        self.assertEqual(oz['reloc_bolumu'], 0)
        self.assertEqual(profil_siniflandir(oz, self.kb), 'IMGUIM')

    def test_oep_exe_yolu(self):
        """Ö31/Ö41 — EXE yolu: 3 CRT adayı + sha-bilinen + 32/32 + thunk."""
        import hashlib
        girdi_sha = hashlib.sha256(open(IMGUIM_PAK, 'rb').read()).hexdigest()
        o = oep_asamasi(self.pe_pak, self.akislar, self.kb,
                        girdi_sha=girdi_sha)
        self.assertEqual(o['giris_turu'][:7], 'exe-crt')
        self.assertIn('0xb1dcd', o['adaylar'])
        self.assertTrue(o['bilinen_adayda'])
        self.assertTrue(o['dogrulama_32']['birebir_32'])
        self.assertEqual(o['aile_bilinen_oep'], '0x1a9b')
        bd = o['bilinen_dosya']
        self.assertEqual(bd['oep_rva'], '0x1a9b')
        self.assertEqual(bd['crt_rva'], '0xb1dcd')
        self.assertFalse(bd['thunk']['hedef_crt_mi'],
                         'EP thunk özgün CRT\'ye değil VM\'ye dönük olmalı')

    def test_orijinal_temiz(self):
        """Özgün dosya TEMIZ teşhis edilmeli (yanlış-pozitif yok)."""
        t = tespit_asamasi(self.pe_orj, self.kb)
        self.assertFalse(t['teshis'].startswith('PACKED'))


@unittest.skipUnless(os.path.isfile(MOB) and os.path.isfile(SING)
                     and os.path.isfile(IMGUIM_PAK),
                     'gerçek ikililer yok (work/)')
class MatrisTest(unittest.TestCase):
    """matris_olustur — bilinen tüm örnekler üzerinde uçtan-uca."""

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        kb_modul.kb_dogrula(cls.kb)
        cls.m = matris_olustur(kb=cls.kb)

    def test_tum_ornekler_tamam(self):
        self.assertEqual(self.m['ozet']['ornek_sayisi'], 5)
        self.assertEqual(self.m['ozet']['uyumsuz'], [])
        self.assertEqual(self.m['ozet']['tamam'], 4)

    def test_profil_ayristirmasi(self):
        """Dört gerçek örnek dört FARKLI profili kesin ayırmalı."""
        profiller = {s['ornek']: s.get('profil')
                     for s in self.m['satirlar']}
        self.assertEqual(profiller['MOB_gercek'], 'MOB')
        self.assertEqual(profiller['SING_gercek'], 'SING')
        self.assertEqual(profiller['SING2_gercek'], 'SING2')
        self.assertEqual(profiller['IMGUIM_paketli'], 'IMGUIM')
        self.assertEqual(profiller['IMGUIM_orijinal'], None)

    def test_motor_degismezleri_satirlarda(self):
        for s in self.m['satirlar']:
            if 'degismezler' not in s:
                continue
            d = s['degismezler']
            self.assertTrue(d['props_tekil'], f"{s['ornek']} props tekil değil")
            self.assertTrue(d['akislar_bos_degil'])
            self.assertEqual(d['src_yorumu'], 'rva')

    def test_cli_matris_duman(self):
        r = subprocess.run(
            [sys.executable, '-m', 'vmp394', 'matris'],
            cwd=KOK, capture_output=True, text=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn('tamam: 4', r.stdout)


@unittest.skipUnless(os.path.isfile(SING2), 'SING2 ikilisi yok (work/)')
class SING2IcTutarlilikTest(unittest.TestCase):
    """V473 — Singularity.vmp.dll (.fyb ailesi): özgün çift YOK.

    Kanıt modu: iç-tutarlılık + eski SING_final referansıyla yapısal paralellik
    (Ö44-Ö51): kalıcı-IAT rolü · reloc koruma · OEP prolog · .rsrc farkı.
    """

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        kb_modul.kb_dogrula(cls.kb)
        cls.veri = open(SING2, 'rb').read()
        cls.pe = PE32(cls.veri)
        cls.t = tespit_asamasi(cls.pe, cls.kb)
        cls.akislar, cls.detay, _kanit = lzma_asamasi(cls.pe, cls.kb)

    def test_tespit_kesin_5_5(self):
        """Ö44: .fyb ailesi KB'ye eklenince S4 artık eşleşir → 5/5."""
        self.assertTrue(self.t['teshis'].startswith('PACKED'))
        imzalar = self.t['imzalar']
        dogru = sum(1 for k in ('S1_rsz0_deseni', 'S2_lzma_props',
                                'S3_ep_vm_akisinda', 'S4_ad_ailesi',
                                'S5_32bit_dll') if imzalar[k])
        self.assertEqual(dogru, 5)

    def test_profil_sing2(self):
        """Ö46: parmak izi SING2 profiliyle birebir."""
        oz = parmak_izi(self.pe, self.akislar, self.kb)
        self.assertEqual(profil_siniflandir(oz, self.kb), 'SING2')

    def test_akis_uzunluklari(self):
        """Ö47: 4 akış — uzunluklar KB ölçümleriyle tam eş."""
        self.assertEqual(len(self.akislar), 4)
        self.assertEqual(list(self.akislar),
                         [0x1000, 0xce000, 0x17a000, 0x766000])
        s2 = self.kb['imzalar_v2']['sing2_olcumler']['akis_uzunluklari']
        for ad, dst in (('text', 0x1000), ('rdata', 0xce000),
                        ('data', 0x17a000), ('fyb0', 0x766000)):
            self.assertEqual(len(self.akislar[dst]), s2[ad],
                             f'{ad} uzunluğu eş değil')

    def test_oep_dllmain_prolog(self):
        """Ö45: OEP 0xc81a0 — DllMain maskeli imza, tek aday; EP yazımı B6'yı bekler."""
        o = oep_asamasi(self.pe, self.akislar, self.kb)
        self.assertEqual(o['adaylar'], ['0xc81a0'])

    def test_kalici_iat_rol_paraleli(self):
        """Ö48: .fyb1 dword'ları .fyb2'ye (EP bölümü) işaret eder — .UzA1 rol paraleli."""
        import struct
        b = [x for x in self.pe.bolumler if x.ad == '.fyb1'][0]
        ham = self.veri[b.ham:b.ham + b.rsz]
        n = len(ham) // 4
        dw = struct.unpack('<%dI' % n, ham[:n * 4])
        fyb2 = [x for x in self.pe.bolumler if x.ad == '.fyb2'][0]
        gecerli = [d for d in dw if d and fyb2.va <= d < fyb2.va + fyb2.vsz]
        self.assertEqual(len(gecerli), 32)

    def test_reloc_korunmus(self):
        """Ö49: reloc blokları GERÇEK — 185 tip-3 girdi, eski SING ile özdeş sayı."""
        import struct
        b = [x for x in self.pe.bolumler if x.ad == '.reloc'][0]
        rel = self.veri[b.ham:b.ham + b.rsz]
        i, tip3 = 0, 0
        while i + 8 <= len(rel):
            rva, boyut = struct.unpack_from('<II', rel, i)
            if boyut == 0 or boyut > len(rel) - i:
                break
            for j in range(i + 8, i + boyut, 2):
                if struct.unpack_from('<H', rel, j)[0] >> 12 == 3:
                    tip3 += 1
            i += boyut
        self.assertEqual(tip3, 185)

    def test_kimlik_dizileri_soy(self):
        """Ö50: aynı yazılım soyu — decode .rdata xinput + decode .fyb0 sbiedll."""
        rdata = self.akislar[0xce000]
        self.assertIn(b'xinput1_4.dll', rdata)
        self.assertIn(b'metin2_map_c1', rdata)
        # sbiedll decode .fyb0 akışında (ham rsz=0 — MOB .retard0 paraleli)
        self.assertIn(b'sbiedll.dll', self.akislar[0x766000])


if __name__ == '__main__':
    unittest.main(verbosity=2)
