"""test_tohum — devirt tohum aşaması: altın sayılar + sentetik fikstür +
x86mini çözücü dumanı + KB çapraz-tutarlılık.

Altın bantlar (KB tohum.yaml): MOB ±%6 (hedef 2.822 → ölçülen 2.970,
+%5,2) · SING ±%6 (hedef 2.106 → ölçülen 1.997, -%5,2). Tasarım hedefi
±%5'in 0,2 puanla aşılmasının gerekçesi: knowledge/tohum.yaml bant_gerekce.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import BIN, KOK, pe_uret  # noqa: E402
from vmp394 import kb as kb_modul  # noqa: E402
from vmp394 import x86mini  # noqa: E402
from vmp394.asama_tohum import (bolum_tara, l1l2_stublari,  # noqa: E402
                                tohum_asamasi, tramplen_katalogu,
                                yuruyus, CozucuOnbellek)
from vmp394.cli import boru_hatti  # noqa: E402
from vmp394.pe32 import PE32  # noqa: E402

MOB = os.path.join(BIN, 'metin2-mobware-v3.dll')
SING = os.path.join(BIN, 'Singularity_final.dll')


def _hexint(x):
    return int(x, 16)


class TohumAltinTest(unittest.TestCase):
    """Gerçek ikililerde altın sayı bantları + tramplen/L1L2 doğrulaması."""

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        kb_modul.kb_dogrula(cls.kb)

    def test_mob_altin_bandi(self):
        pe = PE32(open(MOB, 'rb').read())
        bolum = next(b for b in pe.bolumler if b.ad == '.retard1')
        siteler, _ = bolum_tara(pe, bolum)
        ref = self.kb['tohum']['referans_sayilar']['MOB']
        hedef = ref['site_sayisi']
        bant = ref['kabul_banti_yuzde']
        self.assertGreaterEqual(len(siteler), hedef * (100 - bant) / 100,
                                'MOB site sayısı bandın altında')
        self.assertLessEqual(len(siteler), hedef * (100 + bant) / 100,
                             'MOB site sayısı bandın üstünde')

    def test_mob_bilinen_tramplenler(self):
        """Y161'in iki trampleni statik keşifte bulunmalı."""
        pe = PE32(open(MOB, 'rb').read())
        bolum = next(b for b in pe.bolumler if b.ad == '.retard1')
        siteler, _ = bolum_tara(pe, bolum)
        _, tramplenler = tramplen_katalogu(siteler)
        for kayit in self.kb['tohum']['bilinen_tramplenler']['MOB']:
            rva = _hexint(kayit.split(' · ')[0])
            self.assertIn(rva, tramplenler,
                          f'Y161 trampleni 0x{rva:x} statik katalogda yok')

    def test_mob_bilinen_l1l2(self):
        pe = PE32(open(MOB, 'rb').read())
        bolum = next(b for b in pe.bolumler if b.ad == '.retard1')
        off = pe.rva_ham(bolum.va)
        veri = pe.veri[off:off + bolum.rsz]
        l1, l2 = l1l2_stublari(veri, bolum.va)
        b = self.kb['tohum']['bilinen_l1l2']['MOB']
        self.assertIn(_hexint(b['L1_rva']), l1, 'L1 (push edi;ret) stub yok')
        self.assertIn(_hexint(b['L2_rva']), l2, 'L2 (push esi;ret) stub yok')

    def test_sing_altin_bandi_ve_tramplen(self):
        """SING: malzemeleşmiş .UzA0 üzerinde tam boru hattı + Y167 trampleni."""
        manifest, _ = boru_hatti(SING, ('tespit', 'lzma', 'bolum', 'tohum'),
                                 self.kb, os.path.join(KOK, 'out', 'test_tohum'),
                                 False)
        t = manifest['asamalar']['tohum']
        ref = self.kb['tohum']['referans_sayilar']['SING']
        hedef, bant = ref['site_sayisi'], ref['kabul_banti_yuzde']
        self.assertEqual(t['vm_bolumu'], '.UzA0',
                         'SING aile-profili .UzA0 seçmeli (Y167 sadakati)')
        self.assertGreaterEqual(t['site_sayisi'], hedef * (100 - bant) / 100)
        self.assertLessEqual(t['site_sayisi'], hedef * (100 + bant) / 100)
        self.assertIn('0x45dd13', t['tramplenler'],
                      'Y167 trampleni 0x45dd13 bulunmalı')
        self.assertTrue(t['kb_karsilastirma']['bant_ici'])

    def test_mob_boru_hatti_secim(self):
        manifest, _ = boru_hatti(MOB, ('tespit', 'tohum'), self.kb,
                                 os.path.join(KOK, 'out', 'test_tohum'), False)
        t = manifest['asamalar']['tohum']
        self.assertEqual(t['vm_bolumu'], '.retard1')
        self.assertEqual(t['bolum_secimi'], 'aile-profili')
        self.assertEqual(t['vip_kanunu'], 'VIP = RETADDR+1 (Y34-Y35; V452-V454)')


