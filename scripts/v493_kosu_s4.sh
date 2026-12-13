#!/bin/bash
# V493-s4: SING (Singularity_final.dll) Δk_sing bypass + verdict eip izi
cd /home/z/my-project
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=141400000
export V373_REGPATCH=EBX:0x862a063d@141307690
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=141200000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=141200000
export V373_KLHI=141400000
export V373_TAG=v493s4
mkdir -p work/v393/log
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/v493s4.log 2>&1
echo "RC=$?" >> work/v393/log/v493s4.log
