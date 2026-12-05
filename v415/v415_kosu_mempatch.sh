#!/bin/bash
# V415mX: MEMPATCH ÇAPRAZ-DOĞRULAMA — replay motorunun k öngörüsünü emülatörle kanıtla.
# Kullanım: v415_kosu_mempatch.sh TAG ADDR XORVAL
# Örn: v415_kosu_mempatch.sh v415m1 0x10615b67 0x9e
TAG=$1
ADDR=$2
XORVAL=$3
cd /home/z/my-project
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=128100000
export V373_MINIHOST=0x042bb869
export V373_MEMPATCH=${ADDR}:${XORVAL}@128050000
export V373_KEYLOG=1
export V373_KLLO=128050000
export V373_KLHI=128100000
export V373_TRACEREG=1
export V373_TRACE_FROM=128096400
export V373_TRACE_MAX=80
export V373_TAG=$TAG
echo "KOSU: $TAG MEMPATCH [${ADDR}]^=${XORVAL} @128050000 $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "MEMPATCH uygulandi|OLAY|Bitti|bitti" work/v393/log/$TAG.log | tail -4
