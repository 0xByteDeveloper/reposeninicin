#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-3c (Görev 3 canlı analiz): CRC zincirinin birebir doğrulaması.

Girdiler: work/v385/v407k2_crc_fetch.json (fetch @0x10721d6d + tanımlayıcı
@0x106141f1), v407k2_crc_write.json (sonuç deposu @0x106141e9),
v407k2_oku_pencere.json (+reg).

ÖNGÖRÜLERİN SINANMASI:
  Ö5: ECX zinciri = CRC-32 aritmetiği (c'=(c>>8)^T[(b^c)&0xff], c0=0)
  Ö9: depolanan = ~c_final = zlib.crc32(bölge, 0xFFFFFFFF);
      [0x106e4c60..0x106e4ca0) için statik öngörü 0x33b1706a
  Ö10: tanımlayıcı akışı: d = ~(ror(ror((raw^ebx),3)-1,2)); ebx ^= d; esi += d
  Ö11: her bölge başında ECX=0
"""
import json
import os
import struct
import zlib

D = '/home/z/my-project/work/v385'
FETCH_EIP = 0x10721d6d
TANIM_EIP = 0x106141f1
CIKTI = '/home/z/my-project/download/v407_crc_analiz.json'

poly = 0xEDB88320
T = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ (poly if c & 1 else 0)
    T.append(c)


def ror32(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def yukle(ad):
    p = os.path.join(D, ad)
    return json.load(open(p)) if os.path.exists(p) else None


cf = yukle('v407k2_crc_fetch.json') or []
cw = yukle('v407k2_crc_write.json') or []
print(f"crc_fetch: {len(cf)} kayıt · crc_write: {len(cw)} kayıt")

fetch = [r for r in cf if int(r[1], 16) == FETCH_EIP]
tanim = [r for r in cf if int(r[1], 16) == TANIM_EIP]
print(f"fetch: {len(fetch)} · tanımlayıcı: {len(tanim)}")

# ---- bölgelere ayır: adres +1 artışıyla zincirlenen fetch grupları ----
bolgeler = []
cur = None
for r in fetch:
    insn, eip, addr, size, val, eax, ebx, ecx, edx, esi, edi, ebp = r
    insn, addr, val = int(insn), int(addr, 16), int(val, 16)
    eax, ebx, ecx, edx, esi, edi, ebp = (int(x, 16) for x in
                                         (eax, ebx, ecx, edx, esi, edi, ebp))
    if cur and cur['son_adr'] + 1 == addr and insn - cur['son_insn'] < 400:
        cur['baytlar'].append(val & 0xff)
        cur['ecxler'].append(ecx)
        cur['eaxler'].append(eax)
        cur['son_adr'], cur['son_insn'] = addr, insn
        cur['son_edx'] = edx
    else:
        cur = dict(bas_adr=addr, son_adr=addr, bas_insn=insn, son_insn=insn,
                   baytlar=[val & 0xff], ecxler=[ecx], eaxler=[eax],
                   ilk_ecx=ecx, ilk_edx=edx, ilk_edi=edi, ilk_ebp=ebp,
                   ilk_esi=esi, son_edx=edx)
        bolgeler.append(cur)
print(f"\nbölgeler: {len(bolgeler)}")
toplam_tam = zincir_tam = 0
for b in bolgeler:
    n = len(b['baytlar'])
    # Ö5: zincir doğrulaması — her fetch'teki ECX bir önceki adımın sonucu mu?
    c = b['ilk_ecx']
    tamam = True
    for i in range(n):
        beklenen = c
        gercek = b['ecxler'][i]
        if i > 0 and gercek != beklenen:
            tamam = False
            break
        c = (c >> 8) ^ T[(b['baytlar'][i] ^ c) & 0xff]
    # Ö9: depolanan değer öngörüsü
    saklanan = (~c) & 0xFFFFFFFF if b.get('ilk_ecx') == 0 else None
    zlib_es = zlib.crc32(bytes(b['baytlar']), 0xFFFFFFFF) if b['ilk_ecx'] == 0 else None
    toplam_tam += 1 if tamam else 0
    zincir_tam += 1
    print(f"  bölge 0x{b['bas_adr']:08x}..0x{b['son_adr']:08x} ({n} bayt) "
          f"@#{b['bas_insn']:,}..{b['son_insn']:,} · ilkECX=0x{b['ilk_ecx']:08x} "
          f"ilkEDX=0x{b['ilk_edx']:x} · zincir={'TAM' if tamam else 'KIRIK'}"
          + (f" · depolanan≈0x{saklanan:08x} zlib=0x{zlib_es:08x}"
             f" eşleşme={'EVET' if saklanan == zlib_es else 'HAYIR'}"
             if saklanan is not None else ''))
print(f"\nÖ5 zincir: {toplam_tam}/{zincir_tam} bölge TAM")

# ---- crc_write: depolanan sonuçlar ----
print(f"\nÖ9 sonuç depoları ({len(cw)}):")
for r in cw[:12]:
    insn, eip, addr, size, val = r[:5]
    regs = r[5:]
    print(f"  #{int(insn):,} [{addr}] = 0x{int(val,16):08x} · ECX=0x{int(regs[2],16):08x} "
          f"EBP=0x{int(regs[6],16):08x} EAX=0x{int(regs[0],16):08x}")

# ---- tanımlayıcı akışı ----
print(f"\nÖ10 tanımlayıcı yükleri ({len(tanim)}):")
for r in tanim[:12]:
    insn, eip, addr, size, val, eax, ebx, ecx, edx, esi, edi, ebp = r
    raw, ebx, edi = int(val, 16), int(ebx, 16), int(edi, 16)
    d = ror32(ror32((raw ^ ebx) & 0xFFFFFFFF, 3) - 1 & 0xFFFFFFFF, 2)
    d = (~d) & 0xFFFFFFFF
    print(f"  #{int(insn):,} [EDI=0x{int(addr,16):08x}] raw=0x{raw:08x} "
          f"EBX=0x{ebx:08x} → d=0x{d:08x} · ECX(sonuç)=0x{int(ecx,16):08x} "
          f"EDI_after=0x{(int(addr,16)+4)&0xFFFFFFFF:08x}")

# ---- OKP penceresi: başka okuyucular var mı? ----
okp = yukle('v407k2_oku_pencere.json') or []
from collections import Counter
eip_sayac = Counter(r[4] for r in okp)
print(f"\nOKP penceresi okumaları: {len(okp)} · EIP dağılımı: "
      f"{dict(eip_sayac.most_common(5))}")
okpreg = yukle('v407k2_oku_pencere_reg.json') or []
if okpreg:
    print(f"OKPREG örnekleri: {len(okpreg)}")
    for r in okpreg[:4]:
        print(f"  #{int(r[0]):,} EIP=0x{int(r[1],16):08x} "
              f"EAX=0x{int(r[2],16):08x} ECX=0x{int(r[4],16):08x} "
              f"EBP=0x{int(r[8],16):08x}")

json.dump(dict(fetch=len(fetch), tanim=len(tanim), write=len(cw),
               bolgeler=[dict(bas=f"0x{b['bas_adr']:08x}",
                              son=f"0x{b['son_adr']:08x}", n=len(b['baytlar']),
                              ilk_ecx=f"0x{b['ilk_ecx']:08x}",
                              ilk_edx=b['ilk_edx'],
                              ilk_edi=f"0x{b['ilk_edi']:08x}",
                              ilk_ebp=f"0x{b['ilk_ebp']:08x}",
                              baytlar=[hex(x) for x in b['baytlar']][:8],
                              saklanan=(hex((~__import__('zlib').crc32(
                                  bytes(b['baytlar']), 0xFFFFFFFF)) & 0xFFFFFFFF)
                                  if b['ilk_ecx'] == 0 else None))
                          for b in bolgeler],
               zincir_tam=f"{toplam_tam}/{zincir_tam}"),
          open(CIKTI, 'w'), ensure_ascii=False, indent=1)
print(f"\nyazıldı: {CIKTI}")
