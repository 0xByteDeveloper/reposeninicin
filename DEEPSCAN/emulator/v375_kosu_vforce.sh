#!/bin/bash
# V375 VFORCE koşusu: $1 = TAG, $2 = mod (a/b), $3 = bütçe (ops)
cd /home/z/my-project
TAG=${1:?TAG}
MOD=${2:?a/b}
BUT=${3:-200000000}
mkdir -p work/v375/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v375
export V372_BUDGET=$BUT
export V373_EIPS=0x1060b356,0x1077055c
export V373_EIPSLO=120000000
export V373_EIPSHI=250000000
export V373_EIPLOGMAX=20000
export V373_IATLOG=1
export V373_VFORCE=$MOD
export V373_TAG=$TAG
echo "KOŞU: $TAG VFORCE-$MOD bütçe=$BUT"
python3 scripts/v373_diff.py > work/v375/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "VFORCE|OLAY ÖZETİ|bitti:|OEP ADAY|DEŞİFRE|bölüm yazma|BÖLÜM YAZMA" work/v375/log/$TAG.log | head -12