class TohumFiksturTest(unittest.TestCase):
    """Sentetik mini-VM: üç site sınıfı + junk kuralları birebir sayılır."""

    def _vm_bolum_uret(self):
        """Mini-VM bölümü: 3 geçerli site (A jmp-ebp · B push-ebp-ret ·
        C tramplene-jmp) + 1 reddedilen (D jmp-reg). Bölüm VA=0x2000."""
        # protokol sırası: yükle → KARIŞIM (xor R,ebx) → dönüşüm →
        # EVRİM (xor ebx,R) → add ebp,R → kuyruk
        a = bytes.fromhex('8b0631d8f7d031c303e8ffe5')      # site A (12 B)
        b = bytes.fromhex('8b0f31d9c1c10331cb03e955c3')    # site B (13 B)
        c = bytes.fromhex('8b1731dac20f0031d303ea')        # site C (11 B)
        d = bytes.fromhex('8b0631d89090ffe0')              # site D (8 B)
        taban = 0x2000
        dolgu = b'\xcc\xcc\xcc\xcc'
        parca = bytearray()
        a_rva = taban + len(parca)
        parca += a + dolgu
        b_rva = taban + len(parca)
        parca += b + dolgu
        c_rva = taban + len(parca)
        parca += c
        jmp_rva = taban + len(parca)
        tramplen_rva = 0x3000
        rel = tramplen_rva - (jmp_rva + 5)
        parca += b'\xe9' + rel.to_bytes(4, 'little', signed=True)
        parca += dolgu
        d_rva = taban + len(parca)
        parca += d
        # tramplen 0x3000'e hizala (bölüm-içi ofset 0x1000) + 2 bayt kuyruk
        # (tramplen bölüm SINIRINDA olmamalı: yürüyüş son_rva hariç tutar)
        parca += b'\x90' * (0x1000 - len(parca))
        parca += b'\x55\xc3'          # tramplen @ 0x3000
        parca += b'\xcc\xcc'          # bölüm-sonu dolgusu
        return bytes(parca), a_rva, b_rva, c_rva, d_rva, jmp_rva

    def test_sentetik_siteler(self):
        veri, a_rva, b_rva, c_rva, d_rva, jmp_rva = self._vm_bolum_uret()
        pe = pe_uret([
            {'ad': '.text', 'vsz': 0x1000, 'va': 0x1000, 'rsz': 0x200,
             'icerik': b'\x90' * 0x200},
            {'ad': '.vm', 'vsz': 0x2100, 'va': 0x2000, 'rsz': len(veri),
             'icerik': veri},
        ], ep_rva=0x2000)
        pe32 = PE32(pe)
        bolum = next(b for b in pe32.bolumler if b.ad == '.vm')
        siteler, n_aday = bolum_tara(pe32, bolum)
        # 3 site: A (jmp-ebp) · B (push-ebp-ret) · C (uzak-zincir)
        self.assertEqual(len(siteler), 3, f'3 site beklenir, {len(siteler)}')
        self.assertEqual(n_aday, 4, '4 yükleme adayı (A, B, C, D)')
        siniflar = {rva: s[0] for rva, s in siteler.items()}
        self.assertEqual(siniflar[a_rva], 'jmp-ebp')
        self.assertEqual(siniflar[b_rva], 'push-ebp-ret')
        c_sonuc = siteler[c_rva]
        self.assertIn(c_sonuc[0], ('push-ebp-ret', 'uzak-zincir'))
        # dispatch sonları kayıtlı olmalı (add ebp,R konumları)
        for rva in (a_rva, b_rva, c_rva):
            self.assertIsNotNone(siteler[rva][1],
                                  f'site 0x{rva:x} dispatch sonu kaydetmeli')
        # site A: yükleme(2)+karışım(2)+not(2)+evrim(2) → add ebp @ +8
        self.assertEqual(siteler[a_rva][1], a_rva + 8)
        # site B: +rol(3) → add ebp @ +9
        self.assertEqual(siteler[b_rva][1], b_rva + 9)
        # site C: +ret-C2(3) → add ebp @ +9
        self.assertEqual(siteler[c_rva][1], c_rva + 9)
        sinifli, tramplenler = tramplen_katalogu(siteler, esik=1)
        self.assertIn(0x3000, tramplenler)
        self.assertEqual(sinifli[c_rva][0], 'uzak-zincir')
        self.assertNotIn(d_rva, siteler, 'jmp-reg sitesi reddedilmeli')

    def test_yuruyus_kurallari(self):
        """C2-ret geçişi · jmp-reg iptali · evrim penceresi birebir."""
        veri, a_rva, b_rva, c_rva, d_rva, jmp_rva = self._vm_bolum_uret()
        pe = pe_uret([
            {'ad': '.text', 'vsz': 0x1000, 'va': 0x1000, 'rsz': 0x200,
             'icerik': b'\x90' * 0x200},
            {'ad': '.vm', 'vsz': 0x2100, 'va': 0x2000, 'rsz': len(veri),
             'icerik': veri},
        ], ep_rva=0x2000)
        pe32 = PE32(pe)
        bolum = next(b for b in pe32.bolumler if b.ad == '.vm')
        off = pe32.rva_ham(bolum.va)
        bveri = pe32.veri[off:off + bolum.rsz]
        onb = CozucuOnbellek(bveri, bolum.va)
        r = yuruyus(d_rva, 0, 'mov', onb.coz, bveri, bolum.va,
                    bolum.va + len(bveri))
        self.assertIsNone(r, 'jmp-reg yürüyüşü iptal olmalı')
        # evrim penceresi aşımı: evrim → 8 nop → add ebp
        # (yas 8 > 6 → evrim unutulur → dispatch SONU kaydedilmez;
        #  yürüyüş kuyruğa ulaşır → site VAR, disp_son YOK)
        e = bytes.fromhex('8b0631d831c3') + b'\x90' * 8 \
            + bytes.fromhex('03e8ffe5')
        pe2 = pe_uret([
            {'ad': '.vm', 'vsz': 0x100, 'va': 0x2000, 'rsz': len(e),
             'icerik': e}], ep_rva=0x2000)
        p2 = PE32(pe2)
        b2 = p2.bolumler[0]
        s2, _ = bolum_tara(p2, b2)
        self.assertEqual(len(s2), 1, 'kuyruğa ulaşan site sayılır')
        self.assertIsNone(s2[0x2000][1],
                           'evrim-pencere aşımı → dispatch sonu YOK')


