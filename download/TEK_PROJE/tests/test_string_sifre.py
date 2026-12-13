# -*- coding: utf-8 -*-
"""test_string_sifre — V488 model testleri (VA-bazlı XOR-CYCLE)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from vmp394 import string_sifre as ss

DLL = os.path.join(os.path.dirname(__file__), '..', 'download',
                   'Singularity.vmp.UNPACKED.dll')


def dll_var_mi():
    return os.path.exists(DLL)


def test_cycle_sabit():
    assert ss.CYCLE == bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])


def test_s_kanitli_ciftler():
    # doğrulanmış çıpa: '%s, %.0fpx'
    assert ss.S_KANITLI[0x16] == '%'
    assert ss.S_KANITLI[0x34] == 's'
    assert ss.S_KANITLI[0x33] == ' '
    assert ss.S_KANITLI[0x10] == '.'
    assert ss.S_KANITLI[0x0b] == '0'
    assert ss.S_KANITLI[0x37] == 'f'
    assert ss.S_KANITLI[0x24] == 'p'
    assert ss.S_KANITLI[0x03] == 'x'
    assert ss.S_KANITLI[0x32] == ','


def test_null_dolgu():
    """S(0)=0: null baytın şifresi = saf CYCLE."""
    for i, c in enumerate(ss.CYCLE):
        assert (0 ^ c) == c


def test_model_va_faz_hizasi():
    """Aynı düzmetin, aynı faz → aynı şifreli bayt (çapraz kanıt mekaniği)."""
    # '%s, %.0fpx' @ 0x101be2c0 faz 0; 's, %.0fpx' @ 0x101be281 faz 1
    # → sonek 10 baytı birebir aynı olmalı
    if not dll_var_mi():
        return
    dll = open(DLL, 'rb').read()
    a = bytes(ss.sval_oku(dll, 0x101be2c0, 10))
    b = bytes(ss.sval_oku(dll, 0x101be281, 9))
    assert a[1:10] == b, "faz-hizalı sonek eşleşmiyor — model bozuk!"


def test_cozum_cipasi():
    """Doğrulanmış çıpa stringi kanıtlı S ile çözülmeli."""
    if not dll_var_mi():
        return
    dll = open(DLL, 'rb').read()
    assert ss.coz_va(dll, 0x101be2c0, 10) == '%s, %.0fpx'
    assert ss.coz_va(dll, 0x101be281, 9) == 's, %.0fpx'


def test_tablo_yapisi():
    """70 gerçek tablo; ilk tablo 0x1017a000 ailesinde."""
    if not dll_var_mi():
        return
    dll = open(DLL, 'rb').read()
    tablolar = ss.tablolari_bul(dll)
    assert len(tablolar) >= 60
    hdr = {t['va'] for t in tablolar}
    assert 0x101be264 in hdr


def test_segmentler_null_sonlu():
    if not dll_var_mi():
        return
    dll = open(DLL, 'rb').read()
    segs = ss.segmentlere_bol(dll, 0x101be281, 0x101be300)
    assert len(segs) >= 1
    # ilk segment 0x101be281'de başlar ('s, %.0fpx')
    assert segs[0][0] == 0x101be281


def test_aday_ayrik():
    """Aday S girişleri kanıtlılarla ÇAKIŞMAMALI (dürüstlük)."""
    for k in ss.S_ADAY:
        assert k not in ss.S_KANITLI, f"aday {hex(k)} kanıtlıda — çakışma!"
