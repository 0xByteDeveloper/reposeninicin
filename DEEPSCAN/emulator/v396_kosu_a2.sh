#!/bin/bash
# V396-1+4: SING koşusu — .UzA1 okuma kanalı + mesaj-yazım penceresi + heap-ring
# v395a'nın birebir eşleniği + üç yeni kanal:
#   V373_OKPLO/HI       → .UzA1 (0x10505000-0x10506000) okumaları EIP'li (V396-1)
#   V373_YAZPLO/HI      → #135.5M-136.25M TÜM yazmalar ('File corrupted' üretim anı, V396-4)
#   V373_HEAPRING       → imaj+yığın dışı yazmalar koşu-boyu (V396-4)
#   IMGFILTLO 0x10505000 → img-ring .UzA1'i de kapsar (6 okuma)
cd /home/z/my-project
TAG=v396a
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
export V373_IMGFILTLO=0x10505000
export V373_IMGFILTHI=0x10bf7000
export V373_YAZPLO=135500000
export V373_YAZPHI=136250000
export V373_HEAPRING=2000000
export V373_OKPLO=0x10505000
export V373_OKPHI=0x10506000
export V373_RINGEIP=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — .UzA1 oku-kanal + yaz-pencere(135.5-136.25M) + heap-ring $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "V396|KEYLOG|KOŞU-SONU|OLAY ÖZETİ|Bitti|crash" work/v379/log/$TAG.log | head -14
