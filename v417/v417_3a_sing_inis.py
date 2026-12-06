#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V417-3a: SING İNİŞ MODELİ AYNASI — Y293'ün (MOB: EBP_fark_j = delta_(j-1))
SING yürüyüşüne transferi ve türetilmesi.

Yöntem:
  1) Tam izden (v414s3_tamiz.txt) her yürüyüş adımının yazıcı-insn'inde EBP oku
     (819 adım + reset).
  2) fark_j = EBP_j - EBP_{j-1} (mod 2^32); EBP-değiştiren adım KÜMESİ çıkar.
  3) Model sınaması: fark_j ≡ delta_{j-1}? (MOB modeli) — değilse olası
     ilişkiler taranır (delta_{j-1}, delta_j, imza/delta, işaret).
  4) Çapraz doğrulama: s1/s2 yamalı keylog EBP sütunları + bölge-faz süpürme
     penceresi (adım 793→795) etrafında model sürekliliği.

Çıktı: v417_3a_sing_inis.json
"""
import json
import sys
import importlib.util

spec = importlib.util.spec_from_file_location(
    'sing_motoru', '/home/z/my-project/scripts/v416_2b_sing_motoru.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF

borular = m.borulari_kur()
adimlar = m.adimlar          # 820 kayıt (reset dahili)
assert len(borular) == len(adimlar) - 1

# motor deltaları (819/819 keylog-doğrulanmış)
ebx = m.RESET_EBX
deltalar = []
for a in borular:
    d, yeni, _, _, _ = a.replay(ebx)
    deltalar.append(d)
    ebx = yeni
assert ebx == m.K_BEKLENEN

# yazıcı insn'leri (adım j → adimlar[j+1]['insn'])
yazici_insn = [k['insn'] for k in adimlar[1:]]
reset_insn = adimlar[0]['insn']

# tam izden EBP oku (yazıcı insn satırı)
ebp_iz = {}
hedef = set(yazici_insn) | {reset_insn}
with open(f'{W}/v414s3_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n in hedef:
                ebp_iz[n] = int(p[7], 16)
            if n > 141307700:
                break
print(f'izden EBP okunan yazıcı: {len(ebp_iz)}/{len(hedef)}')

ebp_dizi = [ebp_iz[reset_insn]] + [ebp_iz[n] for n in yazici_insn]
print(f'EBP yörüngesi: {len(ebp_dizi)} nokta (reset dahili)')

# EBP-değiştiren adım kümesi + fark modeli
ebp_adim = []
farklar = []
for j in range(1, len(ebp_dizi)):
    f1 = (ebp_dizi[j] - ebp_dizi[j-1]) & M32
    farklar.append(f1)
    if f1:
        ebp_adim.append(j)          # j: 1..819 (adım indeksi — adımlar 0'dan)
print(f'EBP-değiştiren adım: {len(ebp_adim)} / 819 · ilk 20: {ebp_adim[:20]}')

# model sınamaları
def eslesme(fnk, adimlar_alt):
    ok, top = 0, 0
    ihlal = []
    for j in adimlar_alt:
        top += 1
        if fnk(j) == farklar[j-1]:
            ok += 1
        elif len(ihlal) < 8:
            ihlal.append({'adim': j, 'fark': hex(farklar[j-1]),
                          'model': hex(fnk(j))})
    return ok, top, ihlal

# A) MOB modeli: fark_j = delta_{j-1} (adım indeksi: deltalar[j-1] = adım j-1'nin deltası)
okA, topA, ihlA = eslesme(lambda j: deltalar[j-1], ebp_adim)
print(f'\n[A] fark_j = delta_(j-1): {okA}/{topA}')
# B) fark_j = delta_j
okB, topB, ihlB = eslesme(lambda j: deltalar[j], ebp_adim)
print(f'[B] fark_j = delta_j:     {okB}/{topB}')

# C) fark = ±delta / imza varyantları (32-bit)
def varyantlar(d):
    return {'d': d, '-d': (-d) & M32, 'bswap': int.from_bytes(
        d.to_bytes(4, 'little'), 'big'), 'rol8': ((d << 8) | (d >> 24)) & M32,
        'ror8': ((d >> 8) | (d << 24)) & M32}
en_iyi = None
for ad, fn in varyantlar(deltalar[0]).items():
    def yap(j, fn=fn):
        d = deltalar[j-1] if ad in ('d', '-d') else deltalar[j if ad != 'd' else j-1]
        v = varyantlar(d)
        return {'d': v['d'], '-d': v['-d'], 'bswap': v['bswap'],
                'rol8': v['rol8'], 'ror8': v['ror8']}[ad]
    ok, top, _ = eslesme(yap, ebp_adim)
    if en_iyi is None or ok > en_iyi[1]:
        en_iyi = (ad, ok, top)
    print(f'[C] fark_j = {ad}(delta): {ok}/{top}')

# D) EBP-değişmeyen adımlarda delta=0 mi? (yapısal tutarlılık)
sifir_delta_ebp_degis = sum(1 for j in range(1, 820)
                            if farklar[j-1] == 0 and deltalar[j-1] != 0)
ebp_degis_delta_sifir = sum(1 for j in ebp_adim if deltalar[j-1] == 0)
print(f'\nEBP-sabit ama delta≠0: {sifir_delta_ebp_degis} · EBP-değişir ama delta=0: {ebp_degis_delta_sifir}')

# E) iz-gap (bölge-faz süpürmesi) etrafında süreklilik: adım 793→795
gap_notu = None
if 794 <= len(farklar):
    gap_notu = {'adim_793_fark': hex(farklar[792]),
                'adim_794_fark': hex(farklar[793]),
                'adim_795_fark': hex(farklar[794]),
                'anlam': 'bölge-faz süpürme penceresi (adım 793→795) EBP modeli sürekliliği'}
print(f'sweep-gap çevresi farklar: {gap_notu}')

sonuc = {
    'model_mob': f'fark_j = delta_(j-1): {okA}/{topA}',
    'model_b': f'fark_j = delta_j: {okB}/{topB}',
    'ebp_adim_sayisi': len(ebp_adim),
    'ebp_adimlar': ebp_adim,
    'ihlal_A': ihlA,
    'ebp_yorungesi_ilk20': [hex(x) for x in ebp_dizi[:20]],
    'sifir_delta_ebp_degis': sifir_delta_ebp_degis,
    'ebp_degis_delta_sifir': ebp_degis_delta_sifir,
    'gap_cevresi': gap_notu,
}
json.dump(sonuc, open(f'{W}/v417_3a_sing_inis.json', 'w'),
          indent=1, ensure_ascii=False)
print('→ v417_3a_sing_inis.json')
