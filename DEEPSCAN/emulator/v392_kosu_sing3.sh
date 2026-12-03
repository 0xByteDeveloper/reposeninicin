#!/bin/bash
# V392-c: SING DOĞAL AKIŞ — pivotsuz/yamasız, 140.6M sonrası ilk gözlem
cd /home/z/my-project
TAG=v392c
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=145500000
export V376_NAMELOG=1
export V373_KEYLOG=1
export V373_KLLO=141000000
export V373_KLHI=145500000
export V373_EIPS=0x1022c354,0x1042f146,0x1042f160,0x101b646b,0x101b80ca,0x101bc452
export V373_EIPSLO=140000000
export V373_EIPSHI=145500000
export V373_EIPSLOGMAX=40000
export V376_KLO=140000000
export V376_KHI=145500000
export V373_YAZRING=150000
export V373_OKRING=150000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING doğal akış (pivotsuz) bütçe 145.5M $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "PATCH|PIVOT|MAGIC_RET|crash|KOŞU-SONU|Bitti|NAME]" work/v379/log/$TAG.log | head -14
