#!/bin/bash
# V416s1: SING MEMPATCH SERTİFİKASI-1 — adım-812 baytı 0x1070ec23: 0x78→0x22.
# Motor öngörüsü: k = 0x5efc25fa (Δ=0xdfd4e406), ilk EBX farkı adım 813.
# Yama @141,307,000 (CRC-boşluğu sonrası, adım 795 öncesi) → yalnız adım 812+
# okur. KEYLOG [141.306M, 141.4M] yürüyüş kuyruğu + hüküm.
cd /home/z/my-project
TAG=v416s1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=141400000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_MEMPATCH=0x1070ec23:0x22@141307000
export V373_KEYLOG=1
export V373_KLLO=141306000
export V373_KLHI=141400000
export V373_EIPS=0x10ba124a,0x10ba1264
export V373_EIPSLO=141306000
export V373_EIPSHI=141400000
export V373_EIPLOGMAX=5000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING MEMPATCH-1 (adım-812 baytı) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "MEMPATCH uygulandi|OLAY|Bitti|bitti|KEYLOG" work/v393/log/$TAG.log | tail -5
