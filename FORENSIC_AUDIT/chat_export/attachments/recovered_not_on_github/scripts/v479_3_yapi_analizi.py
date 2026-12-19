#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V479-3: H4-2c inşa öncesi nihai yapı analizi.

S1) özgün descriptor tablosu tam döküm (18 DLL: OFT/IAT dizileri)
S2) paketli .idata yuva-konum koruması (168 pozisyon birebir?)
S3) v2 .text ff15/ff25 VA-operandlı gerçek çağrı siteleri
S4) eksik-8 ismin kayıt blob'ları — sözlük + K-uzatma imkânı
S5) OKV grup başlıkları (14 çözülen) vs özgün 18 DLL sırası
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
import glob as _g

pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
fu_veri = open(_g.glob(f'{KOK}/out/*/FULLUNPACK_v2.exe')[0], 'rb').read()
pak_pe = PE32(pak_veri); orj_pe = PE32(orj_veri); fu_pe = PE32(fu_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)

def rva2off(pe, rva):
    for b in pe.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None

IB = struct.unpack_from('<I', orj_veri, 0x3c + 24 + 28)[0]  # ImageBase (opt+28)
print(f"ImageBase: {hex(IB)}")

# ── S1: özgün descriptor dökümü ────────────────────────────────────────
e_lfanew = struct.unpack_from('<I', orj_veri, 0x3c)[0]
imp_rva, _ = struct.unpack_from('<II', orj_veri, e_lfanew + 24 + 96 + 8)
ofs = rva2off(orj_pe, imp_rva)
print(f"\nS1) özgün descriptor tablosu @ {hex(imp_rva)}:")
descs = []
i = 0
while True:
    oft, ts, fwd, isim_rva, iat_rva = struct.unpack_from('<5I', orj_veri, ofs + i * 20)
    if oft == 0 and iat_rva == 0:
        break
    isim_off = rva2off(orj_pe, isim_rva)
    dll = orj_veri[isim_off:orj_veri.index(b'\x00', isim_off)].decode()
    # dizi sayıları
    n_oft = 0
    while struct.unpack_from('<I', orj_veri, rva2off(orj_pe, oft + n_oft * 4))[0]:
        n_oft += 1
    n_iat = 0
    while struct.unpack_from('<I', orj_veri, rva2off(orj_pe, iat_rva + n_iat * 4))[0]:
        n_iat += 1
    descs.append((dll, oft, iat_rva, n_oft, n_iat))
    print(f"  {i:2d} {dll:34s} OFT={hex(oft)} IAT={hex(iat_rva)} nOFT={n_oft} nIAT={n_iat}")
    i += 1
print(f"  toplam {len(descs)} DLL")

# IAT dizisi aralığı ve isim tablosu aralığı
tum_iat = sorted((d[2], d[2] + d[4]*4) for d in descs)
print(f"  IAT aralıkları: {[(hex(a), hex(b)) for a, b in tum_iat]}")

# ── S2: paketli .idata pozisyon koruması ───────────────────────────────
def idata_icerik(pe, veri, akislar=None):
    for b in pe.bolumler:
        if b.ad == '.idata':
            if akislar and b.rsz == 0:
                ic = bytes(akislar.get(b.va, b''))
            else:
                ic = veri[b.ham:b.ham + b.rsz]
            if len(ic) < b.vsz:
                ic += b'\x00' * (b.vsz - len(ic))
            return ic, b.va, b.vsz
    return None, None, None

ida_o, va_o, vsz_o = idata_icerik(orj_pe, orj_veri)
ida_p, va_p, vsz_p = idata_icerik(pak_pe, pak_veri, akislar)
print(f"\nS2) .idata: özgün VSZ={hex(vsz_o)} · paketli VSZ={hex(vsz_p)} · aynı-VA={va_o == va_p}")

# IAT bölgesi [0xe4000, max_iat_uzanımı)
iat_ust = max(b for _a, b in tum_iat)
bolge_lo, bolge_hi = va_o, iat_ust
dolu_o = set(); dolu_p = set()
for rva in range(bolge_lo, bolge_hi, 4):
    if struct.unpack_from('<I', ida_o, rva - va_o)[0]:
        dolu_o.add(rva)
    if struct.unpack_from('<I', ida_p, rva - va_p)[0]:
        dolu_p.add(rva)
print(f"  IAT bölgesi [{hex(bolge_lo)},{hex(bolge_hi)}): özgün-dolu={len(dolu_o)} paketli-dolu={len(dolu_p)} · pozisyon-örtüşme={len(dolu_o & dolu_p)}/{len(dolu_o | dolu_p)}")

