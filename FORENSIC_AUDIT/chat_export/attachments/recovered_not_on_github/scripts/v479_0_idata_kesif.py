#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V479-0: H4-2c keşif — FULLUNPACK_v2 .idata anatomisi (referanssız üretim
hedefi; özgün dosya yalnız KABUL ölçümü için en sonda okunur).

Sorular:
  K1) v2 .text'teki ff15/ff25 dolayımlı çağrılar hangi .idata yuvalarını
      referans ediyor? (yuva kümesi + çağrı-sayısı)
  K2) .idata içeriği: yuva dizileri nerede, değerleri ne (sıfır/şifreli/düz)?
  K3) OKV kayıt dizisi (.]9M) sırası ↔ yuva dizisi sırası örtüşür mü?
  K4) Özgün dosyanın import tablosu (KABUL ölçümü): yuva→isim doğruluk
      tabanı.
Çıktı: out/v479/idata_kesif.json + konsol özeti.
"""
import json
import os
import struct
import sys

KOK = '/home/z/my-project/download/TEK_PROJE'
sys.path.insert(0, KOK)
from vmp394.pe32 import PE32

os.makedirs('/home/z/my-project/out/v479', exist_ok=True)

# ── tampondan yükle ────────────────────────────────────────────────────
fu_yol = glob = None
import glob as _g
fu_yol = _g.glob(f'{KOK}/out/*/FULLUNPACK_v2.exe')[0]
pak_yol = f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe'
orj_yol = f'{KOK}/work/vmpliproje/ImguimDemo.exe'

fu_veri = open(fu_yol, 'rb').read()
pak_veri = open(pak_yol, 'rb').read()
fu_pe = PE32(fu_veri)
pak_pe = PE32(pak_veri)

sonuc = {'kaynak': {'fullunpack_v2': os.path.basename(fu_yol)}}

# ── K1: .text dolayımlı çağrı taraması (v2 = %99,993 özgün .text) ─────
mt = fu_pe.metin_bolumu()
text = fu_veri[mt.ham:mt.ham + mt.rsz]
IDA_LO, IDA_HI = 0xe4000, 0xe4000 + 0x1e0e

slot_cagrilar = {}   # slot_rva -> [text_rva,...]
i = 0
while i < len(text) - 6:
    if text[i] == 0xff and text[i + 1] in (0x15, 0x25):
        op = struct.unpack_from('<I', text, i + 2)[0]
        if IDA_LO <= op < IDA_HI:
            slot_cagrilar.setdefault(op, []).append(mt.va + i)
        i += 6
    else:
        i += 1
slotlar = sorted(slot_cagrilar)
print(f"K1) ff15/ff25 .idata-yuvalı çağrı: {sum(len(v) for v in slot_cagrilar.values())} "
      f"adet · tekil yuva: {len(slotlar)}")
print(f"    yuva aralığı: {hex(slotlar[0])} .. {hex(slotlar[-1])}")
sonuc['yuva_sayisi'] = len(slotlar)
sonuc['cagri_sayisi'] = sum(len(v) for v in slot_cagrilar.values())
sonuc['yuvalar'] = [hex(s) for s in slotlar]

# yuvalar kümeleme: ardışık 4-bayt diziler
kumeler = []
bas = slotlar[0]
once = slotlar[0]
for s in slotlar[1:]:
    if s - once > 4:
        kumeler.append((bas, once - bas + 4, (once - bas) // 4 + 1))
        bas = s
    once = s
kumeler.append((bas, once - bas + 4, (once - bas) // 4 + 1))
print(f"    yuva kümeleri (dizi başlangıcı, bayt, girdi):")
for k in kumeler:
    print(f"      {hex(k[0])} · {k[1]} B · {k[2]} girdi")
sonuc['yuva_kumeleri'] = [[hex(a), b, c] for a, b, c in kumeler]

# ── K2: .idata içeriği incelemesi ──────────────────────────────────────
for b in fu_pe.bolumler:
    if b.ad == '.idata':
        ida = fu_veri[b.ham:b.ham + b.rsz]
        ida_va, ida_vsz = b.va, b.vsz
print(f"K2) .idata ham {len(ida)} B · VA {hex(ida_va)} · VSZ {hex(ida_vsz)}")

def ida_dword(rva):
    return struct.unpack_from('<I', ida, rva - ida_va)[0]

# yuva değerleri: sıfır mı, .idata-içi RVA mı, başka mı?
deger_sinif = {'sifir': 0, 'ida_ici': 0, 'disarida': 0}
ornek = []
for s in slotlar:
    v = ida_dword(s)
    if v == 0:
        deger_sinif['sifir'] += 1
    elif ida_va <= v < ida_va + ida_vsz:
        deger_sinif['ida_ici'] += 1
        if len(ornek) < 8:
            ornek.append((hex(s), hex(v)))
    else:
        deger_sinif['disarida'] += 1
print(f"    yuva değerleri: {deger_sinif} · ida-içi örnek: {ornek}")
sonuc['yuva_deger_sinifi'] = deger_sinif
sonuc['yuva_deger_ornek'] = ornek

# ham .idata doluluk haritası (0-değil bayt blokları)
dolu = []
i = 0
while i < len(ida):
    if ida[i] != 0:
        bas = i
        while i < len(ida) and (ida[i] != 0 or (i + 1 < len(ida) and ida[i+1] != 0 and i - bas < 64)):
            i += 1
        dolu.append((hex(ida_va + bas), i - bas))
    i += 1
print(f"    dolu bölgeler (ilk 15): {dolu[:15]}")
sonuc['idata_dolu_bolgeler'] = dolu[:60]

# ── K3: OKV kayıt dizisi sırası ────────────────────────────────────────
# paketli dosyada kayıt dizisi .]9M ham verisinde (asama_okv ile aynı mantık)
sys.path.insert(0, KOK)
from vmp394.asama_okv import (kayit_dizisi_bul, k_onyukle, import_tablosu,
                              ep_bolumu_bul)
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)
kayitlar, baglam = kayit_dizisi_bul(pak_pe, pak_veri, akislar)
b9 = ep_bolumu_bul(pak_pe)
ham = pak_veri[b9.ham:b9.ham + b9.rsz]
k_anahtari, k_detay = k_onyukle(kayitlar, ham, b9.va, akislar[0] if False else None) \
    if False else (None, None)
# vm akışı lazım: doğrudan yeniden üret
from vmp394.asama_okv import vm_akisi_al
vm, okv = vm_akisi_al(pak_pe, pak_veri, akislar)
k_anahtari, k_detay = k_onyukle(kayitlar, ham, b9.va, okv)
tablo, dll_grup = import_tablosu(kayitlar, ham, b9.va, b9.va + b9.rsz, k_anahtari)
print(f"K3) kayıt {len(kayitlar)} · K {len(k_anahtari)} B · isim {len(tablo)}")
sonuc['okv'] = {'kayit': len(kayitlar), 'K': len(k_anahtari), 'isim': len(tablo)}

# kayıt sırası: DLL grupları ve grup-içi isim sırası (T bazlı)
grup_sira = []
aktif = '?'
for k in kayitlar:
    if k['dw1'] != 0 and b9.va <= k['dw1'] < b9.va + b9.rsz:
        # grup başlığı mı? (dw1 çözümü dll ile bitiyorsa)
        pass
    if k['T'] in tablo:
        grup_sira.append((k['T'], tablo[k['T']]))
print(f"    T-sıralı ilk 12 kayıt: {[(hex(t), n) for t, n in grup_sira[:12]]}")
sonuc['okv_t_sirasi_ornek'] = [[hex(t), n] for t, n in grup_sira[:40]]

# yuva kümeleri ile OKV grup sayısı karşılaştırması
print(f"    yuva küme sayısı: {len(kumeler)} · OKV dll_grup: {len(dll_grup)}")
sonuc['dll_grup_sayisi'] = len(dll_grup)
sonuc['yuva_kume_sayisi'] = len(kumeler)

# ── K4: KABUL ölçümü — özgün import tablosu (yalnız burada okunur) ────
orj_veri = open(orj_yol, 'rb').read()
orj_pe = PE32(orj_veri)
e_lfanew = struct.unpack_from('<I', orj_veri, 0x3c)[0]
dd = e_lfanew + 24 + 96
imp_rva, imp_boy = struct.unpack_from('<II', orj_veri, dd)
print(f"K4) özgün DD[1]: RVA={hex(imp_rva)} boy={hex(imp_boy)}")

def rva2off(pe, rva):
    for b in pe.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None

orj_import = {}   # iat_slot -> dll!api
desc_ofs = rva2off(orj_pe, imp_rva)
dll_sayisi = 0
while True:
    oft, ts, fwd, isim_rva, iat_rva = struct.unpack_from('<5I', orj_veri, desc_ofs + dll_sayisi * 20)
    if oft == 0 and iat_rva == 0:
        break
    isim_off = rva2off(orj_pe, isim_rva)
    dll = orj_veri[isim_off:orj_veri.index(b'\x00', isim_off)].decode('ascii', 'replace')
    dizel = oft or iat_rva
    j = 0
    while True:
        e = struct.unpack_from('<I', orj_veri, rva2off(orj_pe, dizel + j * 4))[0]
        if e == 0:
            break
        slot = iat_rva + j * 4
        if e & 0x80000000:
            api = f'ordinal#{e & 0xffff}'
        else:
            ho = rva2off(orj_pe, e)
            hint = struct.unpack_from('<H', orj_veri, ho)[0]
            api = orj_veri[ho + 2:orj_veri.index(b'\x00', ho + 2)].decode('ascii', 'replace')
        orj_import[slot] = f'{dll}!{api}'
        j += 1
    dll_sayisi += 1
print(f"    özgün import: {dll_sayisi} DLL · {len(orj_import)} yuva")
sonuc['orj_dll_sayisi'] = dll_sayisi
sonuc['orj_yuva_sayisi'] = len(orj_import)

# yuva örtüşmesi: v2 .text'in referans ettiği yuvaların kaçası özgünde isimli?
ortak = sum(1 for s in slotlar if s in orj_import)
print(f"    v2-yuva ∩ özgün-yuva: {ortak}/{len(slotlar)}")
sonuc['yuva_ortusme'] = ortak

# özgün yuva→isim sırası (yuva sıralı) — kabul tabanı olarak sakla
sonuc['orj_yuva_isim'] = {hex(s): n for s, n in sorted(orj_import.items())}

with open('/home/z/my-project/out/v479/idata_kesif.json', 'w') as f:
    json.dump(sonuc, f, indent=1, ensure_ascii=False)
print("\n→ out/v479/idata_kesif.json")
