#!/bin/bash
# V423-2: 32M İZ-UFKU — bölge-66 öngörü ZEMİN GERÇEKLEĞİ (crc 0x9d6e2a6d
# @~#16.073.007; 16M koşusu yürüyüşün 26.048/30.610. baytında bitti) +
# bölge-67+ keşfi + bölge sonlanma oranı (4M→16 · 8M→28 · 16M→65 · 32M→?).
# YAZRING dersi (V422-3a): 16M koşusunda halka 60.000'de döndü — bu koşuda
# 800.000 (beklenen yığın-yazma ~240K < 800K → kayıp yok).
# MOB · TRACE_FROM=1 · TRACE_MAX=33M · yazma/okuma pencere 0-32M.
cd /home/z/my-project
TAG=v423u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=32000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=1
export V373_TRACE_MAX=33000000
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=32000000
export V373_YAZPLO=0
export V373_YAZPHI=32000000
export V373_YAZRING=800000
export V373_OKRING=800000
export V373_TAG=$TAG
echo "KOSU: $TAG — 32M iz-ufku (bölge-66 zemin + 67+ keşfi) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "Bitti|bitti|KEYLOG|TAM İZ|OLAY" work/v393/log/$TAG.log | tail -8
