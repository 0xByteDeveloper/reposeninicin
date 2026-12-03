#!/bin/bash
# V392-b: SING canlı koşusu — ÖNALAN (sandbox arka plan süreçlerini öldürüyor)
cd /home/z/my-project
TAG=v392b
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=141700000
export V376_NAMELOG=1
export V373_PATCH=0x1042f14d:0x621019f2@140615000
export V373_KEYLOG=1
export V373_KLLO=140550000
export V373_KLHI=141700000
export V373_EIPS=0x1022c354,0x1042f146,0x1042f160,0x1038b798,0x1026e5ae,0x1026e5ee,0x10232fe6,0x101b646b
export V373_EIPSLO=140400000
export V373_EIPSHI=141700000
export V373_EIPSLOGMAX=40000
export V376_KLO=140700000
export V376_KHI=141700000
export V373_YAZRING=150000
export V373_OKRING=150000
export V376_PIVOT_EIP=0x1022c354
export V376_PIVOT_AT=140600000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING PATCH + geçiş-sonrası (bütçe 141.7M) $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "PATCH|PIVOT|MAGIC_RET|crash|KOŞU-SONU|Bitti" work/v379/log/$TAG.log | head -12
