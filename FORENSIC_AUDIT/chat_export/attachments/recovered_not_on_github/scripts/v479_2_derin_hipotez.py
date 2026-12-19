#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V479-2: Derin hipotez testleri (H4-2c için).

H4) isim-düzeyi kapsam: özgün 168 api'nin kaçası OKV 262 isim kümesinde?
H5) T çapaları: (a) özgün sırayla korelasyon; (b) T → yuva kestirimi
    mümkün mü (monotonik mi)?
H6) v2 .text içinde [0xe4000,0xe4620) aralığına 4-bayt referanslar:
    hangi yuvalar gerçekten kullanılıyor? (tüm kodlamalar — ham tarama)
H7) kayıt dizisi T-sırası: özgün OFT sırasıyla hizalanıyor mu?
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

kayitlar, _ = kayit_dizisi_bul(pak_pe, pak_veri, akislar)
b9 = ep_bolumu_bul(pak_pe)
ham = pak_veri[b9.ham:b9.ham + b9.rsz]
vm, okv = vm_akisi_al(pak_pe, pak_veri, akislar)
k_anahtari, _ = k_onyukle(kayitlar, ham, b9.va, okv)

# ── kayıt çözümü (dll takibi; grupsuz kayıtlar '?' ile) ────────────────
kayit_cozum = []
aktif = '?'
for k in kayitlar:
    ad, tk = _coz(k['dw1'], ham, b9.va, k_anahtari, 32)
    if tk and ad.endswith(b'.dll'):
        aktif = ad.decode()
    ad2, tk2 = _coz(k['dw2'], ham, b9.va, k_anahtari)
    if tk2 and ad2 and all(c in KARAKTER_KUMESI for c in ad2):
        kayit_cozum.append((aktif, ad2.decode(), k['T']))

# ── özgün import tablosu ───────────────────────────────────────────────
def rva2off(pe, rva):
    for b in pe.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None

e_lfanew = struct.unpack_from('<I', orj_veri, 0x3c)[0]
imp_rva, _ = struct.unpack_from('<II', orj_veri, e_lfanew + 24 + 96 + 8)
orj_gruplar = []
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
print(f"özgün: {len(orj_gruplar)} DLL · {sum(len(g[2]) for g in orj_gruplar)} api")

# ── H4: isim-düzeyi kapsam ─────────────────────────────────────────────
okv_isimler = {}
for dll, api, t in kayit_cozum:
    okv_isimler.setdefault(api, set()).add(dll)
orj_api_set = set()
for dll, slots, apis in orj_gruplar:
    for a in apis:
        orj_api_set.add(a)
kapsam = orj_api_set & set(okv_isimler)
print(f"H4) isim-düzeyi kapsam: {len(kapsam)}/{len(orj_api_set)} "
      f"(%{100*len(kapsam)/len(orj_api_set):.1f})")
eksik = sorted(orj_api_set - set(okv_isimler))
print(f"    eksik {len(eksik)}: {eksik[:15]}")
fazla = sorted(set(okv_isimler) - orj_api_set)
print(f"    OKV-fazla {len(fazla)} örnek: {fazla[:10]}")

# ── H5: T ↔ özgün yuva sırası korelasyonu ─────────────────────────────
slot_rva2api = {}
for dll, slots, apis in orj_gruplar:
    for s, a in zip(slots, apis):
        slot_rva2api[s] = (dll, a)
api2slot = {v: k for k, v in slot_rva2api.items()}   # (dll,api) → slot

ciftler = []
gorulen = set()
for dll, api, t in kayit_cozum:
    if api in gorulen:
        continue
    gorulen.add(api)
    anahtar = (dll, api) if (dll, api) in api2slot else None
    if anahtar is None:
        # dll farklı yazılmış olabilir — api-adı ile eşle
        adaylar = [k for k in api2slot if k[1] == api]
        if len(adaylar) == 1:
            anahtar = adaylar[0]
    if anahtar:
        ciftler.append((anahtar, api2slot[anahtar], t))
print(f"H5) eşleşen (api,slot,T) üçlüsü: {len(ciftler)}")

