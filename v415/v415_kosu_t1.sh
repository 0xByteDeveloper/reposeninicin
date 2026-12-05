#!/bin/bash
# V415t1: GEÇİŞ MAKİNESİ MİKROSKOPİK TAM İZ (Görev 2 — yürüyüş-sonrası parametre
# üretim makinesi + VM yuva değerleri + tam yazmaç izi).
# Bütçe 1M: init yürüyüşü + geçiş yürüyüşleri #67k/#469k/#537k/#861k + makineler.
cd /home/z/my-project
TAG=v415t1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=1000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=1
export V373_TRACE_MAX=1100000
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=1000000
export V373_YAZPLO=0
export V373_YAZPHI=1000000
export V373_YAZRING=400000
export V373_OKRING=400000
export V373_TAG=$TAG
echo "KOSU: $TAG — mikroskopik tam iz (1M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "Bitti|bitti|KEYLOG" work/v393/log/$TAG.log | tail -3
