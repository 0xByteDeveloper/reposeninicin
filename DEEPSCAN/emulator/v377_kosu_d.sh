#!/bin/bash
# V377d: MOB ana-init savrulma anı — tam iz + imaj okumaları (son 600k talimat)
# mpiv2: CRT init #132.095M'de sağlıklı, yürüyüş #132.495M'den önce başlamış
cd /home/z/my-project
TAG=v377d
mkdir -p work/v377/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v377
export V372_BUDGET=132700000
export V376_PIVOT_EIP=0x10009cb0
export V376_PIVOT_AT=128099000
export V373_TRACE_FROM=132100000
export V376_KLO=132000000
export V376_KHI=132700000
export V373_EIPS=0x101717cd,0x10171810,0x10171815
export V373_EIPSLO=128099000
export V373_EIPSHI=132700000
export V373_EIPLOGMAX=5000
export V373_TAG=$TAG
echo "KOŞU: $TAG — MOB ana-init kuyruk izi (trace #132.1M+)"
python3 scripts/v373_diff.py > work/v377/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "PIVOT|TAM İZ|KDF|EIPS:" work/v377/log/$TAG.log | head -5
wc -l work/v377/${TAG}_tamiz.txt 2>/dev/null