# T, slot sırasına göre monotonik mi? (spearman benzeri: artan komşu oranı)
sirali = sorted(ciftler, key=lambda c: c[1])   # slot RVA sırasına göre
artan = sum(1 for i in range(1, len(sirali)) if sirali[i][2] > sirali[i-1][2])
print(f"    slot-sırasına göre T artan komşu oranı: {artan}/{len(sirali)-1}")
t_ort = [t for _a, _s, t in sirali]
print(f"    T aralığı: {hex(min(t_ort))}..{hex(max(t_ort))} · tekil: {len(set(t_ort))}")

# T-sırasına göre sırala → slot sırası monotonik mi? (ters yön)
t_sirali = sorted(ciftler, key=lambda c: c[2])
artan2 = sum(1 for i in range(1, len(t_sirali)) if t_sirali[i][1] > t_sirali[i-1][1])
print(f"    T-sırasına göre slot artan komşu oranı: {artan2}/{len(t_sirali)-1}")

# ── H7: kayıt T-sırası vs özgün OFT sırası hizası ──────────────────────
# özgün: düz liste (slot sırası) — kayıt: ilk-görülme T sırası
orj_duz = [(d.lower(), a) for d, ss, aa in orj_gruplar for a in aa]
gorulen2 = set()
kayit_duz = []
for dll, api, t in kayit_cozum:
    if api not in gorulen2:
        gorulen2.add(api)
        kayit_duz.append(api)
# kayıt sırasında özgün'de olanların pozisyonları monotonik mi?
poz = {}
for idx, (d, a) in enumerate(orj_duz):
    poz.setdefault(a, idx)
kayit_pozlar = [poz[a] for a in kayit_duz if a in poz]
artan3 = sum(1 for i in range(1, len(kayit_pozlar)) if kayit_pozlar[i] > kayit_pozlar[i-1])
print(f"H7) kayıt-sıra → özgün-pozisyon artan komşu oranı: {artan3}/{len(kayit_pozlar)-1}")

# ── H6: v2 .text'te IAT yuva referansları (ham 4-bayt tarama) ─────────
mt = fu_pe.metin_bolumu()
text = fu_veri[mt.ham:mt.ham + mt.rsz]
IDA_LO, IDA_HI = 0xe4000, 0xe4620
ref = {}
i = 0
while i <= len(text) - 4:
    v = struct.unpack_from('<I', text, i)[0]
    if IDA_LO <= v < IDA_HI and (v & 3) == 0:
        ref.setdefault(v, []).append(mt.va + i)
    i += 1
print(f"\nH6) v2 .text'te IAT-aralıklı 4B referans: {len(ref)} yuva · "
      f"{sum(len(x) for x in ref.values())} konum")
ref_slots = sorted(ref)
kullanilan = set(ref_slots)
tum = set(slot_rva2api)
print(f"    kullanılan yuva: {len(kullanilan)} · özgün tabloda: {len(tum)}")
print(f"    kullanılan∩tabloda: {len(kullanilan & tum)} · kullanılan-tablo-dışı: {sorted(hex(s) for s in kullanilan - tum)[:8]}")
# ilk 15 referans örneği: yuva + çağrı kodlaması
for s in ref_slots[:12]:
    konumlar = ref[s][:3]
    print(f"    yuva {hex(s)} ×{len(ref[s])} @ {[hex(k) for k in konumlar]} → {slot_rva2api.get(s)}")

# paketli .text'te AYNI konumlarda ne var? (koçan kanıtı)
mt_p = pak_pe.metin_bolumu()
text_p = pak_veri[mt_p.ham:mt_p.ham + mt_p.rsz]
print("\n    paketli .text aynı konum örnekleri (ilk 8):")
n = 0
for s in ref_slots:
    for kon in ref[s]:
        o = kon - mt.va
        pak_b = text_p[o:o+8]
        v2_b = text[o:o+8]
        if pak_b != v2_b[:len(pak_b)] and n < 8:
            print(f"      konum {hex(kon)}: paketli={pak_b.hex()} · v2={v2_b.hex()}")
            n += 1
    if n >= 8:
        break
