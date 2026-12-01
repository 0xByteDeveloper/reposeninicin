#!/bin/bash
# V375 Test B: yol içerik duyarlılığı (aynı uzunluk, 1 bayt fark) + geniş KEYLOG
cd /home/z/my-project
TAG=mkey4
mkdir -p work/v375/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v375
export V372_BUDGET=128300000
export V373_KEYLOG=1
export V373_KLLO=120400000
export V373_KLHI=128200000
export V373_VADDLOG=1
export V373_VLLO=123000000
export V373_VLHI=123400000
export V373_EIPS=0x1060b356,0x1077055c,0x1076bc3e,0x105fddf4
export V373_EIPSLO=120000000
export V373_EIPSHI=128300000
export V373_EIPLOGMAX=20000
export V373_TAG=$TAG
export V370_PATH='C:\gane\metin2-mobware-v3.dll'
echo "KOŞU: $TAG (yol: aynı uzunluk, 1 bayt fark)"
python3 scripts/v373_diff.py > work/v375/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "OLAY ÖZETİ|bitti:|KEYLOG:|RDTSC:" work/v375/log/$TAG.log | head -6
