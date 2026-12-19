#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V479-1: OKV kayıt sırası ↔ özgün import sırası hipotez testi.

H1) Kayıt dizisi grup-içi sırası == özgün OFT/IAT dizisi sırası mı?
H2) T çapaları yuva sırasıyla korele mi (sıralı mı)?
H3) Kayıt dw1 (DLL grubu) yapısı: tekrarlı mı, grup-başı mı?
Kabul tabanı: özgün dosya import tablosu (yalnız ölçüm).
"""
import json
import struct
import sys

KOK = '/home/z/my-project/download/TEK_PROJE'
sys.path.insert(0, KOK)
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394.asama_okv import (kayit_dizisi_bul, k_onyukle, import_tablosu,
                              ep_bolumu_bul, vm_akisi_al, _coz)
from vmp394 import kb as kb_modul

pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
pak_pe = PE32(pak_veri); orj_pe = PE32(orj_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)

kayitlar, baglam = kayit_dizisi_bul(pak_pe, pak_veri, akislar)
b9 = ep_bolumu_bul(pak_pe)
ham = pak_veri[b9.ham:b9.ham + b9.rsz]
vm, okv = vm_akisi_al(pak_pe, pak_veri, akislar)
k_anahtari, k_detay = k_onyukle(kayitlar, ham, b9.va, okv)
tablo, dll_grup = import_tablosu(kayitlar, ham, b9.va, b9.va + b9.rsz, k_anahtari)
print(f"kayıt {len(kayitlar)} · K {len(k_anahtari)}B · isim {len(tablo)} · dll_grup {len(dll_grup)}")

# ── H3: kayıt dw1 yapısı ───────────────────────────────────────────────
dw1_sayac = {}
for k in kayitlar:
    dw1_sayac[k['dw1']] = dw1_sayac.get(k['dw1'], 0) + 1
tekrarli = sum(1 for v in dw1_sayac.values() if v > 1)
print(f"H3) tekil dw1: {len(dw1_sayac)} · tekrarlı dw1: {tekrarli}")
# ilk 25 kaydın dw1'leri
print("    ilk 25 kayıt dw1:", [hex(k['dw1']) for k in kayitlar[:25]])

# DLL grubu çözümü: her tekil dw1'in adı
print("    tekil dw1 çözümleri (ilk 25):")
n = 0
for dw1 in sorted(dw1_sayac):
    ad, tk = _coz(dw1, ham, b9.va, k_anahtari, 32)
    if tk:
        print(f"      dw1={hex(dw1)} ×{dw1_sayac[dw1]} → {ad.decode('ascii','replace')}")
        n += 1
    if n >= 25:
        break

# ── özgün import tablosu (kabul tabanı) ────────────────────────────────
def rva2off(pe, rva):
    for b in pe.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None

e_lfanew = struct.unpack_from('<I', orj_veri, 0x3c)[0]
imp_rva, _ = struct.unpack_from('<II', orj_veri, e_lfanew + 24 + 96 + 8)  # DD[1]
orj_gruplar = []   # [(dll, [slot...], [api...])]
ofs = rva2off(orj_pe, imp_rva)
i = 0
while True:
    oft, ts, fwd, isim_rva, iat_rva = struct.unpack_from('<5I', orj_veri, ofs + i * 20)
    if oft == 0 and iat_rva == 0:
        break
    isim_off = rva2off(orj_pe, isim_rva)
    dll = orj_veri[isim_off:orj_veri.index(b'\x00', isim_off)].decode()
    apiler, slotlar = [], []
    dizel = oft or iat_rva
    j = 0
    while True:
        e = struct.unpack_from('<I', orj_veri, rva2off(orj_pe, dizel + j * 4))[0]
        if e == 0:
            break
        ho = rva2off(orj_pe, e)
        api = orj_veri[ho + 2:orj_veri.index(b'\x00', ho + 2)].decode()
        apiler.append(api)
        slotlar.append(iat_rva + j * 4)
        j += 1
    orj_gruplar.append((dll, slotlar, apiler))
    i += 1
print(f"\nözgün import: {len(orj_gruplar)} DLL · toplam {sum(len(g[2]) for g in orj_gruplar)} api")

# ── H1: kayıt sırası ↔ özgün sıra ──────────────────────────────────────
# kayıtları çöz: her kayıt → (dll, api) — aktif dll takibi import_tablosu mantığıyla
kayit_cozum = []
aktif = None
for k in kayitlar:
    ad, tk = _coz(k['dw1'], ham, b9.va, k_anahtari, 32)
    if tk and ad.endswith(b'.dll'):
        aktif = ad.decode()
    ad2, tk2 = _coz(k['dw2'], ham, b9.va, k_anahtari)
    if tk2 and ad2 and all(c in b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_@?$' for c in ad2):
        kayit_cozum.append((aktif, ad2.decode(), k['T']))
print(f"çözülen kayıt: {len(kayit_cozum)}")

# özgün sırayla birebir karşılaştır: kayıt (dll,api) dizisi vs özgün (dll,api) dizisi
# özgün diziyi (dll, api) olarak düzleştir — TEKİLLER (her api bir kez)
orj_duz = []
for dll, slots, apis in orj_gruplar:
    for a in apis:
        orj_duz.append((dll.lower(), a))
# kayıt çözümünden tekil-sıra (ilk görülme sırası)
goruldu = set()
kayit_duz = []
for dll, api, t in kayit_cozum:
    if dll and (dll.lower(), api) not in goruldu:
        goruldu.add((dll.lower(), api))
        kayit_duz.append((dll.lower(), api))
print(f"kayıt-tekil-sıra: {len(kayit_duz)} · özgün: {len(orj_duz)}")

# en uzun ortak alt dizi (LCS) oranı — sıra uyumu
def lcs_uzunluk(a, b):
    # hızlı: dict tabanlı yaklaşık değil, gerçek LCS ama maliyetli — örnekle
    if len(a) > 400 or len(b) > 400:
        a, b = a[:400], b[:400]
    onceki = [0] * (len(b) + 1)
    for x in a:
        su = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if x == y:
                su[j] = onceki[j - 1] + 1
            else:
                su[j] = max(su[j - 1], onceki[j])
        onceki = su
    return onceki[-1]

lcs = lcs_uzunluk(kayit_duz, orj_duz)
print(f"H1) LCS(kayıt-sıra, özgün-sıra) = {lcs} / min({len(kayit_duz)},{len(orj_duz)})")

# küme örtüşmesi
kume_k = set(kayit_duz); kume_o = set(orj_duz)
print(f"    küme ∩: {len(kume_k & kume_o)} · yalnız-kayıt: {len(kume_k - kume_o)} · yalnız-özgün: {len(kume_o - kume_k)}")

# ── H2: T sırası vs yuva sırası ────────────────────────────────────────
# özgün: her (dll,api) → slot; kayıt: her (dll,api) → T. T'ler slot sırasına göre sıralı mı?
slot_sira = {}
sira = 0
for dll, slots, apis in orj_gruplar:
    for s, a in zip(slots, apis):
        slot_sira[(dll.lower(), a)] = sira
        sira += 1
ciftler = []
for dll, api, t in kayit_cozum:
    if (dll.lower(), api) in slot_sira and (dll.lower(), api) not in [c[0] for c in ciftler]:
        ciftler.append(((dll.lower(), api), t))
# T artan mı kontrolü (yuva sırasına göre)
t_dizi = [t for _k, t in ciftler]
artan = sum(1 for i in range(1, len(t_dizi)) if t_dizi[i] > t_dizi[i - 1])
print(f"H2) yuva-sırasına göre T artan oranı: {artan}/{len(t_dizi)-1}")
# T benzersizliği
print(f"    tekil T: {len(set(t_dizi))}/{len(t_dizi)}")

# ilk 20 örnek
print("    örnek (slot-sırası, api, T):")
for (dll, api), t in ciftler[:20]:
    print(f"      {slot_sira[(dll,api)]:3d} {dll}!{api:35s} T={hex(t)}")
