#!/bin/bash
# V383: v378h — post-handshake TAM İZ: #128,121,900'dan 60k talimat (koşu sonu dahil).
# Amaç: motor-gerçek EIP zinciri sapma analizi (C(-106) yöntemiyle aynı).
cd /home/z/my-project
TAG=v378h
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V373_SNAPFROM=999000000
export V373_TRACE_FROM=128121900
export V373_TRACE_MAX=60000
export V373_TAG=$TAG
echo "KOŞU: $TAG — TAM İZ #128,121,900+ 60k talimat"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "TAM İZ|OLAY ÖZETİ|bitti:|crash" work/v378/log/$TAG.log | head -5
