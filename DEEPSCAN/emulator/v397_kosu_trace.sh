#!/bin/bash
# V397-1 (RUN A): TRACE-pencereli koşu — mesaj-fazı tam iz (yazmaçlı, Y188)
# v396a'nın birebir eşleniği + TAM İZ; img kanalı DAR filtreli (yalnız şablon
# sayfası — ct okuma anları için), heap-ring/oku-pencere KAPALI (v396a'dan
# biliniyor — süre tasarrufu):
#   V373_TRACE_FROM=135400000 → mesaj-fazı öncesi (ilk yazma #135.500.250)
#   V373_TRACE_MAX=1050000    → ~1M satır ≈ 30 T-çevrimi (33.934 talimat/çevrim)
#   V373_TRACEREG=1           → satır: insn eip eax ebx ecx edx esi edi esp ebp
cd /home/z/my-project
TAG=v397t
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=145500000
export V373_KEYLOG=1
export V373_KLLO=135000000
export V373_KLHI=145500000
export V373_YAZRING=0
export V373_OKRING=0
export V373_IMGRING=12000000
export V373_IMGFILTLO=0x10ae1000
export V373_IMGFILTHI=0x10ae2000
export V373_YAZPLO=135500000
export V373_YAZPHI=136250000
export V373_HEAPRING=0
export V373_RINGEIP=0
export V373_TRACE_FROM=135400000
export V373_TRACE_MAX=1050000
export V373_TRACEREG=1
export V373_TAG=$TAG
echo "KOŞU: $TAG — TRACE $V373_TRACE_FROM/$V373_TRACE_MAX TRACEREG=1 img-filtre şablon $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "TAM İZ|bitti:|KEYLOG|img-okuma|OLAY ÖZETİ" work/v379/log/$TAG.log | head -8
