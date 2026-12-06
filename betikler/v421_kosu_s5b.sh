#!/bin/bash
# V421-5b: SING POST-KAPI TAM İZ — v421s5 ders: olay-kancası izi OLAY ANINDA
# kapatıyordu (NtRaiseHardError @#141.307.785). TRACE_FROM'u kapı-sonrasına
# al → iz çökeye (#142.988.310) dek kesintisiz. Ön-kapı penceresi zaten
# v421s5'te (7.785 satır) + v414s3'te (215k) mevcut.
cd /home/z/my-project
TAG=v421s5b
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=143100000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=141308000
export V373_TRACE_MAX=1700000
export V373_KEYLOG=1
export V373_KLLO=141308000
export V373_KLHI=143100000
export V373_YAZPLO=141308000
export V373_YAZPHI=143100000
export V373_YAZRING=600000
export V373_OKRING=600000
export V373_TAG=$TAG
echo "KOSU: $TAG — SING post-kapı tam iz $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "TAM İZ|OLAY|crash|Bitti" work/v393/log/$TAG.log | tail -6
