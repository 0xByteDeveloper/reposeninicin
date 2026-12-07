#!/bin/bash
# V422-3: 16M İZ-UFKU — bölge-29 öngörü testi (crc 0x3032dad5 @~#8.133.785;
# 8M koşusu yürüyüşün 544. baytında bitti) + bölge 30+ keşfi + bölge
# sonlanma davranışı (imaj yüzdesi ↔ bölge sayısı).
# MOB · TRACE_FROM=1 · TRACE_MAX=16.8M · yazma/okuma pencere 0-16M.
cd /home/z/my-project
TAG=v422t9
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=16000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=1
export V373_TRACE_MAX=16800000
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=16000000
export V373_YAZPLO=0
export V373_YAZPHI=16000000
export V373_YAZRING=800000
export V373_OKRING=800000
export V373_TAG=$TAG
echo "KOSU: $TAG — 16M iz-ufku (bölge-29 öngörü testi + bölge 30+) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "Bitti|bitti|KEYLOG|TAM İZ|OLAY" work/v393/log/$TAG.log | tail -8
