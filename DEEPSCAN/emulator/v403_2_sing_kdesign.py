#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-2: SING k_design aday hesabı — verdict borusunun tersinirliği.
δ = rol24( (((w ⊕ EBX) + C1) ⊕ C2) + C3 ),  w=0x328c1d26, C1=0x3e3939ae,
C2=0x1c005f1f, C3=0x69c66569, EBP=0x105229b9, iniş = EBP + δ.
Her aday hedef T için gereken EBX (k_design adayı) hesaplanır.
Bilinen: doğal EBX=0x8128c1fc → δ=0x0057a4af → iniş 0x10a9ce68 (fail)."""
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

def delta(ebx, w=W):
    return rol((((w ^ ebx) + C1) & M32) ^ C2 + C3 & M32 if False else
               ((((w ^ ebx) + C1) & M32) ^ C2), 24) if False else \
           rol24((((((w ^ ebx) + C1) & M32) ^ C2) + C3) & M32)

def rol24(x):
    return rol(x, 24)

def delta_hesapla(ebx, w=W):
    """δ = rol24( (((w ⊕ EBX) + C1) ⊕ C2) + C3 )"""
    x = ((w ^ ebx) + C1) & M32
    x ^= C2
    x = (x + C3) & M32
    return rol24(x)

def ebx_tersten(delta_hedef, w=W):
    """verilen δ için gereken EBX (boru tersinir)"""
    x = ror(delta_hedef, 24)            # en dış: rol24'i geri al
    x = (x - C3) & M32                  # +C3 geri al
    x ^= C2                             # ⊕C2 geri al
    x = (x - C1) & M32                  # +C1 geri al
    return w ^ x                        # ⊕w geri al

# ---- doğrulama: doğal değer ----
d_dogal = delta_hesapla(EBX_DOGAL)
print(f"doğrulama: EBX=0x{EBX_DOGAL:08x} → δ=0x{d_dogal:08x} → iniş 0x{(EBP+d_dogal)&M32:08x} (beklenen 0x10a9ce68, δ=0x0057a4af)")
assert d_dogal == 0x0057a4af, "δ formülü hatalı!"
assert (EBP + d_dogal) & M32 == 0x10a9ce68

# ters yön doğrulaması
ebx_geri = ebx_tersten(d_dogal)
print(f"ters-yön doğrulama: δ=0x{d_dogal:08x} → EBX=0x{ebx_geri:08x} (beklenen 0x{EBX_DOGAL:08x})")
assert ebx_geri == EBX_DOGAL

# ---- aday hedefler ----
print("\n=== ADAY HEDEFLER → GEREKEN EBX (k_design adayları) ===")
adaylar = [
    ('MOB host-VIP (aynı istemci hipotezi)', 0x042bb869),
    ('fail-başlatıcı (doğal)', 0x10a9ce68),
    ('SING süpürme anahtarı 0x2175a4ab hedefi', 0x2175a4ab),
]
# imaj içi: SING REGRING penceresinden bilinen iniş siteleri (v402_sing_dispatch)
try:
    sd = json.load(open('/home/z/my-project/work/v380/v402_sing_dispatch.json'))
    print('v402_sing_dispatch anahtarları:', list(sd.keys())[:8] if isinstance(sd, dict) else f'list[{len(sd)}]')
    inisler = set()
    if isinstance(sd, dict):
        for k in ('dispatchler', 'cekirdekler', 'inisler'):
            if k in sd:
                for e in sd[k]:
                    if isinstance(e, dict) and 'inis' in e:
                        inisler.add(int(e['inis'], 16) if isinstance(e['inis'], str) else e['inis'])
                    elif isinstance(e, (list, tuple)) and len(e) > 2:
                        try:
                            inisler.add(int(e[2], 16) if isinstance(e[2], str) else int(e[2]))
                        except Exception:
                            pass
    print(f'REGRING iniş evreni: {len(inisler)} tekil site')
    # en sık / en düşük adresli birkaç tanesini aday yap
    for t in sorted(inisler)[:6]:
        adaylar.append((f'REGRING iniş 0x{t:08x}', t))
except Exception as e:
    print('dispatch tablosu okunamadı:', e)

SONUC = {}
for ad, T in adaylar:
    d = (T - EBP) & M32
    k = ebx_tersten(d)
    dk = (k ^ EBX_DOGAL) & M32
    print(f"  {ad:44s} T=0x{T:08x}  δ=0x{d:08x}  EBX_req=0x{k:08x}  Δk_sing=0x{dk:08x}")
    SONUC[ad] = dict(T=f'0x{T:08x}', delta=f'0x{d:08x}', ebx_req=f'0x{k:08x}',
                     dk_sing=f'0x{dk:08x}')

# ---- MOB ile çapraz kontrol: MOB verdict borusu (v402c) ----
print("\n=== MOB ÇAPRAZ KONTROL (v402c değerleri) ===")
# MOB verdict: ecx = w ⊕ EBX; sub 0x4b994f98; rol1; not; [cmp 0x5c454bb9]; neg; add 0x68d63ccd; not; dec → δ
W_MOB = None
try:
    import struct
    d = open('/home/z/my-project/work/binaries/metin2-mobware-v3.dll','rb').read()
    # w-slot [0x10615b63] — retard1: RVA 0x615b63 → RAW 0x400 + (0x615b63-0x550000)
    off = 0x400 + (0x615b63 - 0x550000)
    W_MOB = struct.unpack('<I', d[off:off+4])[0]
    print(f"MOB w-slot [0x10615b63] = 0x{W_MOB:08x} (PACKED dosyadan)")
except Exception as e:
    print('MOB w-slot okunamadı:', e)

def mob_boru(ebx, w):
    x = (w ^ ebx) & M32
    x = (x - 0x4b994f98) & M32
    x = rol(x, 1)
    x = (~x) & M32
    ara = x                      # cmp 0x5c454bb9 burada
    x = (-x) & M32               # neg
    x = (x + 0x68d63ccd) & M32
    x = (~x) & M32
    x = (x - 1) & M32
    return x, ara

if W_MOB is not None:
    # tasarım anahtarıyla: ara-değer 0x5c454bb9 olmalı, δ → iniş 0x042bb869
    d_t, ara_t = mob_boru(0x79d9bb98, W_MOB)
    print(f"MOB tasarım (EBX=0x79d9bb98): ara=0x{ara_t:08x} (cmp sabiti 0x5c454bb9?), δ=0x{d_t:08x}")
    print(f"  iniş = 0x{(0x10bcc77f + d_t) & M32:08x} (EBP_before=0x10bcc77f; beklenen 0x042bb869)")
    d_n, ara_n = mob_boru(0xf3faa6e0, W_MOB)
    print(f"MOB doğal (EBX=0xf3faa6e0): ara=0x{ara_n:08x}, δ=0x{d_n:08x}")

json.dump(SONUC, open('/home/z/my-project/work/v380/v403_sing_kdesign_adaylar.json','w'), indent=1)
print("\nSONUÇ → work/v380/v403_sing_kdesign_adaylar.json")
