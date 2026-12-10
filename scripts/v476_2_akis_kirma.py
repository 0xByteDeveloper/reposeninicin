#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V476-2: H4-adım-2 çekirdek — .idata akışının kırılması.

Adımlar:
  A) IAT-dizi bölgesi (0xe4000-0xe4620): akış ⊕ özgün nameRVA dizileri
     → anahtar-akışı (keystream). Aile testleri (Y17 rotl+add / LCG / xor).
     NOT: özgün dosya burada HİPOTEZ-ÜRETİMİ için okunuyor; yöntemin
     kendisi (kırıldıktan sonra) referanssız doğrulanacak — dürüst kayıt.
  B) 0x4620+ bölgesi: özgün yapının (descriptor/OFT/hint-name) paketli
     karşılığı — 16-bayt küme adayları (168 hedef).
  C) Aile bulunursa: referanssız çözüm (yalnız dosyadan) + tam doğrulama.
"""
import json
import os
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
pak_pe = PE32(pak_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)

VA = 0xe4000
O = orj_veri[0xdb400:0xdb400 + 0x2000]
ic = akislar.get(VA)
P = bytes(ic) + b'\x00' * max(0, 0x2000 - len(ic)) if ic else b'\x00' * 0x2000


def _rotl32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


# ── A) keystream çıkışı (IAT-dizi bölgesi) ────────────────────────────
descs = []
p = 0xdba20
while True:
    oft, ts, fc, nrva, iat, boy = struct.unpack_from('<6I', orj_veri, p)
    if nrva == 0 and iat == 0:
        break
    descs.append((oft, iat))
    p += 20

print("A) IAT-dizi bölgesi keystream (akış ⊕ özgün):")
bolge_ks = {}
for oft, iat in descs:
    off = iat - VA
    n = 0
    while True:
        t = struct.unpack_from('<I', O, off + n * 4)[0]
        if t == 0:
            break
        n += 1
    ks = bytes(a ^ b for a, b in zip(P[off:off + n * 4], O[off:off + n * 4]))
    bolge_ks[iat] = ks
    print(f"  IAT@{hex(iat)} n={n}: ks={ks.hex()}")

# aile testi 1: Y17 — ks[i] = (rotl32(key, i) + i) & 0xFF, i = bölge-içi konum
print("\nA-Test1: Y17 ailesi (bölge-içi i, konumdan key çözümü):")
for iat, ks in bolge_ks.items():
    cozum = None
    for i0 in range(len(ks)):
        if i0 + 24 > len(ks):
            break
        # i0 konumundaki ks'den key'in alt-bayt pencere denemeleri yerine:
        # doğrudan key brute-force — 32 bit çok; pencere yaklaşımı:
        # ks[i] = (rotl32(key,i)+i)&0xFF → key'in 32 bitten dönen penceresi
        # i<8 için rotl LSB = key bits (32-i..) — key >> (32-i) düşük 8 bit
        # tam key'i 3 konumdan kurma: i, i+8, i+16 konumlarındaki baytlar
        # key bits: rotl32(key,i) LSB8 = ((key << i)>>24..) karışık — dene:
        for key in range(0x10000):          # önce 16-bit key uzayı (hız)
            tamam = True
            for i in range(min(24, len(ks))):
                if (ks[i] if False else 0):
                    pass
                beklenen = (_rotl32(key, i) + i) & 0xFF
                if i < len(ks) and ks[i] != beklenen:
                    tamam = False
                    break
            if tamam:
                cozum = key
                break
        if cozum is not None:
            break
    print(f"  IAT@{hex(iat)}: 16-bit key uzayı → {'key=0x%x' % cozum if cozum is not None else 'EŞLEŞMEDİ'}")

# aile testi 2: ks[i] = (K + i*C) & 0xFF (LCG-doğrusal) — 2 bilinmeyen, ilk
# 2 konumdan çöz + kalanla doğrula; C taraması 1..255
print("\nA-Test2: doğrusal aile ks[i]=(K+i*C)&0xFF:")
for iat, ks in bolge_ks.items():
    bulundu = None
    for C in range(1, 256):
        if all(ks[i] == (ks[0] + i * C) & 0xFF for i in range(len(ks))):
            bulundu = (ks[0], C)
            break
    print(f"  IAT@{hex(iat)}: " + (f"K=0x{bulundu[0]:02x} C=0x{bulundu[1]:02x}" if bulundu else "EŞLEŞMEDİ"))

# A-Test4: ks sıfır-koşuları ↔ 18 kalıcı API'nin özgün dizideki yuvası
print("\nA-Test4: ks'de 4-bayt sıfır koşuları ↔ kalıcı-18 yuvası:")
pak_d = pak_veri
pdd = struct.unpack_from('<I', pak_d, struct.unpack_from('<I', pak_d, 0x3c)[0] + 0x18 + 0x60 + 8)[0]
# kalıcı-18: (dll, ad, iat_rva) — .]9M DD[1]'den (yukarıda çözüldü: .x' iat)
# özgün dizilerden yuva indeksini bul
for oft, iat in descs:
    off = iat - VA
    ks = bolge_ks[iat]
    n = len(ks) // 4
    for j in range(n):
        if ks[j * 4:j * 4 + 4] == b'\x00\x00\x00\x00':
            t = struct.unpack_from('<I', O, off + j * 4)[0]
            if t & 0x80000000:
                nmv = f'ordinal_{t & 0xFFFF:x}'
            elif VA <= t < VA + 0x2000:
                nh = 0xdb400 + (t - VA)
                z = O.find(b'\x00', nh + 2)
                nmv = O[nh + 2:z if z > 0 else nh + 2].decode('ascii', 'replace') if z > 0 else '?'
            else:
                nmv = f'<dışarı RVA {hex(t)}>'
            enc4 = P[off + j * 4:off + j * 4 + 4]
            print(f"  {hex(iat)} slot{j}: ks=00000000 · özgün giriş={nmv!r} "
                  f"(değer={hex(t)}) · paketli={enc4.hex()}")

# aile testi 3: ks per-slot — her 4 baytın kendi anahtarı mı?
# ks[4j..4j+3] için: ks[4j+3] = enc[4j+3]^0 , ks[4j+2] = enc[4j+2]^0x0e
# → dosyadan (referanssız!) okunabilen değerler; ks'in bu konumlarda
# Y17/rotl ailesiyle key çıkarması: rotl32(key,i) LSB pencere karakteri
print("\nA-Test3: referanssız erişilebilir konumlar (pt[2]=0x0e, pt[3]=0x00):")
for iat, ks in list(bolge_ks.items())[:3]:
    print(f"  IAT@{hex(iat)} ks: {ks.hex()}")
    print(f"    dosyadan (enc): {P[iat - VA:iat - VA + 16].hex()}")
    print(f"    enc[2::4]={P[iat - VA + 2:iat - VA + 16:4].hex()} (ks[2::4]=enc^0e: "
          f"{bytes(b ^ 0x0e for b in P[iat - VA + 2:iat - VA + 16:4]).hex()})")
    print(f"    enc[3::4]={P[iat - VA + 3:iat - VA + 16:4].hex()} (=ks[3::4], pt=00)")

# ── B) 0x4620+ bölgesi — 16-bayt küme adayları ────────────────────────
print("\nB) 0x4620+ bölgesi (özgün: descriptor/OFT/hint-name):")
# özgünde bu bölge ~0x17e0 bayt; paketlide ne var?
O_ust = O[0x620:0x1e0e]
P_ust = P[0x620:0x1e0e]
nz = sum(1 for b in P_ust if b)
print(f"  paketli 0x4620-0xe5e0e: sıfır-olmayan bayt {nz}/{len(P_ust)}")
# 16-bayt grid: dolu bloklar
dolu = []
for off in range(0, len(P_ust) - 16, 16):
    blok = P_ust[off:off + 16]
    if any(blok):
        dolu.append((0xe4620 + off, blok))
print(f"  dolu 16-bayt blok: {len(dolu)} · hedef 168")
for va, blok in dolu[:12]:
    print(f"    @{hex(va)}: {blok.hex(' ')}")
# ardışık dolu blokların küme yapısı (8/12/16 bayt kalıpları)
print("\nB2) nonzero-run haritası (0x4620+):")
runs = []
i = 0
while i < len(P_ust):
    if P_ust[i]:
        j = i
        while j < len(P_ust) and P_ust[j]:
            j += 1
        runs.append((0xe4620 + i, j - i))
        i = j
    else:
        i += 1
print(f"  run sayısı: {len(runs)} · uzunluk dağılımı:")
from collections import Counter
print(f"  {dict(Counter(u for _, u in runs).most_common(12))}")
for va, u in runs[:20]:
    print(f"    @{hex(va)}: {u} bayt → {P[va - VA:va - VA + min(u, 24)].hex(' ')}")

json.dump({'bolge_ks': {hex(k): v.hex() for k, v in bolge_ks.items()},
           'runs': [(hex(a), u) for a, u in runs],
           'dolu_blok': [(hex(a), b.hex()) for a, b in dolu]},
          open(f'{KOK}/out/v476/akis_kirma.json', 'w'), indent=1)
print("\nJSON → out/v476/akis_kirma.json")
