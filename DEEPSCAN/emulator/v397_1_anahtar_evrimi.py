#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V397-1: MESAJ ANAHTAR-EVRİMİ FORMÜLÜ — v397t yazmaçlı tam iz analizi.

Girdiler (RUN A — v397t):
  - tamiz.txt: 1.050.000 satır `insn eip eax ebx ecx edx esi edi esp ebp`
    (yürütme-ÖNCESİ durum — UC kod kancası; #135.4M → #136.45M ≈ 30,9 T-çevrimi)
  - yaz_pencere.json: #135.5-136.25M tüm yazmalar (değer+EIP'li)
  - img_okuma.npz: şablon sayfası okumaları (ct okuma anları)
  - olay metni: 126 karakter (NtRaiseHardError US0)

Analiz:
  A) iz yükle · B) yazıcı anları (eip=0x10781d01) · C) çevrim yapılandırması
  D) ks kümesi (ct^pt, 126) · E) ct-okuma anları · F) anahtar-aday avı
  G) formül testleri · H) doğrulama
"""
import json
import struct
from collections import Counter

import numpy as np

WORK = '/home/z/my-project/work'
TAG = 'v397t'
BASE = 0x10000000
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()
SABLON_VA = 0x10ae1b4a
MESAJ_VA = 0x2f6eac
YAZICI_EIP = 0x10781d01
MESAJ = ("File corrupted! This program has been manipulated and maybe\n"
         "it's infected by a Virus or cracked. This file won't work anymore.")

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


# ============================== A) TAM İZ =====================================
R('A) TAM İZ YÜKLEME:')
satir = []
with open(f'{WORK}/v379/{TAG}_tamiz.txt') as f:
    for ln in f:
        p = ln.split()
        satir.append([int(x, 16) for x in p[1:]] + [int(p[0])])
# sütunlar: eip eax ebx ecx edx esi edi esp ebp insn
A = np.array(satir, dtype=np.int64)
n_satir = len(A)
insn = A[:, 9]
eip = A[:, 0]
REGIDX = {'eax': 1, 'ebx': 2, 'ecx': 3, 'edx': 4, 'esi': 5, 'edi': 6,
          'esp': 7, 'ebp': 8}
R(f'   {n_satir:,} satır · #{insn[0]:,} → #{insn[-1]:,}')

# ============================== B) YAZICI ANLARI ==============================
y_idx = np.where(eip == YAZICI_EIP)[0]
R(f'B) YAZICI ANLARI: {len(y_idx)} talimat (eip=0x{YAZICI_EIP:x})')
yazici = []
for i in y_idx:
    yazici.append({'i': int(i), 'insn': int(insn[i]),
                   'ecx': int(A[i, REGIDX['ecx']]), 'eax': int(A[i, REGIDX['eax']]),
                   'edi': int(A[i, REGIDX['edi']]), 'ebx': int(A[i, REGIDX['ebx']])})
mesaj_yaz = [y for y in yazici if MESAJ_VA <= y['ecx'] < MESAJ_VA + 252]
R(f'   mesaj-hedefli: {len(mesaj_yaz)}')
for y in mesaj_yaz[:5]:
    k = (y['ecx'] - MESAJ_VA) // 2
    R(f'      #{y['insn']:,} hedef +{2 * k} EAX=0x{y['eax']:08x} '
      f'pt[{k}]={y['eax'] & 0xFFFF:#06x} {chr(y['eax'] & 0xFFFF)!r}')
fark = [mesaj_yaz[i + 1]['insn'] - mesaj_yaz[i]['insn'] for i in range(len(mesaj_yaz) - 1)]
R(f'   çevrim aralıkları: tekil {sorted(set(fark))[:8]} · adet {len(fark)}')

# ============================== C) pt + ks ====================================
pt_metin = [ord(c) for c in MESAJ]
R(f'C) MESAJ: {len(pt_metin)} karakter (US0)')
pt_iz = {y['ecx'] - MESAJ_VA: y['eax'] & 0xFFFF for y in mesaj_yaz}
uyum = sum(1 for ofset, v in pt_iz.items() if pt_metin[ofset // 2] == v)
R(f'   iz↔US0 pt uyumu: {uyum}/{len(pt_iz)}')
pt = pt_metin
ct = [struct.unpack('<H', DUMP[SABLON_VA - BASE + 2 * k:
                                SABLON_VA - BASE + 2 * k + 2])[0] for k in range(126)]
ks = [ct[k] ^ pt[k] for k in range(126)]
R(f'   ct ilk 10: {[hex(c) for c in ct[:10]]}')
R(f'   ks ilk 16: {[hex(x) for x in ks[:16]]}')
art = sum(1 for i in range(125) if ks[i + 1] > ks[i])
R(f'   ks artan: {art}/125 (%{100 * art / 125:.1f})')
# faz yapısı: sıçrama sınırları (V396: 8-çevrim-yakın yineleme)
yak = Counter()
for i in range(126):
    for d in range(1, 9):
        if i + d < 126 and abs(ks[i + d] - ks[i]) <= 16:
            yak[d] += 1
R(f'   |ks[k+d]-ks[k]|<=16 sayımı d=1..8: {dict(yak)}')
fark_ks = [ks[i + 1] - ks[i] for i in range(125)]
R(f'   ks fark en sık: {Counter(fark_ks).most_common(8)}')

# ============================== D) ct OKUMA ANLARI ============================
z = np.load(f'{WORK}/v379/{TAG}_img_okuma.npz')
n_, a_, s_ = z['n'], z['a'], z['s']
m = (a_ >= SABLON_VA) & (a_ < SABLON_VA + 252)
sablon_okuma = sorted(zip(n_[m].tolist(), a_[m].tolist(), s_[m].tolist()))
R(f'D) ŞABLON OKUMALARI: {len(sablon_okuma)}')
for t in sablon_okuma[:8]:
    R(f'      #{t[0]:,} @0x{t[1]:x} boyut {t[2]}')
# izde bu anlar: okuma talimatının kendisi + SONRAKİ satır (değer yazmaçta)
idx_map = {int(x): ii for ii, x in enumerate(insn.tolist())}

# ============================== E) ANAHTAR-ADAY AVI ===========================
R('E) ÇEVRİM-BAŞI YAZMAÇ VEKTÖRLERİ (yazıcı anında):')
vektor = []
for y in mesaj_yaz:
    i = y['i']
    vek = {r: int(A[i, REGIDX[r]]) for r in REGIDX}
    vektor.append((y, vek))
for r in REGIDX:
    deger = [v[1][r] for v in vektor]
    tekil = len(set(deger))
    sabit = 'SABİT' if tekil == 1 else ''
    artan = sum(1 for i in range(len(deger) - 1) if deger[i + 1] > deger[i])
    mon = f'MONOTON({artan}/{len(deger) - 1})' if tekil > 1 and artan >= len(deger) * 0.85 else ''
    R(f'   {r}: tekil {tekil}/{len(vektor)} {sabit} {mon} '
      f'ilk={[hex(x) for x in deger[:6]]}')
# yazıcı anı dışında: ct-okuma anındaki yazmaçlar
R('   — ct-okuma anlarındaki yazmaç farkları (çevrim 0 ↔ 1):')
ct_an = [t for t in sablon_okuma if t[0] in idx_map][:60]
if len(ct_an) >= 2:
    i0, i1 = idx_map[ct_an[0][0]], idx_map[ct_an[1][0]]
    for r in REGIDX:
        v0, v1 = int(A[i0, REGIDX[r]]), int(A[i1, REGIDX[r]])
        if v0 != v1:
            R(f'      {r}: 0x{v0:08x} → 0x{v1:08x} (fark {v1 - v0:+d})')

# ============================== F) ks ↔ YAZMAÇ İLİŞKİLERİ =====================
R('F) ks ↔ YAZMAÇ DİLİM İLİŞKİLERİ (yazıcı anı, iz-içi çevrimler):')
for r in REGIDX:
    deger = [v[1][r] for v in vektor]
    for ad, maske, kay in (('lo16', 0xFFFF, 0), ('hi16', 0xFFFF, 16),
                           ('b0', 0xFF, 0), ('b1', 0xFF, 8), ('b2', 0xFF, 16),
                           ('b3', 0xFF, 24)):
        isabet = sum(1 for j in range(min(len(deger), len(ks)))
                     if (deger[j] >> kay) & maske == ks[j])
        oran = isabet / min(len(deger), len(ks))
        if oran > 0.25:
            R(f'   {r}.{ad} == ks[j]: {isabet}/{min(len(deger), len(ks))} '
              f'(%{100 * oran:.0f})')

# ============================== G) FORMÜL TESTLERİ ============================
R('G) ks EVRİM FORMÜLÜ TESTLERİ:')
# G1: 32-bit görünüm — ardışık çiftler
ks32 = [ks[k] | (ks[k + 1] << 16) for k in range(125)]
for op in ('xor', 'add'):
    fark32 = Counter()
    for k in range(124):
        v = (ks32[k + 1] ^ ks32[k]) if op == 'xor' else \
            ((ks32[k + 1] - ks32[k]) & 0xFFFFFFFF)
        fark32[v] += 1
    R(f'   ks32 {op}-fark en sık: {[(hex(a), b) for a, b in fark32.most_common(4)]}')
# G2: kaydırma-testi — ks[k] ile ks[k+1] bit ilişkisi
rol_isabet = Counter()
for kay in range(1, 16):
    c = sum(1 for k in range(125)
            if ((ks[k] << kay | ks[k] >> (16 - kay)) & 0xFFFF) == ks[k + 1])
    if c:
        rol_isabet[kay] = c
R(f'   rol16(ks[k])=ks[k+1] isabet: {dict(rol_isabet)}')
# G3: ks[k+1]-ks[k] in yapısal çözümlemesi — ct bağımlılığı
d = [ks[k + 1] - ks[k] for k in range(125)]
ct_fark = [ct[k + 1] - ct[k] for k in range(125)]
pt_fark = [pt[k + 1] - pt[k] for k in range(125)]
R(f'   d=ks-fark ilk 20: {d[:20]}')
R(f'   ct-fark ilk 20: {ct_fark[:20]}')
# korelasyon: d ~ ct-fark? (anahtar sabitse d = ct-fark - pt-fark)
ort_d = sum(d) / len(d)
R(f'   ort d: {ort_d:.1f} · d-tekil {len(set(d))}/125')
eslesen = sum(1 for k in range(125) if d[k] == ct_fark[k] - pt_fark[k])
R(f'   d == ct-fark - pt-fark: {eslegen}/125' if False else
  f'   d == ct_fark-pt_fark: {sum(1 for k in range(125) if d[k] == ct_fark[k] - pt_fark[k])}/125')
# G4: kayıt-tamponu yazıcı EDI
edi_diz = [y['edi'] for y in mesaj_yaz]
R(f'   yazıcı EDI ilk 8: {[hex(x) for x in edi_diz[:8]]} · adımlar '
  f'{[edi_diz[i + 1] - edi_diz[i] for i in range(min(7, len(edi_diz) - 1))]}')

SONUC['mesaj_yazici'] = [{k2: (hex(v) if isinstance(v, int) else v)
                          for k2, v in y.items()} for y in mesaj_yaz]
SONUC['ks'] = ks
SONUC['ct'] = ct
SONUC['pt'] = pt
SONUC['ks32'] = ks32
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v397_anahtar_evrimi.json', 'w'),
          ensure_ascii=False, indent=1)
R(f'→ work/v380/v397_anahtar_evrimi.json')
