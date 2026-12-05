#!/bin/bash
# V414s3: SING KAPI-ÖNCESİ KARAR PENCERESİ (Görev 4 — NtRaiseHardError'ı
# besleyen yuva zinciri). v412s3: NtRaiseHardError(0x50000018) @#141,307,785,
# metin "File corrupted!..."; crash #142,988,310 (bu koşuda bütçe kapar).
# TRACEREG 215k @#141.1M (kapı dahil) + KEYLOG [141.0M,141.4M] + YAZP.
# MOB M2/M3 aynası: motor → hüküm zinciri → kapı yapısının SING diyalekti.
cd /home/z/my-project
TAG=v414s3
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=141400000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACE_FROM=141100000
export V373_TRACEREG=1
export V373_TRACE_MAX=215000
export V373_KEYLOG=1
export V373_KLLO=141000000
export V373_KLHI=141400000
export V373_YAZPLO=141000000
export V373_YAZPHI=141400000
export V373_YAZRING=400000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING kapı-öncesi iz $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|Bitti|KEYLOG|TAM İZ" work/v393/log/$TAG.log | tail -6
