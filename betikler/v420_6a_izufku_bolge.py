#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-6a: 4M İZ-UFKU ANALİZİ — bölge 5+ üretimlerinin bulunması
(V420 önerisi madde 6; v420t2 koşusu: 4M talimat, 144 sn, çökme yok).

V418-4a yönteminin 4M izine uygulanması:
  1) BOYUT yazımları: 4-yazıcı EIP (0x1059f407/0x10753c45/0x106b6135/
     0x10bf92be) — bölge sırasıyla boyut değerleri (bölge 1: 0x4559 ...)
  2) COMMIT yazımları: 0xffbc @0x2f7b5a — bölge kayıt-bitirleri
  3) crc/bas üretimi: ECX'te crc→bas dizisi (~3.473 talimat arayla) —
     v420t2 izinden tarama (bölge 5+ için envanter yok — izden türet)
  4) yeni izin genel envanteri: API/rdtsc sayıları, yazım-üretim fazları
"""
import json
import sys
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()

# ---- 1) yazım olayları ----
yz = json.load(open(f'{W}/v420t2_olay_yazma.json'))
print(f'yazma olayı: {len(yz):,} · [{int(yz[0][0]):,} → {int(yz[-1][0]):,}]',
      flush=True)

BOYUT_EIP = {'0x1059f407', '0x10753c45', '0x106b6135', '0x10bf92be'}
boyutlar = []          # (insn, deger) — bölge boyut yazımları
commitler = []         # (insn) — 0xffbc @0x2f7b5a
for e in yz:
    insn, adres, boyut, deger, eip = int(e[0]), e[1], int(e[2]), e[3], e[4]
    if eip in BOYUT_EIP and adres == '0x2f7b5a':
        boyutlar.append((insn, int(deger, 16)))
    elif adres == '0x2f7b5a' and deger == '0xffbc':
        commitler.append(insn)
print(f'boyut yazımı (4-yazıcı EIP, 0x2f7b5a): {len(boyutlar)}')
for i, (insn, d) in enumerate(boyutlar[:12]):
    print(f'  bölge? {i+1}: {d:#x} @#{insn:,}')
print(f'commit (0xffbc@0x2f7b5a): {len(commitler)} → {[f"#{c:,}" for c in commitler[:12]]}')

# ---- 2) 0x2f7b5a çevresindeki TÜM yazımlar (kayıt yapısı) ----
kayit = {}
for e in yz:
    insn, adres, boyut, deger, eip = int(e[0]), e[1], int(e[2]), e[3], e[4]
    a = int(adres, 16)
    if 0x2f7b40 <= a <= 0x2f7b80:
        kayit.setdefault(a, []).append((insn, int(deger, 16), eip))
print(f'\n0x2f7b40-0x2f7b80 yazım adresleri: {len(kayit)}')
for a in sorted(kayit):
    vs = kayit[a]
    print(f'  {a:#x}: {len(vs)} yazım · ilk {vs[0][1]:#x} @#{vs[0][0]:,} '
          f'· son {vs[-1][1]:#x} @#{vs[-1][0]:,}')

# ---- 3) crc→bas ECX dizisi: izden bölge 5+ crc/bas türetme ----
# V418 deseni: crc ECX'te görünür → ~3.473 talimat sonra bas ECX'te.
# Yöntem: boyut yazım insn'lerinden GERİYE doğru: boyut→crc (~2.7k önce)
# → bas (~3.5k sonra). İzde ECX değer-zincirini oku.
print(f'\n--- izden ECX crc/bas adayları (bölge 5+) ---', flush=True)
iz = {}
with open(f'{W}/v420t2_tamiz.txt') as f:
    for satir in f:
        p = satir.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            iz[n] = (int(p[1], 16), int(p[2], 16), int(p[3], 16),
                     int(p[4], 16))
print(f'iz: {len(iz):,} satır · {time.time()-t0:.0f} sn', flush=True)

# bilinen bölge 1-4 crc/bas (V418) — deseni doğrula, sonra 5+'ı türet
BILINEN = {2: (0xbf20f499, 0x10589791), 3: (0xc0ce978a, 0x106a886e),
           4: (0x9088cb2c, 0x10b6e579)}
# crc/bas ECX'te: iz[n] = (eip, eax, ebx, ecx) — ecx = p[4]? hayır:
# iz[n] = (eip, eax, ebx, ecx, edx) — ecx = 4. eleman (index 3)
# V418 kayıtları: crc @#876.505 ECX=0xbf20f499 — doğrula:
for b, (crc, bas) in BILINEN.items():
    n_crc = 876505 if b == 2 else 916020 if b == 3 else 969311
    gercek = iz.get(n_crc)
    if gercek:
        print(f'bölge {b} crc doğrula @#{n_crc:,}: ECX={gercek[3]:#x} '
              f'beklenen {crc:#x} {"✓" if gercek[3] == crc else "✗"}')

# bölge 5+ : boyut yazımlarından ileriye — her boyut sonrası ilk ~2.8k
# pencerede ECX'te yeni crc-benzeri değer (0x1_______ aralığı zor —
# tümü tara: bölge 4 bilinen son — 5. boyut yazımından sonraki
# ECX değişimlerinden crc/bas çıkarımı için üretim sitesi EIP'lerini kullan)
# V418: crc ECX'te @0x... üretim EIP'leri — v418_4a param_ilet'ten:
# (yazmac='ecx') — üretim EIP'lerini bilmiyoruz; izden ECX'in
# 'kalıcı-görünüm' değerlerini çıkar (ilk kez görünüm)
print(f'\nECX ilk-görünüm taraması (1M-4M, üretim adayları)...', flush=True)
gorulen = set()
ecx_ilk = []
for n in sorted(iz):
    ecx = iz[n][3]
    if ebx_e := (ecx not in gorulen):
        gorulen.add(ecx)
        ecx_ilk.append((n, ecx))
# bölge 5+ üretim aralığı: 973.042 (bölge 4 bas) sonrası
# crc/bas değerleri: bas 0x10xxxxxx (imaj içi), crc 32-bit dağınık
aday_bas = [(n, v) for n, v in ecx_ilk
            if n > 1_000_000 and 0x10000000 <= v < 0x10c00000]
print(f'1M-4M arası ECX ilk-görünüm: {len(ecx_ilk):,} · '
      f'imaj-içi (bas adayı): {len(aday_bas)}')
for n, v in aday_bas[:24]:
    print(f'  ECX={v:#x} ilk @#{n:,}')

json.dump({'boyutlar': [(i, hex(d)) for i, d in boyutlar],
           'commitler': commitler,
           'kayit_yazim': {hex(a): [(i, hex(v), e) for i, v, e in vs]
                           for a, vs in kayit.items()},
           'ecx_bas_aday': [(n, hex(v)) for n, v in aday_bas]},
          open(f'{W}/v420_6a_izufku_bolge.json', 'w'), indent=1)
print(f'→ v420_6a_izufku_bolge.json · {time.time()-t0:.0f} sn')
