# -*- coding: utf-8 -*-
"""test_idata — Aşama İDATA testleri (V479 · H4-2c · Y467-Y473).

Kapsam: K-kuyruk sözlük-düzeltmesi (Y467) · yuva keşfi (Y468: text-tarama +
idata-yürüyüş) · grup eşleme (Y469) · boşluk-yerleştirme (Y470) · yapı-çıktı
inşası + gidiş-dönüş (Y473) · TLS/LoadConfig düzeltmeleri (Y471/Y472) ·
IMGUIM altın kabulü (Y458 ölçüm kuralı: %100 yuva-isim).
"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.ortak import KOK, pe_uret

from vmp394 import kb as kb_modul
from vmp394.asama_idata import (
    DIZI_KOSU_UST, SAGLAM_K, bosluk_yerlestir, grup_dizi_esle,
    idata_yapisini_insa, k_kuyruk_duzelt, kayit_gruplari,
    referans_import_tablosu, sifresiz_yuvalar, tls_ve_dd_duzelt,
    yuva_tara_text, yuva_yuruyus_idata)
from vmp394.pe32 import PE32

IMGUIM_PAK = os.path.join(KOK, 'work', 'vmpliproje', 'ImguimDemo.vmp.exe')
IMGUIM_ORJ = os.path.join(KOK, 'work', 'vmpliproje', 'ImguimDemo.exe')
IMGUIM_V2_SABLON = os.path.join(KOK, 'out')


# ── Y467: K-kuyruk sözlük-düzeltmesi ──────────────────────────────────

class TestY467KKuyrukDuzeltme(unittest.TestCase):
    """Sözlük-oylamalı K kuyruk düzeltmesi — sentetik bilinen-düzmetin."""

    def _sentetik(self):
        """45 baytlık gerçek K; 33-bayt kanıtlı önek + bozuk kuyruk."""
        import random
        rnd = random.Random(4747)
        k_gercek = bytes(rnd.randrange(256) for _ in range(45))
        isimler = [b'InitializeCriticalSectionAndSpinCount',
                   b'_invalid_parameter_noinfo_noreturn',
                   b'_register_thread_local_exe_atexit_callback',
                   b'QueryPerformanceCounter']
        ham = bytearray(0x400)
        kayitlar = []
        dw2 = 0x80
        for isim in isimler:
            blob = bytes(isim[j] ^ k_gercek[j]
                         for j in range(len(isim))) + \
                bytes([0 ^ k_gercek[len(isim)]])
            ham[dw2:dw2 + len(blob)] = blob
            kayitlar.append({'konum': 0, 'dw1': 0, 'dw2': dw2, 'T': 0x1000})
            dw2 += len(blob) + 4
        # bozuk kuyruk: [0..32] doğru, [33..34] yanlış
        k0 = bytes(k_gercek[:SAGLAM_K]) + b'\xAA\xBB'
        return k_gercek, k0, kayitlar, bytes(ham)

    def test_01_kuyruk_duzeltildi(self):
        k_gercek, k0, kayitlar, ham = self._sentetik()
        k, detay = k_kuyruk_duzelt(k0, kayitlar, ham, 0)
        self.assertEqual(len(detay['duzeltmeler']), 2,
                         f"33/34 düzeltilmeli: {detay}")
        self.assertEqual(k[SAGLAM_K:SAGLAM_K + 2], k_gercek[33:35])

    def test_02_uzatma_sozluk_capali(self):
        k_gercek, k0, kayitlar, ham = self._sentetik()
        k, detay = k_kuyruk_duzelt(k0, kayitlar, ham, 0)
        # en uzun sözlük ismi 42 karakter (_register_...) → K 43 bayta uzar
        self.assertGreaterEqual(len(k), 43,
                                f"uzatma yetersiz: {len(k)} · {detay}")
        self.assertEqual(k[:len(k)], k_gercek[:len(k)],
                         'uzatılmış K gerçek K ile örtüşmeli')

    def test_03_kisa_k_dokunulmaz(self):
        k, detay = k_kuyruk_duzelt(b'\x01' * 31, [], b'', 0)
        self.assertEqual(len(k), 31)
        self.assertIn('neden', detay)


# ── Y468: yuva keşfi ──────────────────────────────────────────────────

class TestY468YuvaKesif(unittest.TestCase):

    def test_01_text_tarama(self):
        """ff15/ff25 VA-operandlı çağrılar yuvaları verir (IMGUIM kuralı:
        ImageBase 0x400000 — sentetik taban 0x10000000)."""
        taban = 0x10000000
        text = (b'\x90' * 0x10 +
                b'\xff\x15' + struct.pack('<I', taban + 0x2000) +
                b'\x90' * 4 +
                b'\xff\x25' + struct.pack('<I', taban + 0x2004) +
                b'\x90' * 4 +
                b'\xff\x15' + struct.pack('<I', taban + 0x2000) +  # tekrar
                b'\x90' * 8 +
                b'\xff\x15' + struct.pack('<I', 0x12345678))       # aralık dışı
        pe_bayt = pe_uret([
            {'ad': '.text', 'vsz': 0x1000, 'va': 0x1000, 'rsz': 0x200,
             'icerik': text.ljust(0x200, b'\x90')},
            {'ad': '.idata', 'vsz': 0x1000, 'va': 0x2000, 'rsz': 0x200,
             'icerik': b'\x00' * 0x200},
        ], ep_rva=0x1000)
        pe = PE32(pe_bayt)
        yuvalar = yuva_tara_text(pe_bayt, pe, 0x2000, 0x2008)
        self.assertEqual(yuvalar, {0x2000: 2, 0x2004: 1})

    def test_02_idata_yuruyusu(self):
        """Dizi koşuları toplanır; ilk uzun koşu (şifreli çöp) durdurur."""
        ida = bytearray(0x400)
        # dizi A: 3 yuva @0
        for j in range(3):
            struct.pack_into('<I', ida, j * 4, 0xdead0000 + j)
        # dizi B: 2 yuva @0x20
        for j in range(2):
            struct.pack_into('<I', ida, 0x20 + j * 4, 0xbeef0000 + j)
        # şifreli çöp: 0x40'tan itibaren sürekli dolu (DIZI_KOSU_UST aşan)
        for j in range(0x40, 0x160, 4):
            struct.pack_into('<I', ida, j, 0x12345678)
        diziler = yuva_yuruyus_idata(bytes(ida), 0x2000)
        self.assertEqual(len(diziler), 2, f"dizi: {diziler}")
        self.assertEqual(diziler[0][0], 0x2000)
        self.assertEqual(diziler[0][1], [0x2000, 0x2004, 0x2008])
        self.assertEqual(diziler[1][1], [0x2020, 0x2024])
        # çöp koşusu kesinlikle dahil değil
        tum = [y for _b, ys in diziler for y in ys]
        self.assertNotIn(0x2040, tum)

    def test_03_kosu_ust_siniri(self):
        """DIZI_KOSU_UST sınırındaki dizi kabul edilir; aşan koşu durdurur."""
        ida = bytearray(0x800)
        n = (DIZI_KOSU_UST // 4)          # tam sınırda dolu dword
        for j in range(n):
            struct.pack_into('<I', ida, j * 4, 1)
        diziler = yuva_yuruyus_idata(bytes(ida), 0x2000)
        self.assertEqual(len(diziler), 1)
        self.assertEqual(len(diziler[0][1]), n)


# ── Y469/Y470: eşleme + yerleştirme ───────────────────────────────────

class TestY469Y470Esleme(unittest.TestCase):

    def test_01_ascii_betik_esleme(self):
        """Diziler DLL adına ASCII-betik sıralı: D3DCOMPILER < KERNEL32 <
        USER32 (büyük-harf önce) — IMGUIM ölçümü."""
        gruplar = [('KERNEL32.dll', [('a', 1)] * 4),
                   ('USER32.dll', [('b', 2)] * 5),
                   ('D3DCOMPILER_47.dll', [('c', 3)] * 1)]
        diziler = [(0x3000, [0x3000]), (0x3010, list(range(0x3010, 0x3020, 4))),
                   (0x3040, list(range(0x3040, 0x3054, 4)))]
        eslesme, uyarilar = grup_dizi_esle(gruplar, diziler)
        self.assertEqual(eslesme[0][0], 'D3DCOMPILER_47.dll')
        self.assertEqual(eslesme[1][0], 'KERNEL32.dll')
        self.assertEqual(eslesme[2][0], 'USER32.dll')

    def test_02_bosluk_yerlestir(self):
        """Kayıtlar boşluk yuvasını atlayarak sırayla yerleşir (Y470)."""
        kayitlar = [('a', 1), ('b', 2), ('c', 3), ('d', 4)]
        yuvalar = [0x100, 0x104, 0x108, 0x10c, 0x110]
        atama, kalan_k, kalan_y = bosluk_yerlestir(
            kayitlar, yuvalar, {0x108})
        self.assertEqual(atama, {0x100: 'a', 0x104: 'b', 0x10c: 'c',
                                 0x110: 'd'})
        self.assertEqual(kalan_y, [])

    def test_03_bosluk_yerlestir_tasan(self):
        """Kayıt > yuva: taşan kayıtlar raporlanır (dinamik-yükleme)."""
        kayitlar = [(f'x{i}', i) for i in range(8)]
        yuvalar = [0x100, 0x104]
        atama, kalan_k, _kalan_y = bosluk_yerlestir(kayitlar, yuvalar, set())
        self.assertEqual(len(atama), 2)
        self.assertGreaterEqual(kalan_k, 6)

    def test_04_sifresiz_yuva(self):
        """Değeri geçerli .idata-RVA olan yuvalar boşluk sayılır (Y470)."""
        ida = bytearray(0x100)
        struct.pack_into('<I', ida, 0x00, 0x2050)       # şifresiz (RVA içi)
        struct.pack_into('<I', ida, 0x04, 0xdeadbeef)   # şifreli
        struct.pack_into('<I', ida, 0x08, 0x2060)       # şifresiz
        sonuc = sifresiz_yuvalar(bytes(ida), 0x2000,
                                 [0x2000, 0x2004, 0x2008])
        self.assertEqual(sonuc, {0x2000, 0x2008})

    def test_05_kayit_gruplari_birlesme(self):
        """Aynı adlı gruplar akış sırasında birleşir; grupsuz ('?') düşer."""
        ham = bytearray(0x200)
        kayitlar = []
        # KERNEL32 başlığı + 2 isim
        ham[0x00:0x0d] = b'KERNEL32.dll\x00'
        ham[0x10:0x14] = b'abc\x00'
        kayitlar.append({'konum': 0, 'dw1': 0x2000, 'dw2': 0x2010,
                         'T': 1})
        ham[0x18:0x1c] = b'def\x00'
        kayitlar.append({'konum': 0, 'dw1': 0, 'dw2': 0x2018, 'T': 2})
        # USER32 başlığı + 1 isim
        ham[0x20:0x2b] = b'USER32.dll\x00'
        ham[0x2c:0x30] = b'ghi\x00'
        kayitlar.append({'konum': 0, 'dw1': 0x2020, 'dw2': 0x202c, 'T': 3})
        # ikinci KERNEL32 başlığı + 1 isim (birleşmeli)
        ham[0x40:0x4d] = b'KERNEL32.dll\x00'
        ham[0x50:0x54] = b'jkl\x00'
        kayitlar.append({'konum': 0, 'dw1': 0x2040, 'dw2': 0x2050, 'T': 4})
        # düz XOR anahtarı: K = 0x00 x 40 (isimler düzmetin)
        gruplar, grupsuz = kayit_gruplari(kayitlar, bytes(ham), 0x2000,
                                          0x2200, b'\x00' * 40)
        adlar = [g[0] for g in gruplar]
        self.assertEqual(adlar, ['KERNEL32.dll', 'USER32.dll'])
        k32 = next(g[1] for g in gruplar if g[0] == 'KERNEL32.dll')
        self.assertEqual([a for a, _t in k32], ['abc', 'def', 'jkl'])


# ── Y473: yapı inşası + gidiş-dönüş ───────────────────────────────────

class TestY473InsaGidisDonus(unittest.TestCase):

    def test_01_insa_ve_coz(self):
        """İnşa edilen .idata bağımsız çözümleyiciyle gidiş-dönüş eşit."""
        ida_va, ida_vsz = 0x2000, 0x1000
        diziler = [(0x2000, [0x2000, 0x2004, 0x2008]),      # KERNEL32
                   (0x2040, [0x2040, 0x2044])]              # USER32
        atamalar = {('KERNEL32.dll', 0x2000): {0x2000: 'ReadFile',
                                               0x2004: 'WriteFile',
                                               0x2008: 'CloseHandle'},
                    ('USER32.dll', 0x2040): {0x2040: 'MessageBoxA',
                                             0x2044: 'GetKeyState'}}
        ida = bytearray(ida_vsz)
        # dizi değerleri: şifreli görünümlü
        for _b, ys in diziler:
            for y in ys:
                struct.pack_into('<I', ida, y - ida_va, 0xdeadbeef)
        # dizi-bölgesi sonrası şifreli çöp (temizlenecek)
        ida[0x100:0x200] = b'\xcc' * 0x100
        pe_bayt = pe_uret([
            {'ad': '.text', 'vsz': 0x1000, 'va': 0x1000, 'rsz': 0x200,
             'icerik': b'\x90' * 0x200},
            {'ad': '.idata', 'vsz': ida_vsz, 'va': ida_va, 'rsz': ida_vsz,
             'icerik': bytes(ida)},
        ], ep_rva=0x1000)
        pe = PE32(pe_bayt)
        yeni, detay = idata_yapisini_insa(pe_bayt, pe, atamalar, diziler,
                                          ida_va, ida_vsz)
        self.assertNotIn('hata', detay, f"insa hatası: {detay}")
        # bağımsız çözümleyici (referans_import_tablosu okuyucusu) —
        # ama önce DD[1]'i elle yaz (insa fonksiyonu DD yazmaz)
        yeni2 = bytearray(yeni)
        e_lfanew = struct.unpack_from('<I', yeni2, 0x3c)[0]
        struct.pack_into('<II', yeni2, e_lfanew + 24 + 96 + 8,
                         int(detay['desc_rva'], 16), 3 * 20)
        pe2 = PE32(bytes(yeni2))
        tablo = referans_import_tablosu(bytes(yeni2), pe2)
        beklenen = {
            0x2000: 'KERNEL32.dll!ReadFile',
            0x2004: 'KERNEL32.dll!WriteFile',
            0x2008: 'KERNEL32.dll!CloseHandle',
            0x2040: 'USER32.dll!MessageBoxA',
            0x2044: 'USER32.dll!GetKeyState',
        }
        self.assertEqual(tablo, beklenen, f"gidiş-dönüş: {tablo}")
        self.assertLessEqual(int(detay['son_rva'], 16), ida_va + ida_vsz)

    def test_02_alan_tasmasi(self):
        """Y473: alan yetersizse hata raporu — dosya değişmez."""
        ida_va, ida_vsz = 0x2000, 0x40     # kasıtlı küçük
        diziler = [(0x2000, [0x2000, 0x2004, 0x2008])]
        atamalar = {('KERNEL32.dll', 0x2000): {
            0x2000: 'CokUzunBirIsim' * 8, 0x2004: 'b', 0x2008: 'c'}}
        ida = bytearray(0x200)
        for y in diziler[0][1]:
            struct.pack_into('<I', ida, y - ida_va, 1)
        pe_bayt = pe_uret([
            {'ad': '.text', 'vsz': 0x1000, 'va': 0x1000, 'rsz': 0x200,
             'icerik': b'\x90' * 0x200},
            {'ad': '.idata', 'vsz': ida_vsz, 'va': ida_va, 'rsz': 0x200,
             'icerik': bytes(ida)},
        ], ep_rva=0x1000)
        yeni, detay = idata_yapisini_insa(pe_bayt, PE32(pe_bayt), atamalar,
                                          diziler, ida_va, ida_vsz)
        self.assertIn('hata', detay)
        self.assertEqual(yeni, pe_bayt, 'hata durumunda dosya değişmez')


# ── Y471/Y472: TLS + LoadConfig ───────────────────────────────────────

class TestY471Y472TlsVeDuzelt(unittest.TestCase):

    def test_01_tls_ve_cookie(self):
        """TLS dizisi .tls tabanına kurulur; çerez deseni düzeltilir."""
        taban = 0x10000000
        # .text: mov ecx,[çerez]; mov edi,0xBB40E64E
        text = (b'\x90' * 0x10 +
                b'\x8b\x0d' + struct.pack('<I', taban + 0x3000) +
                b'\xbf' + struct.pack('<I', 0xBB40E64E) + b'\x90' * 8)
        # .rdata: VMP TLS dizisi (Start=0xdead0000, End=0xdead0208)
        rdata = bytearray(0x200)
        struct.pack_into('<6I', rdata, 0x80, 0xdead0000, 0xdead0208,
                         taban + 0x1180, 0, 0, 0)
        # .data: LoadConfig yerine — LoadConfig .rdata içinde @0x180
        struct.pack_into('<I', rdata, 0x180 + 0x60, 0)   # cookie=0
        pe_bayt = pe_uret([
            {'ad': '.text', 'vsz': 0x1000, 'va': 0x1000, 'rsz': 0x200,
             'icerik': text.ljust(0x200, b'\x90')},
            {'ad': '.rdata', 'vsz': 0x1000, 'va': 0x2000, 'rsz': 0x200,
             'icerik': bytes(rdata)},
            {'ad': '.tls', 'vsz': 0x309, 'va': 0x4000, 'rsz': 0x200,
             'icerik': b'\x00' * 0x200},
            {'ad': '.data', 'vsz': 0x1000, 'va': 0x3000, 'rsz': 0x200,
             'icerik': b'\x00' * 0x200},
        ], ep_rva=0x1000)
        # DD[9] → 0x2080 (VMP TLS), DD[6] → 0x2100 (sahte debug),
        # DD[10] → 0x2180 (LoadConfig)
        pe_bayt = bytearray(pe_bayt)
        e_lfanew = struct.unpack_from('<I', pe_bayt, 0x3c)[0]
        dd = e_lfanew + 24 + 96
        struct.pack_into('<II', pe_bayt, dd + 9 * 8, 0x2080, 0x18)
        struct.pack_into('<II', pe_bayt, dd + 6 * 8, 0x2100, 0x38)
        struct.pack_into('<II', pe_bayt, dd + 10 * 8, 0x2180, 0x40)
        pe = PE32(bytes(pe_bayt))
        yeni, detay = tls_ve_dd_duzelt(bytes(pe_bayt), pe)
        # TLS: Start=.tls tabanı, boyut=0x208, Callbacks=0
        t = struct.unpack_from('<6I', yeni, 0x2080 - 0x2000 +
                               next(b.ham for b in pe.bolumler
                                    if b.ad == '.rdata'))
        self.assertEqual(t[0], taban + 0x4000)
        self.assertEqual(t[1] - t[0], 0x208)
        self.assertEqual(t[3], 0)
        # çerez düzeltildi
        self.assertEqual(detay['loadconfig']['cookie_yeni'],
                         hex(taban + 0x3000))
        # DD[6] sıfırlandı
        self.assertEqual(struct.unpack_from('<II', yeni, dd + 6 * 8),
                         (0, 0))


# ── IMGUIM altın — uçtan-uca kabul (Y458 ölçüm kuralı) ───────────────

@unittest.skipUnless(os.path.isfile(IMGUIM_PAK) and os.path.isfile(IMGUIM_ORJ),
                     'IMGUIM altın ikilileri yok (work/vmpliproje)')
class TestIMGUIMAltinIdata(unittest.TestCase):
    """V479 canlı ölçümün kalıcı kanıtı: 163/168 referanssız · 168/168
    kabul · K 43 bayt · DD[1]=0xe4620."""

    @classmethod
    def setUpClass(cls):
        from vmp394.asama_bolum import bolum_asamasi
        from vmp394.asama_lzma import lzma_asamasi
        from vmp394.asama_okv import okv_asamasi
        from vmp394.asama_idata import idata_asamasi
        kb = kb_modul.kb_yukle()
        with open(IMGUIM_PAK, 'rb') as f:
            cls.pak_veri = f.read()
        cls.pak_pe = PE32(cls.pak_veri)
        cls.akislar, _d, _k = lzma_asamasi(cls.pak_pe, kb)
        mat_veri, _malzese = bolum_asamasi(cls.pak_pe, cls.akislar)
        mat_pe = PE32(mat_veri)
        okv = okv_asamasi(cls.pak_pe, cls.pak_veri, cls.akislar, kb,
                          mat_pe=mat_pe, mat_veri=mat_veri,
                          referans_yolu=IMGUIM_ORJ)
        fu2 = okv.pop('_fu2_veri', None)
        assert fu2 is not None, 'FULLUNPACK_v2 üretilemedi (referans?)'
        cls.idt = idata_asamasi(cls.pak_pe, cls.pak_veri, cls.akislar, kb,
                                fu2, PE32(fu2), referans_yolu=IMGUIM_ORJ)

    def test_01_idata_tamam_ve_referanssız_163(self):
        idt = self.idt
        self.assertEqual(idt['durum'], 'tamam', idt.get('neden'))
        self.assertEqual(idt['referanssiz_isim'], '163/168')
        self.assertEqual(idt['K_boyut'], 43)
        # Y467 canlı kanıt: 33/34 düzeltildi (her biri 4 destekli)
        duz = idt['k_kuyruk_duzeltme']['duzeltmeler']
        self.assertEqual([d['konum'] for d in duz], [33, 34])
        self.assertTrue(all(d['oy'] >= 4 for d in duz))

    def test_02_kabul_yuzde100(self):
        kabul = self.idt['kabul_yuva_isim']
        self.assertEqual(kabul['dogru'], 168)
        self.assertEqual(kabul['yanlis'], 0)
        self.assertEqual(kabul['oran'], '%100.0')

    def test_03_yapisal_bütünlük(self):
        """v3 descriptor zinciri bağımsız çözümleyiciyle hatasız açılır."""
        fu3 = self.idt['_fu3_veri']
        pe3 = PE32(fu3)
        tablo = referans_import_tablosu(fu3, pe3)
        self.assertEqual(len(tablo), 168)
        # DD[1] okunduğu RVA'da
        e_lfanew = struct.unpack_from('<I', fu3, 0x3c)[0]
        dd1 = struct.unpack_from('<II', fu3, e_lfanew + 24 + 96 + 8)[0]
        self.assertEqual(dd1, int(self.idt['insa']['desc_rva'], 16))


if __name__ == '__main__':
    unittest.main()
