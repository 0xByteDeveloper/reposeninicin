#!/bin/bash
# V442-SMOKE: kurtarılan emülatörün duman testi (bütçe 300k — iz yok).
# Amaç: import zinciri + DLL yükleme + IAT + EP + 300k talimat koşusu.
cd /home/z/my-project
TAG=v446smoke
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=300000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=1000000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=300000
export V373_YAZPLO=0
export V373_YAZPHI=300000
export V373_YAZRING=100000
export V373_OKRING=100000
export V373_TAG=$TAG
echo "SMOKE: $TAG $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "motor=|EP:|Bitti:|Son EIP" work/v393/log/$TAG.log
