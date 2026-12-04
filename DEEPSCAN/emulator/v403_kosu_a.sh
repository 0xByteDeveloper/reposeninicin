#!/bin/bash
# V403a: TOHUM-SOYU BAZ KOŞUSU (Görev 1 — Δk'in zincir-öncesi girişi)
# Bulgu (v403 ön-analizi): zincir tohumu #128,056,235'te EBX←ESI=0x10615fe0
# (ADRES-tohum, iş-listesinden okundu). REGRING[F2+F3] + geniş keylog +
# iş-listesi EIPS + dev yazma/okuma ring → tohumu iş-listesine YAZAN kod ve
# imleç hesabının girdileri (yol baytları? dosya?) tam çözülecek.
# Kanallar:
#   REGRING  [127.4M,128.1M] — GMFNW-2 #127,477,355 → GPWS → GWOI → zincir → doğum → verdict
#   EIPS     0x10732c2a (iş-listesi tüketimi: mov esi,edx) + 0x106abd42 (A1)
#            + 0x1058d8f7 (verdict) + 0x10bca97f (doğum-sonrası)
#   KEYLOG   [120.4M,128.2M] — süpürme-sonu→olay tam EBX evrimi (v400b çapraz)
#   YAZRING/OKRING 1.5M — iş-listesi yazmaları + yığın okumaları (yol baytları dahil)
#   IMGRING2 500K — imaj okuma değerleri (akış tüketimi doğrulaması)
cd /home/z/my-project
TAG=v403a
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V373_RRLO=127400000
export V373_RRHI=128100000
export V373_RRMAX=800000
export V373_EIPS=0x10732c2a,0x106abd42,0x1058d8f7,0x10bca97f
export V373_EIPSLO=127400000
export V373_EIPSHI=128100000
export V373_EIPLOGMAX=200000
export V373_KEYLOG=1
export V373_KLLO=120400000
export V373_KLHI=128200000
export V373_IMGRING2=500000
export V373_IMGFILT2LO=0x10000000
export V373_IMGFILT2HI=0x10c03000
export V373_IMGRING=0
export V373_YAZRING=1500000
export V373_OKRING=1500000
export V373_RINGEIP=1
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — tohum-soyu baz koşusu (REGRING F2+F3 + iş-listesi EIPS) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "REGRING|EIPS:|KEYLOG|OLAY|crash|bitti:|yazma dökümü|okuma dökümü" work/v378/log/$TAG.log | head -14
