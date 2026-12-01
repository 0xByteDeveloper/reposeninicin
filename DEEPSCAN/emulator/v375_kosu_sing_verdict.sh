#!/bin/bash
# V375 SING verdict durumu yakalama (sver1)
cd /home/z/my-project
TAG=sver1
mkdir -p work/v375/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v375
export V372_BUDGET=141500000
export V373_EIPS=0x10577cbf,0x10aea5a2,0x10aea551,0x10aea58e
export V373_EIPSLO=139000000
export V373_EIPSHI=141500000
export V373_EIPLOGMAX=30000
export V373_TAG=$TAG
echo "KOŞU: $TAG (SING verdict yakalama)"
python3 scripts/v373_diff.py > work/v375/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "OLAY ÖZETİ|bitti:" work/v375/log/$TAG.log | head -3
