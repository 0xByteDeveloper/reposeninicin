#!/bin/bash
# V421-7: 8M İZ-UFKU — bölge 17+ keşfi (v420t2 4M bütçesi bölge-16 commit
# #3.294.169'dan sonra kesiyordu; bölge-17 yürüyüşü #3.333.551'de başladı,
# 56.696 bayt · commit öngörüsü #4.240.687 crc=0x84b1e915 — 8M koşusu
# bu ÖNGÖRÜYÜ test eder + bölge 18+ üretimlerini yakalar).
# MOB · TRACE_FROM=1 · TRACE_MAX=8.4M · yazma/okuma pencere 0-8M.
cd /home/z/my-project
TAG=v421t7
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=8000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=1
export V373_TRACE_MAX=8400000
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=8000000
export V373_YAZPLO=0
export V373_YAZPHI=8000000
export V373_YAZRING=800000
export V373_OKRING=800000
export V373_TAG=$TAG
echo "KOSU: $TAG — 8M iz-ufku (bölge 17+ öngörü testi) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "Bitti|bitti|KEYLOG|TAM İZ|OLAY" work/v393/log/$TAG.log | tail -8
