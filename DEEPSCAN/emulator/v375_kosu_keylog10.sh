#!/bin/bash
# V375 mkey10: WOW64=0 düzeltmesi (32-bit Win7 gerçeği) + varsayılan yol
cd /home/z/my-project
TAG=mkey10
mkdir -p work/v375/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v375
export V372_BUDGET=128300000
export V373_KEYLOG=1
export V373_KLLO=120400000
export V373_KLHI=128300000
export V373_EIPS=0x1060b356,0x1077055c,0x1076bc3e,0x105fddf4
export V373_EIPSLO=120000000
export V373_EIPSHI=128300000
export V373_EIPLOGMAX=20000
export V373_TAG=$TAG
export V370_NOWOW64=1
echo "KOŞU: $TAG (WOW64=FALSE — 32-bit Win7 gerçeği, varsayılan yol)"
python3 scripts/v373_diff.py > work/v375/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "OLAY ÖZETİ|bitti:|KEYLOG:|OEP ADAY|DEŞİFRE" work/v375/log/$TAG.log | head -8
