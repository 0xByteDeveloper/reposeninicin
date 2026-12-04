#!/bin/bash
# V398-4b-2 (RUN Y): DAR-PENCERE ZF-force — çağrı öncesi + poll-döngüsü.
# v398z dersi: geniş ZFPF penceresi VM'i 12 zorlamada düşürdü (bayrak-yuvaları
# taşıyıcı akış) → bu koşu YALNIZ ZFLO (cmp/test atlama+ZF=1), ZFPF YOK,
# pencere #141.30-141.32M (test ebx,ebx @141.307.744 + poll cmp @0x1000029d).
# Amaç: (a) son cmp'ler çöp mü (akış değişmez mi)? (b) poll-döngüsü çıkarsa
# post-fail süreklilik ne? Bütçe 160M.
cd /home/z/my-project
TAG=v398y
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=160000000
export V373_KEYLOG=1
export V373_KLLO=141000000
export V373_KLHI=160000000
export V373_YAZRING=0
export V373_OKRING=0
export V373_IMGRING=2000000
export V373_IMGFILTLO=0x10097000
export V373_IMGFILTHI=0x10505000
export V373_HEAPRING=0
export V373_RINGEIP=0
export V373_TRACE_FROM=0
export V373_TRACEREG=0
export V373_ZFLO=141300000
export V373_ZFHI=141320000
export V373_ZFPF=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — dar ZFLO $V373_ZFLO-$V373_ZFHI $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "V373-ZF|Bitti:|OLAY|FETCH|img-okuma" work/v379/log/$TAG.log | head -12
