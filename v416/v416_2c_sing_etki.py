#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V416-2c: SING ETKİ HARİTASI + REKEY TAKVİMİ (v415_1b metodolojisinin SING
transferi).

Motor: v416_2b (819 adım · delta 819/819 · k=0x8128c1fc birebir).
Amaç:
  1) adım-bazlı etki: adım j fetch baytlarını ^=0xFF → tam yürüyüş → Δk
  2) REKEY tespiti: delta = G(D)⊕EBX (tam-XOR öz-eşitleme) adımları
  3) etkili bayt uzayı (atfüzyon uzayı) — Δk_sing=0x862a063d için
Çıktı: v416_2c_sing_etki_haritasi.json
"""
import json
import sys
import random
import time

sys.path.insert(0, '/home/z/my-project/scripts')
from v416_2b_sing_motoru import borulari_kur, RESET_EBX, IMG, va2off, K_BEKLENEN

W = '/home/z/my-project/work/v393'
K_ORIG = K_BEKLENEN  # 0x8128c1fc

t0 = time.time()
borular = borulari_kur()


def tam_yuruyus(yama):
    ebx = RESET_EBX
    for a in borular:
        _, yeni, _, _, _ = a.replay(ebx, yama=yama)
        ebx = yeni
    return ebx


# ---- 1) adım-bazlı etki haritası (tam tarama) ----
etkili, etkisiz = [], []
for j, a in enumerate(borular):
    if not a.fetch:
        etkisiz.append(j)
        continue
    ea, boyut = a.fetch['ea'], a.fetch['boyut']
    off = va2off(ea)
    yama = {ea + i: IMG[off + i] ^ 0xFF for i in range(boyut)}
    k = tam_yuruyus(yama)
    (etkili if k != K_ORIG else etkisiz).append(j)
print(f'etkili adım: {len(etkili)} / {len(borular)} · etkisiz: {len(etkisiz)}')
if etkili:
    print(f'ilk etkili: {min(etkili)} · son etkili: {max(etkili)}')
    bloklar, bas, onceki = [], etkili[0], etkili[0]
    for j in etkili[1:]:
        if j != onceki + 1:
            bloklar.append((bas, onceki))
            bas = j
        onceki = j
    bloklar.append((bas, onceki))
    print('etkili bloklar:', bloklar)

# ---- 2) REKEY tespiti (rastgele maske testi) ----
random.seed(41616)
rekeyler = []
kismi = []
for j, a in enumerate(borular):
    tur = None
    for deneme in range(3):
        maske = random.getrandbits(32)
        d0, e0, _, _, _ = a.replay(RESET_EBX)
        d1, e1, _, _, _ = a.replay(RESET_EBX ^ maske)
        fark = d0 ^ d1
        if fark == maske:
            tur = 'rekey'
        elif fark == 0:
            tur = tur or 'bagimsiz'
        else:
            tur = 'kismi'
            break
    if tur == 'rekey':
        rekeyler.append(j)
    elif tur == 'kismi':
        kismi.append(j)
print(f'\nREKEY (delta=G(D)⊕EBX) adımları: {rekeyler}')
print(f'kısmi-EBX-bağımlı adım: {len(kismi)} {kismi[:20]}')

# ---- 3) etkili bayt uzayı ----
kapsam = {}
for j in etkili:
    a = borular[j]
    if not a.fetch:
        continue
    ea, boyut = a.fetch['ea'], a.fetch['boyut']
    for i in range(boyut):
        kapsam.setdefault(ea + i, []).append(j)
print(f'\netkili bayt konumu: {len(kapsam)}')
if kapsam:
    print(f'aralık: [{hex(min(kapsam))}, {hex(max(kapsam))}] '
          f'= {max(kapsam) - min(kapsam) + 1} bayt')

# ---- 4) Δk_sing atfüzyon uzayı raporu ----
dk = 0x862a063d
print(f'\nΔk_sing = 0x{dk:08x} (k_gözlenen ^ k_tasarım) — atfüzyon uzayı: '
      f'{len(kapsam)} bayt')

json.dump({
    'adim_sayisi': len(borular),
    'etkili_adim': etkili,
    'etkisiz_adim_sayisi': len(etkisiz),
    'rekey_adimlar': rekeyler,
    'kismi_ebx_bagimli_adim': kismi,
    'etkili_bayt_konum': {hex(p): js for p, js in sorted(kapsam.items())},
    'etkili_bayt_sayisi': len(kapsam),
    'etkili_bayt_aralik': [hex(min(kapsam)), hex(max(kapsam))]
    if kapsam else None,
    'dk_sing': hex(dk),
    'k_orijinal': hex(K_ORIG),
    'sure_sn': round(time.time() - t0, 1),
}, open(f'{W}/v416_2c_sing_etki_haritasi.json', 'w'), indent=1)
print(f'→ v416_2c_sing_etki_haritasi.json ({time.time()-t0:.1f} sn)')
