#!/bin/bash
# V383: v378f — İMGDUMP koşusu: C(-106) IV anı (#123,229,730) retard0+1 tam dökümü
# + RETARD-OKU (imaj okuma değerleri — C(-106) boyunca). Bütçe 123.27M (C(-106) sonu + marj).
cd /home/z/my-project
TAG=v378f
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=123270000
export V373_SNAPFROM=999000000
export V373_RETARDLOG=1
export V373_IMGDUMP=123229730
export V373_TAG=$TAG
echo "KOŞU: $TAG — İMGDUMP @#123,229,730 + RETARD-OKU (bütçe 123.27M)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "IMGDUMP|RETARD-OKU|bitti:|crash" work/v378/log/$TAG.log | head -5