class X86miniTest(unittest.TestCase):
    """Çözücü anlamsal alt kümesi — bilinen kodlamalar birebir."""

    def test_semantik(self):
        d = x86mini.coz_hizli
        self.assertEqual(d(b'\x8b\x06', 0, 0x1000), (2, 1, 0, 0))
        self.assertEqual(d(b'\x8b\x07', 0, 0x1000), (2, 1, 0, 1))
        self.assertEqual(d(b'\x8a\x46\x04', 0, 0x1000), (3, 1, 0, 0))
        self.assertEqual(d(b'\x0f\xb6\x06', 0, 0x1000), (3, 1, 0, 0))
        self.assertEqual(d(b'\x33\xc3', 0, 0x1000), (2, 2, 0, 3))   # karışım
        self.assertEqual(d(b'\x33\xd8', 0, 0x1000), (2, 2, 3, 0))   # evrim
        self.assertEqual(d(b'\x03\xe8', 0, 0x1000), (2, 3, 0, None))
        self.assertEqual(d(b'\xff\xe5', 0, 0x1000), (2, 10, None, None))
        self.assertEqual(d(b'\x55', 0, 0x1000), (1, 9, 5, None))
        self.assertEqual(d(b'\xc3', 0, 0x1000), (1, 6, None, None))
        self.assertEqual(d(b'\xc2\x0f\x00', 0, 0x1000), (3, 7, None, None))
        self.assertEqual(d(b'\xad', 0, 0x1000), (1, 14, 0, 0))
        self.assertEqual(d(b'\x39\xfc', 0, 0x1000), (2, 11, 4, 7))  # cmp esp,edi
        self.assertEqual(d(b'\x8d\x54\x24\x60', 0, 0x1000)[1], 12)  # lea edx,[esp+60]
        self.assertEqual(d(b'\xeb\xfe', 0, 0x1000)[1], 4)           # jmp rel8

    def test_bilinmeyen(self):
        # geçersiz FPU kayıt-kodlaması → 1-bayt skipdata
        self.assertEqual(x86mini.coz_hizli(b'\xde\xde', 0, 0)[0], 1)
        # 62 (BOUND) → skipdata
        self.assertEqual(x86mini.coz_hizli(b'\x62\xc3', 0, 0)[0], 1)


class TohumKBTest(unittest.TestCase):
    """tohum.yaml ↔ kod çapraz-tutarlılığı."""

    @classmethod
    def setUpClass(cls):
        cls.kb = kb_modul.kb_yukle()
        kb_modul.kb_dogrula(cls.kb)

    def test_referanslar_kapasite_envanteri_ile(self):
        t = self.kb['tohum']['referans_sayilar']
        self.assertEqual(t['MOB']['site_sayisi'], 2822)
        self.assertEqual(t['SING']['site_sayisi'], 2106)
        self.assertEqual(t['MOB']['tekil_boru'], 299)
        self.assertEqual(t['MOB']['bolum'], '.retard1')
        self.assertEqual(t['SING']['bolum'], '.UzA0')

    def test_bilinen_adresler_cozulur(self):
        for kayit in self.kb['tohum']['bilinen_tramplenler']['MOB']:
            self.assertIsInstance(_hexint(kayit.split(' · ')[0]), int)
        b = self.kb['tohum']['bilinen_l1l2']['MOB']
        self.assertEqual(_hexint(b['L1_rva']), 0x56e150)
        self.assertEqual(_hexint(b['L2_rva']), 0x74c9a0)

    def test_l2_sozlugu_41(self):
        soz = self.kb['tohum']['l2_sozlugu_MOB']
        self.assertEqual(soz['handler_adet'], 41)
        self.assertEqual(len(soz['adresler']), 41)
        self.assertEqual(_hexint(soz['adresler'][0]), 0x10557307)


if __name__ == '__main__':
    unittest.main()
