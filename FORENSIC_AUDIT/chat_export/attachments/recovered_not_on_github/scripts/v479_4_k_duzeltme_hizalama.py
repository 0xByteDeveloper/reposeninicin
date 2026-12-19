#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V479-4: K-kuyruk düzeltmesi + grup-içi hizalama testi (H4-2c çekirdek).

Y467 (bu tur): K kuyruğu SÖZLÜK-OYLAMASIYLA düzeltilir — K[0..32] sağlam
(Kanıt: Y464 çapa-oylaması ≥2 desteği); K[33+] için aday uzun-isimlerin
kayıt blob'larından oylama. Sonra tam kayıt çözümü + grup-içi pozisyonel
hizalama (kayıt j ↔ yuva j) ölçülür.
"""
import struct
import sys

KOK = '/home/z/my-project/download/TEK_PROJE'
sys.path.insert(0, KOK)
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394.asama_okv import (kayit_dizisi_bul, k_onyukle, ep_bolumu_bul,
                              vm_akisi_al, _coz, KARAKTER_KUMESI)
from vmp394 import kb as kb_modul

pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
pak_pe = PE32(pak_veri); orj_pe = PE32(orj_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)

def rva2off(pe, rva):
    for b in pe.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None

kayitlar, _ = kayit_dizisi_bul(pak_pe, pak_veri, akislar)
b9 = ep_bolumu_bul(pak_pe)
ham = pak_veri[b9.ham:b9.ham + b9.rsz]
vm, okv = vm_akisi_al(pak_pe, pak_veri, akislar)
k0, _ = k_onyukle(kayitlar, ham, b9.va, okv)
print(f"K (eski): {len(k0)} B · kuyruk {k0[30:].hex()}")

# ── Y467: sözlük-oylamalı K-kuyruk düzeltmesi ──────────────────────────
# sözlük: bilinen uzun MSVC/Win32 isimleri (kamuya açık bilgi — referans
# DOSYASI değil, standart ad uzayı)
SOZLUK = [
    b'InitializeCriticalSectionAndSpinCount',
    b'_invalid_parameter_noinfo_noreturn',
    b'_register_thread_local_exe_atexit_callback',
    b'_execute_thread_local_dtors_and_abort',
    b'__crt_debugger_hook',
    b'InitializeSListHead',
    b'UnhandledExceptionFilter',
    b'SetUnhandledExceptionFilter',
    b'VirtualProtect',
    b'QueryPerformanceCounter',
    b'GetCurrentProcessId',
]
SAGLAM = 33  # K[0..32] çapa-oylamasıyla kanıtlı


def k_uzat(k_taban, sozluk, kayitlar, ham, b9_lo, min_oy=2, maks=56):
    """Y467: K kuyruğunu sözlük adaylarından oylamayla uzat/düzelt."""
    k = bytearray(k_taban)
    destek_genis = {}   # pozisyon → {değer: destek sayısı}
    for ib in sozluk:
        for kay in kayitlar:
            blob = ham[kay['dw2'] - b9_lo:kay['dw2'] - b9_lo + len(ib) + 2]
            if len(blob) < SAGLAM:
                continue
            tamam = True
            for j in range(min(SAGLAM, len(ib), len(blob))):
                if (blob[j] ^ k[j]) != ib[j]:
                    tamam = False
                    break
            if not tamam:
                continue
            for j in range(SAGLAM, min(len(ib) + 1, len(blob))):
                p = blob[j] ^ (ib[j] if j < len(ib) else 0)
                destek_genis.setdefault(j, {}).setdefault(p, 0)
                destek_genis[j][p] += 1
    degisiklik = []
    # 1) K[33..len(k)): düzeltme (≥2 oy ile mevcut değer ters çevrilir)
    for j in range(SAGLAM, len(k)):
        if j in destek_genis:
            en_iyi, oy = max(destek_genis[j].items(), key=lambda kv: kv[1])
            if oy >= min_oy and en_iyi != k[j]:
                degisiklik.append((j, k[j], en_iyi, oy))
                k[j] = en_iyi
    # 2) uzatma: ≥2 oy ile yeni pozisyonlar
    j = len(k)
    while j < maks:
        if j in destek_genis:
            en_iyi, oy = max(destek_genis[j].items(), key=lambda kv: kv[1])
            if oy >= min_oy:
                k.append(en_iyi)
                j += 1
                continue
        break
    return bytes(k), degisiklik, destek_genis


k_yeni, degisiklik, destek = k_uzat(k0, SOZLUK, kayitlar, ham, b9.va)
print(f"K (yeni): {len(k_yeni)} B")
for j, eski, yeni, oy in degisiklik:
    print(f"  K[{j}]: {hex(eski)} → {hex(yeni)} (oy={oy})")
print(f"  uzatma: K[{len(k0)}..{len(k_yeni)-1}] = {k_yeni[len(k0):].hex()}")

# ── tam çözüm: düzeltilmiş K ile tüm kayıtlar ──────────────────────────
def tam_coz(rva, maks=64):
    blob = ham[rva - b9.va:rva - b9.va + maks]
    out = bytearray()
    for j, eb in enumerate(blob):
        p = eb ^ (k_yeni[j] if j < len(k_yeni) else 0)
        if p == 0:
            return bytes(out), True
        if not (0x20 <= p < 0x7f):
            return bytes(out), False
        out.append(p)
    return bytes(out), False

kayit_cozum = []
aktif = None
for kay in kayitlar:
    ad, tk = tam_coz(kay['dw1'], 40)
    if tk and (ad.endswith(b'.dll') or ad.endswith(b'.DLL')):
        aktif = ad.decode()
    ad2, tk2 = tam_coz(kay['dw2'], 64)
    if tk2 and ad2 and all(c in KARAKTER_KUMESI for c in ad2) and 3 <= len(ad2) <= 48:
        kayit_cozum.append((aktif, ad2.decode(), kay['T']))
print(f"\nçözülen kayıt (yeni K): {len(kayit_cozum)} · tekil isim: {len({c[1] for c in kayit_cozum})}")

# grup yapısı: çözülen başlık sırası
grup_sira = []
son = object()
for dll, api, t in kayit_cozum:
    if dll != son:
        grup_sira.append(dll)
        son = dll
print(f"grup sırası ({len(grup_sira)}): {grup_sira}")

# ── özgün tablo (kabul tabanı) ─────────────────────────────────────────
e_lfanew = struct.unpack_from('<I', orj_veri, 0x3c)[0]
imp_rva, _ = struct.unpack_from('<II', orj_veri, e_lfanew + 24 + 96 + 8)
ofs = rva2off(orj_pe, imp_rva)
orj_gruplar = []
i = 0
while True:
    oft, ts, fwd, isim_rva, iat_rva = struct.unpack_from('<5I', orj_veri, ofs + i * 20)
    if oft == 0 and iat_rva == 0:
        break
    isim_off = rva2off(orj_pe, isim_rva)
    dll = orj_veri[isim_off:orj_veri.index(b'\x00', isim_off)].decode()
    apiler, slotlar = [], []
    j = 0
    while True:
        e = struct.unpack_from('<I', orj_veri, rva2off(orj_pe, oft + j * 4))[0]
        if e == 0:
            break
        ho = rva2off(orj_pe, e)
        api = orj_veri[ho + 2:orj_veri.index(b'\x00', ho + 2)].decode()
        apiler.append(api)
        slotlar.append(iat_rva + j * 4)
        j += 1
    orj_gruplar.append((dll, slotlar, apiler))
    i += 1

# ── grup-içi pozisyonel hizalama ölçümü ────────────────────────────────
print("\ngrup-içi hizalama (kayıt sırası ↔ yuva sırası):")
toplam_dogru = toplam_kayit = toplam_slot = 0
for dll, slotlar, apiler in orj_gruplar:
    # OKV kayıtları bu gruptan: aktif==dll olanlar (ilk-görülme sırasına göre)
    gorulen = set()
    kayit_api = []
    for d, a, t in kayit_cozum:
        if d == dll and a not in gorulen:
            gorulen.add(a)
            kayit_api.append(a)
    # hizalama: j. kayıt ↔ j. yuva
    dogru = sum(1 for a, b in zip(kayit_api, apiler) if a == b)
    eksikler = [a for a in apiler if a not in gorulen]
    fazlalar = len(kayit_api) - dogru
    toplam_dogru += dogru; toplam_kayit += len(kayit_api); toplam_slot += len(apiler)
    durum = "TAM" if dogru == len(apiler) and len(kayit_api) == len(apiler) else "kısmi"
    print(f"  {dll:34s} slot={len(apiler):3d} kayıt={len(kayit_api):3d} hizalı={dogru:3d} "
          f"[{durum}] eksik={eksikler[:3]}{'...' if len(eksikler)>3 else ''}")
print(f"\nTOPLAM: slot={toplam_slot} kayıt={toplam_kayit} hizalı={toplam_dogru}")
print(f"hizalama başarısı: %{100*toplam_dogru/toplam_slot:.1f}")
