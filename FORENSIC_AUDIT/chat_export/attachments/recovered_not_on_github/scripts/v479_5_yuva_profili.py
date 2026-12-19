#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V479-5: yuva profilleme + şifreli dizi analizi (H4-2c).

P1) yuva→çağrı profili: sanallaştırılmış (VM-yönelen) vs değişmemiş
    çağrı sayıları — 6 eksik ismin yuvası "tümü-değişmemiş" olmalı
    (referanssız boşluk-yerleştirme mekanizması)
P2) 5 şifresiz yuva kimlik + değer analizi
P3) şifreli dizi değerleri: XOR/K deseni var mı? (5 şifresiz yuvayı
    anahtar olarak kullan)
"""
import struct
import sys

KOK = '/home/z/my-project/download/TEK_PROJE'
sys.path.insert(0, KOK)
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394.asama_okv import (kayit_dizisi_bul, k_onyukle, ep_bolumu_bul,
                              vm_akisi_al)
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

e_lfanew = struct.unpack_from('<I', orj_veri, 0x3c)[0]
IB = struct.unpack_from('<I', orj_veri, e_lfanew + 24 + 28)[0]

# ── özgün slot→isim (kabul tabanı) ─────────────────────────────────────
imp_rva, _ = struct.unpack_from('<II', orj_veri, e_lfanew + 24 + 96 + 8)
ofs = rva2off(orj_pe, imp_rva)
slot2api = {}
grup_slotlari = {}   # dll → [slot sırası]
i = 0
while True:
    oft, ts, fwd, isim_rva, iat_rva = struct.unpack_from('<5I', orj_veri, ofs + i * 20)
    if oft == 0 and iat_rva == 0:
        break
    isim_off = rva2off(orj_pe, isim_rva)
    dll = orj_veri[isim_off:orj_veri.index(b'\x00', isim_off)].decode()
    grup_slotlari[dll] = []
    j = 0
    while True:
        e = struct.unpack_from('<I', orj_veri, rva2off(orj_pe, oft + j * 4))[0]
        if e == 0:
            break
        ho = rva2off(orj_pe, e)
        api = orj_veri[ho + 2:orj_veri.index(b'\x00', ho + 2)].decode()
        slot2api[iat_rva + j * 4] = f'{dll}!{api}'
        grup_slotlari[dll].append(iat_rva + j * 4)
        j += 1
    i += 1

# ── P1: paketli .text çağrı profili ────────────────────────────────────
mt_p = pak_pe.metin_bolumu()
if mt_p.rsz == 0:
    text_p = bytes(akislar.get(mt_p.va, b''))
else:
    text_p = pak_veri[mt_p.ham:mt_p.ham + mt_p.rsz]
okv_b = [b for b in pak_pe.bolumler if b.vsz >= 0x100000]
okv_b = okv_b[0] if okv_b else None

profil = {}   # slot → {'vm': n, 'ayni': n}
for desen in (b'\xff\x25', b'\xff\x15'):
    j = 0
    while True:
        j = text_p.find(desen, j)
        if j < 0:
            break
        if j + 6 <= len(text_p):
            va = struct.unpack_from('<I', text_p, j + 2)[0]
            slot = va - IB
            if slot in slot2api:
                kayit = profil.setdefault(slot, {'vm': 0, 'ayni': 0})
                # VM-yönelen e8 var mı? (±16 pencere — V473 kuralı)
                vm_var = False
                for delta in range(-8, 24):
                    k2 = j + delta
                    if 0 <= k2 and k2 + 5 <= len(text_p) and text_p[k2] == 0xe8:
                        rel = struct.unpack_from('<i', text_p, k2 + 1)[0]
                        hedef = 0x1000 + k2 + 5 + rel
                        if okv_b and okv_b.va <= hedef < okv_b.va + okv_b.vsz:
                            vm_var = True
                            break
                if vm_var:
                    kayit['vm'] += 1
                else:
                    kayit['ayni'] += 1
        j += 2

tum_degismemis = sorted(s for s, p in profil.items() if p['vm'] == 0)
print(f"P1) profilli yuva: {len(profil)} · tümü-değişmemiş yuva: {len(tum_degismemis)}")
for s in tum_degismemis:
    print(f"    {hex(s)} ({slot2api[s]}) çağrı={profil[s]['ayni']}")

# beklenen 6 eksik ismin yuvası (kabul tabanı — ölçüm)
EKSIK6 = ['TranslateMessage', '__std_terminate', '_purecall',
          '_register_thread_local_exe_atexit_callback', '_wassert', 'fclose']
print("\n    beklenen eksik-6 yuvaları (kabul ölçümü):")
for s, api in sorted(slot2api.items()):
    ad = api.split('!')[1]
    if ad in EKSIK6:
        p = profil.get(s, {'vm': -1, 'ayni': -1})
        print(f"    {hex(s)} {api:60s} vm={p['vm']} ayni={p['ayni']}")

# ── P2/P3: paketli .idata şifreli dizi + şifresiz yuvalar ─────────────
def idata_icerik(pe, veri, akislar=None):
    for b in pe.bolumler:
        if b.ad == '.idata':
            if akislar and b.rsz == 0:
                ic = bytes(akislar.get(b.va, b''))
            else:
                ic = veri[b.ham:b.ham + b.rsz]
            if len(ic) < b.vsz:
                ic += b'\x00' * (b.vsz - len(ic))
            return ic, b.va
    return None, None

ida_p, va_p = idata_icerik(pak_pe, pak_veri, akislar)
ida_o, va_o = idata_icerik(orj_pe, orj_veri)

# özgün OFT değerleri (yuva → isim RVA)
oft_deger_o = {}
for dll, slots in grup_slotlari.items():
    for s in slots:
        oft_deger_o[s] = struct.unpack_from('<I', ida_o, s - va_o)[0]

sifresiz = []
for s in sorted(slot2api):
    p = struct.unpack_from('<I', ida_p, s - va_p)[0]
    o = oft_deger_o[s]
    if p == o:
        sifresiz.append((s, p))
print(f"\nP2) şifresiz yuva: {len(sifresiz)}")
for s, v in sifresiz:
    print(f"    {hex(s)} = {hex(v)} → {slot2api[s]}")

# P3: şifreli yuvalar — paketli ⊕ özgün farkı deseni
print("\nP3) şifreli değer farkları (ilk 12):")
farklar = []
for s in sorted(slot2api):
    p = struct.unpack_from('<I', ida_p, s - va_p)[0]
    o = oft_deger_o[s]
    if p != o:
        farklar.append((s, p, o, p ^ o))
for s, p, o, f in farklar[:12]:
    print(f"    yuva {hex(s)}: pak={hex(p)} özk={hex(o)} xor={hex(f)}")
# XOR değerleri konumla korele mi?
print(f"    XOR tekil: {len({f for _s,_p,_o,f in farklar})}/{len(farklar)}")
# ardışık yuvalarda XOR farkı sabit mi?
ard = [(farklar[i+1][3] - farklar[i][3]) & 0xffffffff for i in range(len(farklar)-1)]
print(f"    ardışık XOR-delta tekil: {len(set(ard))}/{len(ard)} örnek: {[hex(x) for x in ard[:6]]}")
