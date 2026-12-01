#!/bin/bash
# V377c: SING uygulama-check derinleştirme — hash init/final + karşılaştırma sabiti
# Pivot 0x1022c354 @#140,6M (spiv1 tekrarı + EIPS hash gövdesi + CMPLOG)
cd /home/z/my-project
TAG=v377c
mkdir -p work/v377/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v377
export V372_BUDGET=140750000
export V376_PIVOT_EIP=0x1022c354
export V376_PIVOT_AT=140600000
export V376_KLO=140600000
export V376_KHI=140750000
export V373_EIPS=0x1042f146,0x1042f160,0x1038b798,0x1026e5ae,0x1026e5ee,0x10232fe6
export V373_EIPSLO=140600000
export V373_EIPSHI=140750000
export V373_EIPLOGMAX=20000
export V373_CMPLO=140600000
export V373_CMPHI=140750000
export V373_KEYLOG=1
export V373_KLLO=140600000
export V373_KLHI=140750000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING app-check derin iz (pivot + EIPS hash + CMPLOG)"
python3 scripts/v373_diff.py > work/v377/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "PIVOT|EIPS:|cmp/test|KEYLOG|OLAY" work/v377/log/$TAG.log | head -8
