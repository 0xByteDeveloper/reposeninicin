#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2j: v377b verdict penceresi analizi.

1) cmp_log (#128.09M-#128.10M): verdict karşılaştırması — hangi talimat, işlenenler
2) kdf_reads (#128.0M-#128.25M): hash2'nin bayt akışı + SBOX erişimleri
3) hash2 tam rekonstrüksiyon: okunan baytlar + SBOX tablosuyla final hesabı
4) k_ours'un verdict anındaki değeri + keylog sonu
"""
import json, struct
from collections import Counter

V = '/home/z/my-project/work/v377'
M = 0xFFFFFFFF

# ---- 1) CMP LOG ----
cmplog = json.load(open(f'{V}/v377b_cmp_log.json'))
print(f"cmp_log: {len(cmplog)} kayıt, #{cmplog[0][0]:,}..#{cmplog[-1][0]:,}")
# 0x5c454bb9 sabitini taşıyan cmp'ler
print("\n=== 0x5c454bb9 sabitli cmp'ler ===")
for n, a, s, r in cmplog:
    if '5c454bb9' in s.lower():
        print(f"  #{n:,} 0x{a}: {s}")
        print(f"     EAX={r['EAX']:08x} EBX={r['EBX']:08x} ECX={r['ECX']:08x} EDX={r['EDX']:08x} "
              f"ESI={r['ESI']:08x} EDI={r['EDI']:08x} EBP={r['EBP']:08x} ESP={r['ESP']:08x}")

# hash2-final (0x1060b356) civarındaki cmp'ler
print("\n=== hash2-final (#128,096,430) civarı cmp'ler (±400 insn) ===")
for n, a, s, r in cmplog:
    if 128096100 <= n <= 128096800:
        print(f"  #{n:,} 0x{a}: {s}   [ECX={r['ECX']:08x} EAX={r['EAX']:08x} EDX={r['EDX']:08x} EBX={r['EBX']:08x}]")

# ---- 2) KDF READS: SBOX + veri akışı ----
kr = json.load(open(f'{V}/v377b_kdf_reads.json'))
print(f"\nkdf_reads: {len(kr)} kayıt, #{kr[0][0]:,}..#{kr[-1][0]:,}")
# EIP dağılımı
ce = Counter(r[3] for r in kr)
print(f"benzersiz EIP: {len(ce)}; top-8: {[(hex(a), b) for a, b in ce.most_common(8)]}")
# adres dağılımı: SBOX (0x1075d7e0), hash2 bölgesi (0x10719ff1-0x1071a666), diğer
SBOX = 0x1075d7e0
sbox_okuma = [r for r in kr if SBOX <= r[1] < SBOX + 0x400]
bolge = [r for r in kr if 0x10719ff1 <= r[1] <= 0x1071a666]
print(f"SBOX okuma: {len(sbox_okuma)}  (0x{SBOX:08x}+0x400)")
print(f"hash2 bölgesi okuma: {len(bolge)}")
diger = [r for r in kr if not (SBOX <= r[1] < SBOX + 0x400) and not (0x10719ff1 <= r[1] <= 0x1071a666)]
da = Counter(r[1] for r in diger)
print(f"diğer okuma: {len(diger)}; adres top-8: {[(hex(a), b) for a, b in da.most_common(8)]}")

# ---- 3) HASH2 bayt akışı: bölge okumalarının SERİSİ ----
bolge.sort(key=lambda r: r[0])
print(f"\nbölge okuma insn aralığı: #{bolge[0][0]:,}..#{bolge[-1][0]:,}")
addrs = [r[1] for r in bolge]
sirali = all(b >= a for a, b in zip(addrs, addrs[1:]))
print(f"monoton artan: {sirali}; benzersiz: {len(set(addrs))}; ilk: {hex(addrs[0])}, son: {hex(addrs[-1])}")

# hash2'yi YAPAN EIP'ler (bölgeyi okuyanlar)
be = Counter(r[3] for r in bolge)
print(f"bölgeyi okuyan EIP'ler: {[(hex(a), b) for a, b in be.most_common(6)]}")
# SBOX'u okuyan EIP'ler
se = Counter(r[3] for r in sbox_okuma)
print(f"SBOX'u okuyan EIP'ler: {[(hex(a), b) for a, b in se.most_common(4)]}")
# zaman ilişkisi: hash2 döngüsü = bölge okuması ile SBOX okuması dönüşümlü mü?
karisik = sorted(bolge[:40] + sbox_okuma[:40], key=lambda r: r[0])
print("\nilk 24 okuma (zaman sırası, bölge+SBOX karışık):")
for r in karisik[:24]:
    tip = 'SBOX' if SBOX <= r[1] < SBOX + 0x400 else 'VERİ'
    print(f"  #{r[0]:,} [0x{r[1]:08x}] = 0x{r[2]:08x} {tip} @0x{r[3]:08x}")

# ---- 4) KEYLOG SONU (verdict anı) ----
kl = json.load(open(f'{V}/v377b_keylog.json'))
print(f"\nkeylog: {len(kl)} kayıt; son 5:")
for e in kl[-5:]:
    print(f"  #{e[0]:,} 0x{e[1]:08x} EBX=0x{e[2]:08x} ESI=0x{e[3]:08x} EBP=0x{e[4]:08x}")
# verdict anındaki EBX (hash2-final #128,096,430 civarı)
yakin = [e for e in kl if 128096000 <= e[0] <= 128096500]
print(f"verdict civarı EBX kayıtları: {len(yakin)}")
for e in yakin[:8]:
    print(f"  #{e[0]:,} 0x{e[1]:08x} EBX=0x{e[2]:08x}")
