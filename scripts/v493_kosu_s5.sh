#!/bin/bash
# V493-s5: Singularity.vmp.dll (9.66MB varyant) dogal verdict tespiti + iz
cd /home/z/my-project
export V372_DLL=/home/z/my-project/work/binaries/Singularity.vmp.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity.vmp.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=150000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=140000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=140000000
export V373_KLHI=150000000
export V373_TAG=v493s5
mkdir -p work/v393/log
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/v493s5.log 2>&1
echo "RC=$?" >> work/v393/log/v493s5.log
