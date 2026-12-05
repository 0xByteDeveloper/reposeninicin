#!/bin/bash
# V412s3: SING DOĞAL BİTİŞ — tam bölge sayısı + kapanış.
# s2: #120M'de hâlâ süpürme (73+ faz sonrası). Bütçe 165M.
# CRCFETCH kapalı (cap sorunu yok) — YAZP + son_yazma sessizlik analiziyle
# bölge fazları + doğal bitiş anı + OLAY (SING'in File-corrupted kapısı).
cd /home/z/my-project
TAG=v412s3
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=165000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_YAZPLO=63000000
export V373_YAZPHI=165000000
export V373_YAZRING=400000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING doğal bitiş (bütçe 165M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "Bitti|OLAY" work/v393/log/$TAG.log | tail -3
