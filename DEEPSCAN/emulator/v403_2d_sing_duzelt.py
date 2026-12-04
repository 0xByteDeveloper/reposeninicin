#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-2d: SING değer-düzeltme — doğru .UzA2 eşlemesi + hash2 doğru anı.
Önceki hatam: MOB'un .retard1 eşlemesini SING'e uyguladım (0x550000 taban) —
SING'in blob'u .UzA2 (VA 0x506000, RAW 0xc00). w-slot ve akış uçları yeniden
okunur; hash2 = uzun-faz döngüsünün SON İTERASYONUNDAKI EDX."""
import json
import struct

M32 = 0xFFFFFFFF
W_RT = 0x328c1d26      # çalışma-zamanı ölçümü (V402)
C1, C2, C3 = 0x3e3939ae, 0x1c005f1f, 0x69c66569
EBP_V = 0x105229b9

SING = open('/home/z/my-project/work/binaries/Singularity_final.dll', 'rb').read()
UZA2_VA, UZA2_RAW = 0x506000, 0xc00

def sing_dword(va):
    rva = va - 0x10000000
    assert 0x506000 <= rva < 0x506000 + 0x6f0200, hex(va)
    off = UZA2_RAW + (rva - UZA2_VA)
    return struct.unpack('<I', SING[off:off+4])[0]

print("=== SING AKIŞ DEĞERLERİ (doğru .UzA2 eşlemesi) ===")
for va, ad in ((0x1070e1ff, 'tohum (zincir-başı)'),
               (0x1070ec39, 'w-slot (verdict)'),
               (0x1070ec3d, 'verdict bayt-adımı'),
               (0x1070ec3e, 'fail-başlatıcı bayt'),
               (0x10bee415, 'uzun-faz hash bölge başı')):
    try:
        print(f"  [0x{va:08x}] {ad:26s} = 0x{sing_dword(va):08x}")
    except AssertionError:
        print(f"  [0x{va:08x}] {ad:26s} = .UzA2 DIŞI")

w_dosya = sing_dword(0x1070ec39)
print(f"\nw-slot: dosya=0x{w_dosya:08x}  çalışma-zamanı=0x{W_RT:08x}  "
      f"{'EŞİT ✓ (akış bölgesi dosya-birebir)' if w_dosya == W_RT else 'FARKLI ✗ (runtime yazması var!)'}")

# ---- hash2: döngü sonu EDX ----
rr = json.load(open('/home/z/my-project/work/v379/v402b_regring.json'))
# uzun faz döngüsü: #141,220,521 → ~#141,306,993; yürüyüş #141,306,990'da sürdü
# döngünün son iterasyonları: EDX'nin değiştiği son anlar
print("\n=== UZUN-FAZ DÖNGÜ SONU (EDX izi) ===")
pencere = [r for r in rr if 141_306_500 <= r[0] <= 141_307_050]
edx_onceki, degisimler = None, []
for r in pencere:
    edx = r[3][3]
    if edx != edx_onceki:
        degisimler.append((r[0], edx, r[1], r[2][:24]))
        edx_onceki = edx
print(f"pencerede {len(degisimler)} EDX değişimi — son 14:")
for n, e, a, s in degisimler[-14:]:
    print(f"  #{n:,} {a:10s} {s:24s} EDX=0x{e:08x}")

# döngü deseni: 4.117 iterasyon — döngü gövdesi siteleri
govde = {}
for r in pencere[:2000]:
    govde[r[1]] = govde.get(r[1], 0) + 1
print("\ndöngü sonu sık siteler:", sorted(govde.items(), key=lambda kv: -kv[1])[:6])

# hash2 adayı: döngüden ÇIKIŞ anındaki EDX (yürüyüş başlamadan önceki son değer)
# yürüyüş #141,306,990'da başlıyor → önceki EDX
son_edx = degisimler[-1][1] if degisimler else None
print(f"\nhash2_sing adayı (döngü-sonu EDX): 0x{son_edx:08x}")

# ---- hash2 hipotez testi ----
def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x

def delta_hesapla(ebx, w):
    x = ((w ^ ebx) + C1) & M32
    x ^= C2
    return rol((x + C3) & M32, 24)

if son_edx:
    d = delta_hesapla(son_edx, W_RT)
    print(f"hash2=anahtar hipotezi: δ=0x{d:08x} → T=0x{(EBP_V + d) & M32:08x}")

    # ters: MOB tasarım anahtarı SING süpürme-benzeri mi? (çapraz kontrol)
    for ad, k in (('SING süpürme 0x2175a4ab', 0x2175a4ab),
                  ('MOB tasarım 0x79d9bb98', 0x79d9bb98)):
        d2 = delta_hesapla(k, W_RT)
        print(f"  {ad}: δ=0x{d2:08x} → T=0x{(EBP_V + d2) & M32:08x}")

json.dump(dict(w_dosya=f'0x{w_dosya:08x}', w_rt=f'0x{W_RT:08x}',
               esit=(w_dosya == W_RT),
               hash2_sing=f'0x{son_edx:08x}' if son_edx else None),
          open('/home/z/my-project/work/v380/v403_sing_deger_duzeltme.json', 'w'), indent=1)
