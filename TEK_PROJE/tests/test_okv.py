"""test_okv — Aşama OKV (V476+V477 · H4-2a/b) birim + altın testleri.

Sentetik fikstür (K7-3 disiplini): kayıt dizisi + konumsal-XOR isim
şifresi + K önyüklemesi, BİLİNEN K ile üretilir → araç K'yı ve import
tablosunu referanssız geri kazanmalı.

Gerçek-ikili test (altın): IMGUIM paketli dosyasında kayıt dizisi ≥600,
K == okv.yaml'daki kanıtlı 33 bayt, referanssız import ≥250 girdi
(V477 canlı ölçümüyle eşleşme).
"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import KOK, pe_uret  # noqa: E402
from vmp394 import kb as kb_modul  # noqa: E402
from vmp394.asama_okv import (  # noqa: E402
    ep_alani_ofseti, import_tablosu, kayit_dizisi_bul, k_onyukle,
    oep_yapisal_puanla, _duzmetin_adaylari)

IMGUIM_PAK = os.path.join(KOK, 'work', 'vmpliproje', 'ImguimDemo.vmp.exe')

# ── sentetik fikstür parametreleri ─────────────────────────────────────
K_TEST = bytes.fromhex(
    '4d7f21a9c0ffee15deadbeef91557aa1c3d4e5f60718293a4b5c6d7e8f90a1b2'
    'c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2')
# Sözcük-çeşnili isimler: hiçbir ikili, ilk 12 konumda 11+ konum örtüşmez
# (tek-karakter-farklı çiftler 'j'↔'A' sınıfı yanlış-K adayı üretir —
# v477_13 ders notu) ve ilk karakterler tekildir.
ISIMLER = [b'QuasarFluxNine', b'ZenithVectorTwo', b'CobaltHarborSix',
           b'LumenCipherOne', b'NebulaForgeTen', b'TundraSignalFox',
           b'ArdentPivotFour', b'VectorNovaSeven', b'MistralCoveEight',
           b'SableOrbitTwelve', b'HelixDriftEleven',
           b'PrismVaultThirteen']
# kısa isimler (6-7 karakter — gerçek CRT grubu analojisi: temiz-çözüm
# skorlaması 12-baytlık önek adayları için kısa isimlere ihtiyaç duyar)
KISA_ISIMLER = [b'fwrite', b'strcpy', b'calloc', b'realloc', b'getchar',
                b'memset']
DLLLER = [b'USER32.dll', b'KERNEL32.dll', b'GDI32.dll']

VM_VA, VM_VSZ = 0x300000, 0x200000        # VM bölümü (düzmetin CRT grubu)
EP_VA, EP_VSZ, EP_RSZ = 0x30000, 0x200000, 0x40000   # EP bölümü (kayıt dizisi)
TEXT_VA, TEXT_RSZ = 0x1000, 0x2000


def _fikstur_uret():
    """Kayıt dizisi + şifreli isim-blob'ları + düzmetin CRT grubu içeren
    sentetik paketli-benzeri PE üret (bilinen K ile)."""
    def sifrele(metin):
        return bytes(c ^ K_TEST[j] for j, c in enumerate(metin + b'\x00'))

    # EP-bölümü ham içeriği — TEK tampon:
    # [dolgu 0x1000][kayıt dizisi][0x40 sonlandırıcı][şifreli blob'lar]
    # [düzmetin DLL adları][0x41 dolgusu]
    kayit_bas = 0x1000
    # kayıtlar önce (uzunluk biliniyor): 3 grup başı + 12 isim + 6 kısa
    n_kayit = len(DLLLER) + len(ISIMLER) + len(KISA_ISIMLER)
    blob_bolge = kayit_bas + 12 * n_kayit + 0x40
    # blob yerleşimi
    blob_konum = {}
    ofset = blob_bolge
    for dll in DLLLER:
        blob_konum[dll] = ofset
        ofset += len(dll) + 1
    for isim in ISIMLER + KISA_ISIMLER:
        blob_konum[isim] = ofset
        ofset += len(isim) + 1
    # kayıt dizisi: INTERLEAVED — her DLL grubu başı + 4 üye isim kaydı;
    # kuyrukta kısa isim kayıtları (GDI32 grubunun devamı)
    kayitlar = []
    for gi, dll in enumerate(DLLLER):
        kayitlar.append((EP_VA + blob_konum[dll],
                         EP_VA + blob_konum[dll], VM_VA + 0x100))
        for isim in ISIMLER[gi * 4:(gi + 1) * 4]:
            kayitlar.append((0, EP_VA + blob_konum[isim],
                             VM_VA + 0x1000 + 0x10 * len(kayitlar)))
    for isim in KISA_ISIMLER:
        kayitlar.append((0, EP_VA + blob_konum[isim],
                         VM_VA + 0x1000 + 0x10 * len(kayitlar)))
    ham = bytearray(kayit_bas)
    for dw1, dw2, t in kayitlar:
        ham += struct.pack('<III', dw1, dw2, t)
    ham += b'\x00' * 0x40                    # sonlandırıcı (geçersiz src)
    for dll in DLLLER:                        # şifreli grup başlıkları
        ham += sifrele(dll)
    for isim in ISIMLER + KISA_ISIMLER:      # şifreli isim blob'ları
        ham += sifrele(isim)
    # düzmetin DLL adları (bootstrap girdisi — IMGUIM .]9M analoji)
    ham += b'\x00'.join(DLLLER) + b'\x00'
    ham += b'\x41' * (EP_RSZ - len(ham))
    ep = bytes(ham[:EP_RSZ])

    # VM bölümü içeriği: düzmetin CRT grubu (bootstrap girdisi)
    vm_icerik = b'\x90' * 0x100
    vm_icerik += b'\x00'.join(ISIMLER + KISA_ISIMLER) + b'\x00'
    vm_icerik = vm_icerik + b'\x11' * (0x100000 - len(vm_icerik) + 0x1000)

    bolumler = [
        {'ad': '.text', 'vsz': TEXT_RSZ, 'va': TEXT_VA, 'rsz': TEXT_RSZ,
         'icerik': b'\xcc' * TEXT_RSZ},
        {'ad': '.retX', 'vsz': EP_VSZ, 'va': EP_VA, 'rsz': EP_RSZ,
         'icerik': ep},
        {'ad': '.vmX', 'vsz': VM_VSZ, 'va': VM_VA, 'rsz': 0x100000,
         'icerik': vm_icerik[:0x100000]},
    ]
    ep_rva = EP_VA + 0x10                    # EP, EP-bölümü içinde
    veri = pe_uret(bolumler, ep_rva, dll=True)
    return veri, {i: EP_VA + blob_konum[i] for i in ISIMLER}


class TestKayitDizisiVeK(unittest.TestCase):
    """Sentetik fikstürde tam zincir: kayıt tarama → K → import tablosu."""

    @classmethod
    def setUpClass(cls):
        cls.veri, cls.blob_rva = _fikstur_uret()
        from vmp394.pe32 import PE32
        cls.pak_pe = PE32(cls.veri)
        cls.kayitlar, cls.baglam = kayit_dizisi_bul(cls.pak_pe, cls.veri, {})

    def test_01_ep_ve_vm_bolumleri(self):
        self.assertEqual(self.baglam.get('ep_bolumu'), '.retX')
        self.assertEqual(self.baglam.get('vm_bolumu'), '.vmX')

    def test_02_kayit_dizisi_bulundu(self):
        # 21 tasarım kaydı (3 grup başı + 12 isim + 6 kısa) — toleranslı
        self.assertGreaterEqual(len(self.kayitlar), 21,
                                f"kayıt: {len(self.kayitlar)}")

    def test_03_k_onukleme_referanssiz(self):
        ep_bolum = [b for b in self.pak_pe.bolumler if b.ad == '.retX'][0]
        ham = self.veri[ep_bolum.ham:ep_bolum.ham + ep_bolum.rsz]
        vm = [b for b in self.pak_pe.bolumler if b.ad == '.vmX'][0]
        vm_icerik = self.veri[vm.ham:vm.ham + vm.rsz]
        k, detay = k_onyukle(self.kayitlar, ham, ep_bolum.va, vm_icerik)
        self.assertIsNotNone(k, f"K önyüklemesi başarısız: {detay}")
        # Y464 güvencesi: çapraz-destekli önek K[0..11]; çapa-oylaması
        # bu fikstürde 16 bayta kadar uzar (≥16 karakterli 4 çapa isim)
        self.assertEqual(k[:16], K_TEST[:16])
        self.assertGreaterEqual(detay.get('k_boyut', 0), 16)

    def test_04_import_tablosu(self):
        ep_bolum = [b for b in self.pak_pe.bolumler if b.ad == '.retX'][0]
        ham = self.veri[ep_bolum.ham:ep_bolum.ham + ep_bolum.rsz]
        tablo, dll_grup = import_tablosu(self.kayitlar, ham, ep_bolum.va,
                                         ep_bolum.va + ep_bolum.rsz,
                                         K_TEST[:40])
        # INTERLEAVED grup düzeni: USER32 grubunun ilk 4 üyesi
        self.assertIn('USER32.dll!QuasarFluxNine', tablo.values())
        self.assertIn('KERNEL32.dll!ArdentPivotFour', tablo.values())
        self.assertIn('GDI32.dll!PrismVaultThirteen', tablo.values())
        self.assertIn('GDI32.dll!memset', tablo.values())
        self.assertGreaterEqual(len(tablo), 18)
        self.assertGreaterEqual(len(dll_grup), 3)


class TestYardimcilar(unittest.TestCase):

    def test_oep_yapisal_puanla(self):
        # int3-dolgu + prolog → yüksek puan; saçma rel32 → ceza
        iyi = bytearray(b'\xcc\xcc\xcc\xcc' + b'\x90' * 8
                        + b'\x55\x8b\xec' + b'\x90' * 9)
        kotu = bytearray(b'\x41' * 4 + b'\x90' * 8
                         + b'\xe8\x05\x00\x00\x00' + b'\x90' * 6)

        class Mt:  # sahte bölüm
            ham, va = 0, 0
        p_iyi = oep_yapisal_puanla(iyi, Mt, 4)
        p_kotu = oep_yapisal_puanla(kotu, Mt, 4)
        self.assertGreater(p_iyi, 0)
        self.assertLess(p_kotu, p_iyi)

    def test_ep_alani_ofseti(self):
        # sentetik PE: e_lfanew@0x3c = 0x80 → EP alanı 0x80+24+16
        buf = bytearray(0x100)
        struct.pack_into('<I', buf, 0x3c, 0x80)
        self.assertEqual(ep_alani_ofseti(bytes(buf)), 0x80 + 40)


@unittest.skipUnless(os.path.isfile(IMGUIM_PAK),
                     'IMGUIM paketli ikilisi yok (work/vmpliproje)')
class TestIMGUIMAltin(unittest.TestCase):
    """Gerçek-ikili altın: entegre OKV aşaması V477 ölçümünü geri üretir."""

    @classmethod
    def setUpClass(cls):
        from vmp394.pe32 import PE32
        from vmp394.asama_lzma import lzma_asamasi
        kb = kb_modul.kb_yukle()
        with open(IMGUIM_PAK, 'rb') as f:
            cls.veri = f.read()
        cls.pak_pe = PE32(cls.veri)
        cls.akislar, _d, _k = lzma_asamasi(cls.pak_pe, kb)
        cls.kayitlar, cls.baglam = kayit_dizisi_bul(cls.pak_pe, cls.veri,
                                                    cls.akislar)

    def test_01_kayit_dizisi(self):
        self.assertGreaterEqual(len(self.kayitlar), 600,
                                f"kayıt: {len(self.kayitlar)}")
        self.assertEqual(self.baglam.get('ep_bolumu'), '.]9M')
        self.assertEqual(self.baglam.get('vm_bolumu'), '.Okv')

    def test_02_k_referanssiz_altin(self):
        kb = kb_modul.kb_yukle()
        k_altin = kb['okv']['imguim_olcumleri']['K_kanitli_33']
        ep_bolum = [b for b in self.pak_pe.bolumler
                    if b.ad == self.baglam['ep_bolumu']][0]
        ham = self.veri[ep_bolum.ham:ep_bolum.ham + ep_bolum.rsz]
        vm = [b for b in self.pak_pe.bolumler
              if b.ad == self.baglam['vm_bolumu']][0]
        okv = self.akislar.get(vm.va) or self.veri[vm.ham:vm.ham + vm.rsz]
        k, detay = k_onyukle(self.kayitlar, ham, ep_bolum.va, okv)
        self.assertIsNotNone(k, f"K önyüklemesi başarısız: {detay}")
        self.assertEqual(k.hex()[:66], k_altin,
                         'K ≠ V477 kanıtlı 33 baytlık önek')

    def test_03_referanssiz_import(self):
        kb = kb_modul.kb_yukle()
        ep_bolum = [b for b in self.pak_pe.bolumler
                    if b.ad == self.baglam['ep_bolumu']][0]
        ham = self.veri[ep_bolum.ham:ep_bolum.ham + ep_bolum.rsz]
        vm = [b for b in self.pak_pe.bolumler
              if b.ad == self.baglam['vm_bolumu']][0]
        okv = self.akislar.get(vm.va) or self.veri[vm.ham:vm.ham + vm.rsz]
        k, _detay = k_onyukle(self.kayitlar, ham, ep_bolum.va, okv)
        tablo, dll_grup = import_tablosu(self.kayitlar, ham, ep_bolum.va,
                                         ep_bolum.va + ep_bolum.rsz, k)
        self.assertGreaterEqual(len(tablo), 250,
                                f"import girdisi: {len(tablo)} (V477: 266)")
        self.assertGreaterEqual(len(dll_grup), 10)
        # bilinen örnekler (V477-13 canlı ölçümü)
        degerler = set(tablo.values())
        self.assertTrue(any('MessageBoxA' in v for v in degerler))


if __name__ == '__main__':
    unittest.main()


@unittest.skipUnless(
    os.path.isfile(os.path.join(KOK, 'work', 'binaries',
                                 'metin2-mobware-v3.dll')),
    'aile ikilileri yok (work/binaries)')
class TestAileEnvanteriO79(unittest.TestCase):
    """Ö79 (TEK PROJE entegrasyon keşfi): OKV kayıt dizisi + konumsal-XOR
    isim şifresi AİLE-GENELİDİR — MOB/SING/SING2/IMGUIM 4/4 örnekte
    referanssız çalışır. Her örnekte bilinen bir isim çapraz teyitli:

      MOB   : PathStripPathA  (V390 mini-IAT 0x105cd000 listesiyle)
      SING  : D3DXVec4Transform (V376 modül envanteri d3dx9_43 ile)
      SING2 : D3DXVec4Transform (V473 soy analizi d3dx9_43 ile)
    """

    ORNEKLER = [
        ('MOB', 'metin2-mobware-v3.dll', 'PathStripPathA'),
        ('SING', 'Singularity_final.dll', 'D3DXVec4Transform'),
        ('SING2', 'Singularity.vmp.dll', 'D3DXVec4Transform'),
    ]

    @classmethod
    def setUpClass(cls):
        from vmp394.pe32 import PE32
        from vmp394.asama_lzma import lzma_asamasi
        kb = kb_modul.kb_yukle()
        cls.durumlar = {}
        for ad, dosya, teyit in cls.ORNEKLER:
            yol = os.path.join(KOK, 'work', 'binaries', dosya)
            if not os.path.isfile(yol):
                continue
            with open(yol, 'rb') as f:
                veri = f.read()
            pak_pe = PE32(veri)
            akislar, _d, _k = lzma_asamasi(pak_pe, kb)
            kayitlar, baglam = kayit_dizisi_bul(pak_pe, veri, akislar)
            ep_bolum = [b for b in pak_pe.bolumler
                        if b.ad == baglam.get('ep_bolumu')][0]
            ham = veri[ep_bolum.ham:ep_bolum.ham + ep_bolum.rsz]
            vm = [b for b in pak_pe.bolumler
                  if b.ad == baglam.get('vm_bolumu')][0]
            okv = akislar.get(vm.va) or veri[vm.ham:vm.ham + vm.rsz]
            k, _detay = k_onyukle(kayitlar, ham, ep_bolum.va, okv)
            tablo, _grup = (import_tablosu(kayitlar, ham, ep_bolum.va,
                                           ep_bolum.va + ep_bolum.rsz, k)
                            if k else ({}, {}))
            cls.durumlar[ad] = {'kayit': len(kayitlar), 'K': k,
                                'tablo': tablo, 'teyit': teyit}

    def test_01_dort_ornekte_tamam(self):
        for ad, _dosya, _teyit in self.ORNEKLER:
            with self.subTest(ornek=ad):
                d = self.durumlar.get(ad)
                if d is None:
                    self.skipTest(f'{ad} ikilisi yok')
                self.assertIsNotNone(d['K'], f'{ad}: K önyüklemesi başarısız')
                self.assertGreaterEqual(d['kayit'], 300)
                self.assertGreaterEqual(len(d['tablo']), 250)

    def test_02_bilinen_isim_teyitleri(self):
        for ad, _dosya, _teyit in self.ORNEKLER:
            with self.subTest(ornek=ad):
                d = self.durumlar.get(ad)
                if d is None:
                    self.skipTest(f'{ad} ikilisi yok')
                self.assertTrue(any(d['teyit'] in v for v in d['tablo'].values()),
                                f"{ad}: {d['teyit']} çözülmedi")

    def test_03_k_dosya_basina_ozgu(self):
        """V477 kuralı: K dosya-başına özgü — aile üyeleri farklı K taşır."""
        k_lar = [bytes(d['K']) for d in self.durumlar.values() if d['K']]
        if len(k_lar) >= 2:
            for i in range(len(k_lar)):
                for j in range(i + 1, len(k_lar)):
                    self.assertNotEqual(k_lar[i][:12], k_lar[j][:12])
