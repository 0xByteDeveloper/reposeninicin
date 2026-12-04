#!/bin/bash
# V402b: SING VERDICT AVI — cmp-DIŞI desen için tam yazmaçlı talimat izi (REGRING).
# Bilinen (v401b): SING fail'i NtRaiseHardError(0x50000018) @#141,307,785;
# geri-sayım 5..0 @#141,307,749-774 (yazıcı 0x1070ddb4); EBX o pencerede çizik;
# cmp-günlüğünde verdict YOK (aile-C formülü 0 aday → cmp-DIŞI desen).
# KANALLAR:
#   REGRING [141.10M, 141.33M] — penceredeki TÜM talimatlar 8 yazmaçla (YENİ kanal)
#   RINGEIP=1 — olay anında son 120K talimat disasm'li (NtRaiseHardError dökümü)
#   keylog [141.0M,141.33M] + cmp [140.8M,141.31M] + EIPS 0x1070ddb4
#   img2 halkası filtresiz 400K + yığın okuma/yazma halkaları
# Akış v401b ile birebir aynı olmalı (yalnız izleme kanalları — determinizm).
cd /home/z/my-project
TAG=v402b
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=141400000
export V373_RRLO=141100000
export V373_RRHI=141330000
export V373_RRMAX=400000
export V373_KEYLOG=1
export V373_KLLO=141000000
export V373_KLHI=141330000
export V373_CMPLO=140800000
export V373_CMPHI=141310000
export V373_EIPS=0x1070ddb4
export V373_EIPSLO=141000000
export V373_EIPSHI=141400000
export V373_EIPLOGMAX=60000
export V373_RINGEIP=1
export V373_YAZRING=200000
export V373_OKRING=200000
export V373_IMGRING=0
export V373_IMGRING2=400000
export V373_IMGFILT2LO=0x10000000
export V373_IMGFILT2HI=0x10bf9000
export V373_IMGDUMPFULL=
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING verdict avı (REGRING + ring + keylog + cmp) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "REGRING|EIPS:|KEYLOG|OLAY|KOŞU-SONU|crash|bitti:" work/v379/log/$TAG.log | head -14
