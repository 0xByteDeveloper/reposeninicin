#!/bin/bash
# V375 SING VFORCE-G: verdict'te k_required=0x1031f8e7 zorla (svfa)
cd /home/z/my-project
TAG=svfa
mkdir -p work/v375/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v375
export V372_BUDGET=160000000
export V373_EIPS=0x10577cbf,0x10aea5a2,0x10aea551
export V373_EIPSLO=139000000
export V373_EIPSHI=170000000
export V373_EIPLOGMAX=30000
export V373_IATLOG=1
export V373_VFORCE=g
export V373_VKEY=0x1031f8e7
export V373_VADDR=0x10aea551
export V373_VESI=0x1070ebfb
export V373_TAG=$TAG
echo "KOŞU: $TAG (SING cerrahi anahtar 0x1031f8e7)"
python3 scripts/v373_diff.py > work/v375/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "VFORCE|OLAY ÖZETİ|bitti:|OEP ADAY|BÖLÜM YAZMA" work/v375/log/$TAG.log | head -8