# ── S3: v2 .text gerçek çağrı siteleri (VA-operand) ────────────────────
mt = fu_pe.metin_bolumu()
text = fu_veri[mt.ham:mt.ham + mt.rsz]
cagrilar = {}
for desen, tip in ((b'\xff\x25', 'jmp'), (b'\xff\x15', 'call')):
    j = 0
    while True:
        j = text.find(desen, j)
        if j < 0:
            break
        if j + 6 <= len(text):
            va = struct.unpack_from('<I', text, j + 2)[0]
            slot = va - IB
            if bolge_lo <= slot < bolge_hi:
                cagrilar.setdefault(slot, []).append((tip, mt.va + j))
        j += 2
print(f"\nS3) v2 .text IAT çağrı siteleri: {len(cagrilar)} yuva · {sum(len(v) for v in cagrilar.values())} çağrı")
for s in sorted(cagrilar)[:8]:
    print(f"    {hex(s)} ×{len(cagrilar[s])}")

# ── S4: eksik-8 sözlük + K uzatma ──────────────────────────────────────
kayitlar, _ = kayit_dizisi_bul(pak_pe, pak_veri, akislar)
b9 = ep_bolumu_bul(pak_pe)
ham = pak_veri[b9.ham:b9.ham + b9.rsz]
vm, okv = vm_akisi_al(pak_pe, pak_veri, akislar)
k_anahtari, _ = k_onyukle(kayitlar, ham, b9.va, okv)
print(f"\nS4) K boyut: {len(k_anahtari)}")

EKSIK = ['InitializeCriticalSectionAndSpinCount', 'TranslateMessage',
         '__std_terminate', '_invalid_parameter_noinfo_noreturn', '_purecall',
         '_register_thread_local_exe_atexit_callback', '_wassert', 'fclose']

# her eksik isim için: hangi kayıt blob'u bunun önekiyle çözülüyor?
print("  eksik isim → kayıt blob eşleşmesi (K-önek tutarlılığı):")
bulunan_kayit = {}
for isim in EKSIK:
    ib = isim.encode()
    eslesen = []
    for k in kayitlar:
        blob = ham[k['dw2'] - b9.va:k['dw2'] - b9.va + len(ib) + 1]
        if len(blob) < 4:
            continue
        # K-önek tutarlı mı? (ilk min(len(K), len) bayt)
        uyum = 0
        for j in range(min(len(k_anahtari), len(blob), len(ib))):
            if (blob[j] ^ k_anahtari[j]) != ib[j]:
                break
            uyum += 1
        if uyum >= 20 or (uyum >= 8 and uyum == min(len(k_anahtari), len(ib), len(blob))):
            eslesen.append((hex(k['T']), uyum, len(blob)))
    if eslesen:
        bulunan_kayit[isim] = eslesen
        print(f"    {isim}: {eslesen[:3]}")
    else:
        print(f"    {isim}: eşleşme yok")

# K uzatma: eksik isimlerden K[35..] türetme oylaması
print("\n  K-uzatma oylaması (eksik isimlerden):")
k_uzat = {}
for isim in EKSIK:
    ib = isim.encode() + b'\x00'
    for k in kayitlar:
        blob = ham[k['dw2'] - b9.va:k['dw2'] - b9.va + len(ib)]
        if len(blob) < len(k_anahtari) + 1:
            continue
        # ilk len(K) bayt tam önek çözmelimi?
        tamam = True
        for j in range(len(k_anahtari)):
            p = blob[j] ^ k_anahtari[j]
            if j < len(ib) and p != ib[j]:
                tamam = False
                break
            if j >= len(ib) and p != 0:
                tamam = False
                break
        if not tamam:
            continue
        # blob'un kalan baytları → K uzatma
        for j in range(len(k_anahtari), len(blob)):
            p = blob[j] ^ (ib[j] if j < len(ib) else 0)
            k_uzat.setdefault(j, {}).setdefault(p, []).append(isim)
for j in sorted(k_uzat):
    print(f"    K[{j}] adayları: { {hex(v): len(s) for v, s in sorted(k_uzat[j].items(), key=lambda kv: -len(kv[1]))[:3]} }")

# ── S5: OKV grup başlıkları vs özgün DLL sırası ────────────────────────
kayit_cozum = []
aktif = '?'
for k in kayitlar:
    ad, tk = _coz(k['dw1'], ham, b9.va, k_anahtari, 32)
    if tk and ad.endswith(b'.dll'):
        aktif = ad.decode()
    ad2, tk2 = _coz(k['dw2'], ham, b9.va, k_anahtari)
    if tk2 and ad2 and all(c in KARAKTER_KUMESI for c in ad2):
        kayit_cozum.append((aktif, ad2.decode(), k['T']))

okv_grup_sira = []
son = None
for dll, api, t in kayit_cozum:
    if dll != son:
        okv_grup_sira.append(dll)
        son = dll
print(f"\nS5) OKV grup sırası ({len(okv_grup_sira)}): {okv_grup_sira}")
orj_sira = [d[0] for d in descs]
print(f"    özgün DLL sırası ({len(orj_sira)}): {orj_sira}")
