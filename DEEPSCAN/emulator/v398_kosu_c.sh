#!/bin/bash
# V398-4a (RUN C): cmp-günlükçü koşusu — 0x10aa kapı-karar penceresi.
# NtRaiseHardError çağrısı #141.307.785 · crash #141.315.897 (v396a/v397t birebir).
# Kanal: V373_CMPLO/HI = #141.0M-#141.316M (k-zinciri + tablo-yürüyüşü sonu +
# çağrı öncesi karar bölgesi + poll-döngüsü) — cmp/test operandları + 8 yazmaç.
# Keylog #140M-145.5M (son-faz k-zinciri) · img filtresiz kapalı (hafif koşu).
# Gözlemci-kanallar yalnız — akış değişmez, determinizm korunur.
cd /home/z/my-project
TAG=v398c
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=145500000
export V373_KEYLOG=1
export V373_KLLO=140000000
export V373_KLHI=145500000
export V373_YAZRING=0
export V373_OKRING=0
export V373_IMGRING=0
export V373_HEAPRING=0
export V373_RINGEIP=0
export V373_TRACE_FROM=0
export V373_TRACEREG=0
export V373_CMPLO=141000000
export V373_CMPHI=141316000
export V373_TAG=$TAG
echo "KOŞU: $TAG — cmp-log $V373_CMPLO-$V373_CMPHI $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "cmp/test günlüğü|bitti:|KEYLOG|OLAY ÖZETİ|FETCH" work/v379/log/$TAG.log | head -8
