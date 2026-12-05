#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-1c: AİLE-BAZLI FORMÜL DÜZELTME — ESI-delta oracı.

Model (kanıtlandı): her (bayt,dword) çifti bir VM adımı.
  ESI_{bayt-kayıt} = ESI_{dword-kayıt} + sign32(decoded_dword)
  decoded_dword = F_aile(enc ^ k)   — aile formülü sabit
  decoded_bayt  = G_aile(enc ^ k&0xFF) ∈ [0,61]

Bozuk ailelerde F'yi YENİDEN KEŞFET: işlem-uzayı taraması
(xor/add/sub imm, rol/ror 1..31, bswap, not, neg, inc, dec — ≤4 işlem)
hedef: F(enc^k) == ESI_delta (her aile kaydında).
"""
import json
from itertools import product

M32 = 0xFFFFFFFF
sonuclar = json.load(open('/home/z/my-project/work/v385/v408_desifre_sonuclar.json'))

# --- (dword→sonraki-bayt) ESI-delta hedeflerini kur ---
def isaretli(x):
    return x - 0x100000000 if x >= 0x80000000 else x

for i, s in enumerate(sonuclar[:-1]):
    nxt = sonuclar[i + 1]
    if s['bits'] == 32:
        s['esi_hedef'] = (nxt['esi'] - s['esi']) & M32   # decoded OLMALI
        s['esi_delta_tam'] = (s['decoded'] == s['esi_hedef'])

# --- formül ailesi imzası: işlem dizisinin (xor_ebx sonrası) karekteri ---
semb = json.load(open('/home/z/my-project/work/v385/v408_zincir_sembolik.json'))
eip_aile = {}
for z in semb:
    is_ = z['islemler']
    imza = tuple((op, arg) for op, arg in is_ if op not in ('okuma', 'ilerle'))
    # ilk-okuma parçası (köprülüde ikinci okumaya kadar)
    parca = []
    for op, arg in is_:
        if op == 'okuma' and parca:
            break
        parca.append((op, arg))
    imza = tuple((op, arg) for op, arg in parca if op not in ('okuma', 'ilerle'))
    eip_aile[z['eip']] = imza

for s in sonuclar:
    s['aile'] = eip_aile.get(s['eip'])

# aile istatistikleri
from collections import defaultdict, Counter
aile_kayit = defaultdict(list)
for s in sonuclar:
    if s['bits'] == 32 and 'esi_hedef' in s:
        aile_kayit[s['aile']].append(s)

print("=== AİLE DOĞRULUK TABLOSU (dword) ===")
bozuk_aileler = []
for aile, ks in sorted(aile_kayit.items(), key=lambda x: -len(x[1])):
    tam = sum(1 for k in ks if k['esi_delta_tam'])
    imza = ' → '.join(f"{op}{hex(arg) if isinstance(arg, int) else ''}" for op, arg in aile)
    durum = 'TAM' if tam == len(ks) else 'BOZUK'
    if tam < len(ks):
        bozuk_aileler.append((aile, ks))
    print(f"  [{durum}] {tam}/{len(ks)}  {imza[:90]}")

print(f"\nbozuk aile sayısı: {len(bozuk_aileler)}")
print(f"toplam dword kaydı: {sum(len(v) for v in aile_kayit.values())}")
tam_toplam = sum(1 for s in sonuclar if s.get('esi_delta_tam'))
print(f"ESI-delta TAM: {tam_toplam}/{sum(1 for s in sonuclar if 'esi_hedef' in s)}")

# --- bozuk ailelerde F keşfi: işlem taraması ---
def ror(x, n):
    return ((x >> n) | (x << (32 - n))) & M32
def rol(x, n):
    return ((x << n) | (x >> (32 - n))) & M32
def bswap(x):
    return int.from_bytes(x.to_bytes(4, 'little'), 'big')

TEKLER = [('not', None), ('neg', None), ('inc', None), ('dec', None), ('bswap', None)] + \
         [(f'ror', n) for n in range(1, 32)] + [(f'rol', n) for n in range(1, 32)]

def uygula_diz(x, diz):
    for op, arg in diz:
        if op == 'xor':
            x ^= arg
        elif op == 'add':
            x = (x + arg) & M32
        elif op == 'sub':
            x = (x - arg) & M32
        elif op == 'ror':
            x = ror(x, arg)
        elif op == 'rol':
            x = rol(x, arg)
        elif op == 'not':
            x = ~x & M32
        elif op == 'neg':
            x = (-x) & M32
        elif op == 'inc':
            x = (x + 1) & M32
        elif op == 'dec':
            x = (x - 1) & M32
        elif op == 'bswap':
            x = bswap(x)
    return x

print("\n=== BOZUK AİLELERDE FORMÜL ARANIYOR (ESI-delta oracı) ===")
cozumler = {}
for aile, ks in bozuk_aileler:
    # her kayıt: x = enc ^ k, hedef = esi_hedef
    ornekler = [(s['value'] ^ s['ebx'], s['esi_hedef']) for s in ks]
    x0, y0 = ornekler[0]
    # 1 işlem: xor C / add C / sub C / tekli
    adaylar = []
    for op, arg in TEKLER:
        if uygula_diz(x0, [(op, arg)]) == y0:
            adaylar.append([(op, arg)])
    # 2 işlem: (xor|add|sub C) × tekli + tekli × tekli
    if not adaylar:
        for op, arg in TEKLER:
            for op2, arg2 in TEKLER:
                if uygula_diz(x0, [(op, arg), (op2, arg2)]) == y0:
                    adaylar.append([(op, arg), (op2, arg2)])
                    if len(adaylar) > 8:
                        break
            if adaylar:
                break
    # 3 işlem (sabitli): xor C → tekli → xor C2 tarzı
    if not adaylar:
        for op, arg in TEKLER:
            for op2, arg2 in TEKLER:
                for op3, arg3 in TEKLER:
                    if uygula_diz(x0, [(op, arg), (op2, arg2), (op3, arg3)]) == y0:
                        adaylar.append([(op, arg), (op2, arg2), (op3, arg3)])
                        if len(adaylar) > 4:
                            break
                if adaylar:
                    break
            if adaylar:
                break
    # adayları TÜM kayıtlarda doğrula
    dogru_aday = None
    for aday in adaylar:
        if all(uygula_diz(x, aday) == y for x, y in ornekler):
            dogru_aday = aday
            break
    if dogru_aday:
        cozumler[tuple(aile)] = dogru_aday
        imza = ' → '.join(f"{op}{hex(arg) if isinstance(arg, int) else ''}" for op, arg in dogru_aday)
        print(f"  ÇÖZÜLDÜ ({len(ks)} kayıt): {imza}")
    else:
        print(f"  ÇÖZÜLEMEDİ ({len(ks)} kayıt) — aday: {adaylar[:2] if adaylar else 'YOK'}")

json.dump({str(k): v for k, v in cozumler.items()},
          open('/home/z/my-project/work/v385/v408_aile_duzeltme.json', 'w'), indent=1)
print("\n→ work/v385/v408_aile_duzeltme.json")
