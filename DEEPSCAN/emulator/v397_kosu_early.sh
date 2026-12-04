#!/bin/bash
# V397-2 (RUN B): 0x10aa erken-dizisi — #67-72M tablo okumaları
# bütçe 73M (erken diziyi kapsar), img kanalı YALNIZ tablo sayfası (0x10aa1000-2000),
# diğer tüm kanallar kapalı (hız + bellek). Deterministik yürütme aynıdır.
cd /home/z/my-project
TAG=v397e
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=73000000
export V373_KEYLOG=0
export V373_YAZRING=0
export V373_OKRING=0
export V373_IMGRING=2000000
export V373_IMGFILTLO=0x10aa1000
export V373_IMGFILTHI=0x10aa2000
export V373_HEAPRING=0
export V373_RINGEIP=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — 0x10aa tablo sayfası, bütçe 73M $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "bitti:|img-okuma" work/v379/log/$TAG.log | head -4
