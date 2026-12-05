#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-1d: AİLE SINIFLANDIRMASI — geçiş-dword vs değer-dword + net kanıtlar.

Model (V408-1a/1b/1c üzerine):
  Her VM adımı = (bayt, dword) çifti; iki dword-ailesi:
  - GEÇİŞ-aileleri (esi_ilerlet ile biter): decoded = ESI'ye işaretli ekleme
  - DEĞER-aileleri (vm_yazin [ebp] içerir): decoded = [ebp]'ye yazılan değer,
    ESI DEĞİŞMEZ; ardından 0x105f1b25 'mov edx,[ebp]' ile geri okunur (V408-2a)
  - BAYT-aileleri: decoded ∈ {0,4,...,60} = [esp+decoded] VM-yığın slot ofseti;
    yazılan değer = EDX (önceki adımın geri-okunan değeri)
"""
import json
from collections import Counter

sonuclar = json.load(open('/home/z/my-project/work/v385/v408_desifre_sonuclar.json'))
semb = json.load(open('/home/z/my-project/work/v385/v408_zincir_sembolik.json'))

# eip → aile-sonu tipi (esi_ilerlet / vm_yazin / anahtar_guncelle-son)
eip_son = {}
for z in semb:
    is_ = z['islemler']
    parca = []
    for op, arg in is_:
        if op == 'okuma' and parca:
            break
        parca.append((op, arg))
    son_tip = None
    for op, arg in parca:
        if op == 'esi_ilerlet':
            son_tip = 'GECIS'
        elif op == 'vm_yazin':
            son_tip = 'DEGER'
    if son_tip is None and parca and parca[-1][0] == 'anahtar_guncelle':
        son_tip = 'GECIS' if z['tur'] == 'dword' else 'BAYT'
    eip_son[z['eip']] = son_tip or ('BAYT' if z['tur'] == 'bayt' else '?')

for s in sonuclar:
    s['sinif'] = eip_son.get(s['eip'], '?')

print("=== SINIF DAĞILIMI ===")
print(Counter(s['sinif'] for s in sonuclar))

# ESI testi: sadece GECIS sınıfında
def isaretli(x):
    return x - 0x100000000 if x >= 0x80000000 else x

print("\n=== GECİŞ-AİLELERİ: ESI-İLERLEME TESTİ ===")
tam, top, hatalar = 0, 0, []
for i, s in enumerate(sonuclar[:-1]):
    nxt = sonuclar[i + 1]
    if s['sinif'] == 'GECIS' and s['bits'] == 32:
        top += 1
        if isaretli(s['decoded']) == nxt['esi'] - s['esi']:
            tam += 1
        else:
            hatalar.append((s, nxt))
print(f"ESI-ilerleme (yalnız GECIS): {tam}/{top} = %{100*tam/max(top,1):.1f}")
for s, nxt in hatalar[:8]:
    print(f"  #{s['insn']:,} {s['eip']} dec=0x{s['decoded']:08x}({isaretli(s['decoded']):+,}) "
          f"ΔESI={nxt['esi']-s['esi']:+,}")

print("\n=== DEĞER-AİLELERİ: ESI-SABİT + [ebp] YAZIM MODELİ ===")
dtam, dtop = 0, 0
degerler = []
for i, s in enumerate(sonuclar[:-1]):
    nxt = sonuclar[i + 1]
    if s['sinif'] == 'DEGER' and s['bits'] == 32:
        dtop += 1
        if nxt['esi'] == s['esi']:
            dtam += 1
        degerler.append(s['decoded'])
print(f"ESI-sabit (yalnız DEGER): {dtam}/{dtop} = %{100*dtam/max(dtop,1):.1f}")
print(f"değer-dword'ler: {len(degerler)} kayıt, benzersiz: {len(set(degerler))}")
for v in sorted(set(degerler)):
    print(f"  0x{v:08x} ×{degerler.count(v)}")

# bayt → VM slot indeksleri
print("\n=== BAYT → VM-YIĞIN SLOT İNDEKSİ (decoded/4) ===")
bayt_slot = Counter(s['decoded'] // 4 for s in sonuclar if s['bits'] == 8)
print("slot dağılımı:", dict(sorted(bayt_slot.items())))

# anahtar-evrimi: sadece aynı-geçiş içinde ardışık kayıtlar (insn mesafesi < 500)
print("\n=== ANAHTAR-EVRİMİ (insn mesafesi < 500 — aynı VM adımı içi) ===")
kt, kp = 0, 0
for i, s in enumerate(sonuclar[:-1]):
    nxt = sonuclar[i + 1]
    if not s.get('dec_reg') or nxt['insn'] - s['insn'] > 500:
        continue
    if s['dec_reg'].replace(' ', '') == 'bl,al':
        bek = s['ebx'] ^ (s['decoded'] & 0xFF)
    else:
        bek = s['ebx'] ^ s['decoded']
    kp += 1
    if bek == nxt['ebx']:
        kt += 1
print(f"anahtar-evrimi (yakın ardışık): {kt}/{kp} = %{100*kt/max(kp,1):.1f}")

json.dump(sonuclar, open('/home/z/my-project/work/v385/v408_desifre_sonuclar.json', 'w'), indent=1)
print("\n→ güncellendi (sinif alanı eklendi)")
