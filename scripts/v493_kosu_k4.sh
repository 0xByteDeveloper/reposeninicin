#!/bin/bash
# V493-k4: MOB Δk OK-yolu yeniden-kanıtı + el-sıkışma kontrat izi
cd /home/z/my-project
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=128120000
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=128050000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=128050000
export V373_KLHI=128120000
export V373_TAG=v493k4
mkdir -p work/v393/log
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/v493k4.log 2>&1
echo "RC=$?" >> work/v393/log/v493k4.log
