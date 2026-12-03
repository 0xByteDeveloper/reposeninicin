#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V392-2: SING CANLI KOŞUSU ANALİZİ — app-check PATCH sonrası fazın ilk
gözlemi. Kanallar: keylog (EBX), kdf_reads (imaj okuma), eips_log, img_okuma,
olay_yazma/okuma, api_insn, namelog.

Çıktılar:
  A) PATCH doğrulaması + app-check geçişi kanıtı
  B) Geçiş-sonrası EBX k-zinciri (MOB 385 adımla karşılaştırma)
  C) İsim-blob okumaları (SING manifest VA'ları) — isim-çözümleme fazı kanıtı
  D) Terminal kod-çiftliği okumaları (0x10bee200-0x10bf6200)
  E) El-sıkışma sözleşme deseni (final-hash → not → slot yazma)
"""
import json, struct, re
from collections import Counter

V = '/home/z/my-project/work/v379'
BUDGET = 145_000_000
PATCH_AT = 140_618_500
SING_AD = 0x10bee200
SING_SON = 0x10bf6200

# ---- A) PATCH + geçiş ----
print("=== A) PATCH VE GEÇİŞ ===")
log = open(f'{V}/log/v392a.log', errors='replace').read()
for satir in log.split('\n'):
    if 'PATCH' in satir or 'MAGIC_RET' in satir or 'bitti:' in satir or 'crash' in satir.lower():
        print("  " + satir[:150])

try:
    ozet = json.load(open(f'{V}/v392a_ozet.json'))
    print("  özet:", str(ozet)[:300])
except FileNotFoundError:
    pass

# ---- B) KEYLOG: EBX k-zinciri ----
print("\n=== B) EBX K-ZİNCİRİ (geçiş sonrası) ===")
try:
    kl = json.load(open(f'{V}/v392a_keylog.json'))
    print(f"  toplam kayıt: {len(kl)}")
    sonrasi = [k for k in kl if k[0] >= 140_700_000]
    print(f"  app-check sonrası (≥140.7M): {len(sonrasi)} EBX değişimi")
    if sonrasi:
        print(f"  ilk 10:")
        for k in sonrasi[:10]:
            print(f"    #{k[0]:,} @{k[1]:#x} EBX={k[2]:#010x} ESI={k[3]:#x} EBP={k[4]:#x}")
        print(f"  son 5:")
        for k in sonrasi[-5:]:
            print(f"    #{k[0]:,} @{k[1]:#x} EBX={k[2]:#010x}")
        # k-zinciri yapısı: ardışık EBX farkları (MOB: k ^= δ)
        farklar = Counter()
        for a, b in zip(sonrasi, sonrasi[1:]):
            farklar[b[2] ^ a[2]] += 1
        print(f"  en sık EBX-xor-delta: {[(hex(k), v) for k, v in farklar.most_common(6)]}")
except FileNotFoundError:
    print("  keylog yok")

# ---- C) KDF okumaları: isim blob avı ----
print("\n=== C) KDF İMAJ-OKUMALARI (isim-blob) ===")
try:
    kr = json.load(open(f'{V}/v392a_kdf_reads.json'))
    print(f"  toplam: {len(kr)}")
    sonrasi = [r for r in kr if r[0] >= 140_700_000]
    print(f"  ≥140.7M: {len(sonrasi)}")
    # SING isim VA kümesi
    isim_va = set()
    m = json.load(open('/home/z/my-project/download/sing_import_manifesti.json'))
    for mod, lst in (m.get('konumlar') or {}).items():
        for va_hex, nm in lst:
            isim_va.add(int(va_hex, 16))
    print(f"  SING isim VA kümesi: {len(isim_va)}")
    blob_okuma = [r for r in sonrasi if r[1] in isim_va]
    print(f"  isim-VA'ya denk gelen okuma: {len(blob_okuma)}")
    for r in blob_okuma[:12]:
        print(f"    #{r[0]:,} addr={r[1]:#x} value={r[2]:#x} eip={r[3]:#x}")
    # okuma adreslerinin bölgesel dağılımı
    if sonrasi:
        bolge = Counter((r[1] >> 16) for r in sonrasi)
        print(f"  okuma VA üst-16bit dağılımı: {[(hex(k), v) for k, v in bolge.most_common(10)]}")
except FileNotFoundError:
    print("  kdf_reads yok")

# ---- D) terminal kod-çiftliği okumaları ----
print("\n=== D) TERMİNAL KOD-ÇİFTLİĞİ OKUMALARI ===")
try:
    kr = json.load(open(f'{V}/v392a_kdf_reads.json'))
    farm = [r for r in kr if SING_AD <= r[1] < SING_SON]
    print(f"  kod-çiftliği okuma: {len(farm)}")
    for r in farm[:15]:
        print(f"    #{r[0]:,} addr={r[1]:#x} value={r[2]:#x} eip={r[3]:#x}")
except FileNotFoundError:
    pass

# ---- E) el-sıkışma sözleşme deseni ----
print("\n=== E) EL-SIKIŞMA DESENİ (final-hash → not → slot) ===")
try:
    sy = json.load(open(f'{V}/v392a_son_yazma.json'))
    print(f"  son_yazma: {len(sy)} kayıt · son 12:")
    for r in sy[-12:]:
        print(f"    #{r[0]:,} addr={r[1]:#x} value={r[2]:#x}" if len(r) >= 3 else f"    {r}")
except FileNotFoundError:
    print("  son_yazma yok")

# ---- F) API çağrıları + namelog ----
print("\n=== F) API / NAMELOG ===")
try:
    nl = json.load(open(f'{V}/v392a_namelog.json'))
    print(f"  namelog: {len(nl)} kayıt")
    for r in nl[-15:]:
        print(f"    {str(r)[:130]}")
except FileNotFoundError:
    print("  namelog yok")
try:
    ai = json.load(open(f'{V}/v392a_api_insn.json'))
    print(f"  api_insn: {len(ai)} kayıt · son 10:")
    for r in ai[-10:]:
        print(f"    {str(r)[:120]}")
except FileNotFoundError:
    print("  api_insn yok")

# ---- G) eips_log yeni siteler ----
print("\n=== G) EIPS LOG ===")
try:
    el = json.load(open(f'{V}/v392a_eips_log.json'))
    print(f"  toplam: {len(el)}")
    sonrasi = [r for r in el if r[0] >= 140_700_000]
    print(f"  ≥140.7M: {len(sonrasi)}")
    site = Counter(r[1] for r in sonrasi)
    print(f"  site dağılımı: {[(hex(k), v) for k, v in site.most_common(10)]}")
except FileNotFoundError:
    print("  eips_log yok")
