#!/bin/bash
# V383: v378j — KURULUM TAM İZ: #123,200,025'ten 40k talimat (kurulum + C(-106) başı).
cd /home/z/my-project
TAG=v378j
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=123240000
export V373_SNAPFROM=999000000
export V373_TRACE_FROM=123200025
export V373_TRACE_MAX=40000
export V373_TAG=$TAG
echo "KOŞU: $TAG — KURULUM TAM İZ #123,200,025+ 40k"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "TAM İZ|bitti:" work/v378/log/$TAG.log | head -4
