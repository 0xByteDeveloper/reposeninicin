#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-2c: SING hash2 çıkarımı + host-bölge EBX_req taraması.
(a) v402b REGRING'den uzun-faz (4.117-iter hash) sonundaki EDX (=hash2_sing)
(b) hash2 → pipe(w ⊕ hash2) → anlamlı iniş?
(c) host-bölge [0x0400000,0x0800000] + imaj taraması: her T için EBX_req;
    EBX_req ∈ gözlenen-değer kümesi (süpürme anahtarı, tohumlar, EBP'ler,
    iş-listesi değerleri...) veya bayt-deseni 'güzel' ise aday."""
import json

M32 = 0xFFFFFFFF
W = 0x328c1d26
C1, C2, C3 = 0x3e3939ae, 0x1c005f1f, 0x69c66569
EBP = 0x105229b9
EBX_DOGAL = 0x8128c1fc

def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x
def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x
def delta_hesapla(ebx, w=W):
    x = ((w ^ ebx) + C1) & M32
    x ^= C2
    return rol((x + C3) & M32, 24)
def ebx_tersten(d, w=W):
    x = ror(d, 24)
    x = (x - C3) & M32
    x ^= C2
    x = (x - C1) & M32
    return w ^ x

# ---- (a) SING hash2: uzun-faz sonu EDX ----
# format: (insn, hex_adres, 'mnemonic op', [eax,ebx,ecx,edx,esi,edi,ebp,esp])
rr = json.load(open('/home/z/my-project/work/v379/v402b_regring.json'))
print(f"v402b REGRING: {len(rr)} kayıt  #{rr[0][0]:,} → #{rr[-1][0]:,}")
# uzun faz #141,220,521→#141,306,993; verdict dispatch #141,307,692-706
son = [r for r in rr if 141_307_500 <= r[0] <= 141_307_710]
print("\nverdict çevresi (insn, addr, EDX, ESI, EBX):")
for r in son[:16]:
    g = r[3]
    print(f"  #{r[0]:,} {r[1]:10s} {r[2][:26]:26s} EDX=0x{g[3]:08x} ESI=0x{g[4]:08x} EBX=0x{g[1]:08x}")

# uzun faz sonu (hash döngüsü bitişi ~#141,306,993)
faz_son = [r for r in rr if 141_306_900 <= r[0] <= 141_307_100]
if faz_son:
    edx_final = faz_son[-1][3][3]
    print(f"\nuzun-faz sonu EDX (hash2_sing adayı): 0x{edx_final:08x} @#{faz_son[-1][0]:,}")
    for r in faz_son[-6:]:
        print(f"    #{r[0]:,} EDX=0x{r[3][3]:08x} EAX=0x{r[3][0]:08x} {r[2][:20]}")

    # (b) hash2 anahtar hipotezi
    d = delta_hesapla(edx_final)
    T = (EBP + d) & M32
    print(f"\n  hash2=EBX hipotezi: δ=0x{d:08x} → T=0x{T:08x}")

# ---- (c) gözlenen-değer kümesi ----
gozlenen = {0x2175a4ab: 'SING süpürme anahtarı', 0x1070e1ff: 'SING tohum',
            0x105229b9: 'SING verdict EBP', 0x8128c1fc: 'zehir-k',
            0x328c1d26: 'w-slot', 0xef340745: 'MOB süpürme', 0x10615fe0: 'MOB tohum',
            0x79d9bb98: 'MOB tasarım', 0x8ab6b572: 'MOB el-sıkışma',
            0x28381adf: 'MOB hash2'}
# v401b keylog'tan SING'te gözlenen EBX değerleri (ilk 40K kayıt — hız)
kl = json.load(open('/home/z/my-project/work/v379/v401b_keylog.json'))
kl_degerler = set(r[2] for r in kl[:60000])
ebp_degerler = set(r[4] for r in kl[:60000])
print(f"\nkeylog EBX evreni (ilk 60K): {len(kl_degerler)} tekil; EBP: {len(ebp_degerler)}")

# ---- host-bölge taraması ----
print("\n=== HOST-BÖLGESİ TARAMASI [0x0400000, 0x0800000) ===")
bulunan = []
for T in range(0x0400000, 0x0800000):
    d = (T - EBP) & M32
    k = ebx_tersten(d)
    if k in gozlenen:
        bulunan.append((T, k, gozlenen[k]))
    elif k in kl_degerler:
        bulunan.append((T, k, 'keylog-gözlenen-EBX'))
print(f"  eşleşme: {len(bulunan)}")
for T, k, ad in bulunan[:15]:
    print(f"  T=0x{T:08x} ← EBX_req=0x{k:08x} ({ad})")

# ---- bayt-deseni güzelliği: ASCII dizisi EBX_req ----
print("\n=== ASCII-DESEN TARAMASI (host bölgesi) ===")
ascii_bulunan = []
for T in range(0x0400000, 0x0800000):
    d = (T - EBP) & M32
    k = ebx_tersten(d)
    b = k.to_bytes(4, 'little')
    if all(0x20 <= c < 0x7f for c in b):  # 4 yazdırılabilir bayt
        ascii_bulunan.append((T, b))
print(f"  tam-ASCII EBX_req: {len(ascii_bulunan)}")
for T, b in ascii_bulunan[:20]:
    print(f"  T=0x{T:08x} ← EBX_req baytları {b}")

# ---- SING w-slot çevresi: doğum bölgesi baytları (MOB'un 0x10615b67 analojisi) ----
import struct
SING = open('/home/z/my-project/work/binaries/Singularity_final.dll', 'rb').read()
# SING akış bölgesi .retard1 içinde: [0x1070e1ff, 0x1070ec3e]
# RVA = 0x70e1ff; .retard1 VA=0x550000 RAW=0x400 (PACKED)
def sing_dword(va):
    off = 0x400 + (va - 0x10000000 - 0x550000)
    return struct.unpack('<I', SING[off:off+4])[0]
print("\n=== SING AKIŞ UÇLARI (PACKED dosyadan) ===")
for va in (0x1070e1ff, 0x1070ec39, 0x1070ec3d, 0x1070ec41):
    print(f"  [0x{va:08x}] = 0x{sing_dword(va):08x}")

json.dump(dict(hash2_sing=f'0x{edx_final:08x}' if faz_son else None,
               host_eslesme=[(hex(T), hex(k), ad) for T, k, ad in bulunur] if False else
                            [(hex(T), hex(k), ad) for T, k, ad in bulunan[:50]],
               ascii_aday=[(hex(T), b.decode()) for T, b in ascii_bulunan[:50]]),
          open('/home/z/my-project/work/v380/v403_sing_host_tarama.json', 'w'), indent=1)
print("\n→ work/v380/v403_sing_host_tarama.json")
