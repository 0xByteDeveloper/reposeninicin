#!/bin/bash
# V383: v378g — İKİ anlı İMGDUMP: C(-106) başı + post-handshake sapma noktası
# (#128,122,180 — retard1 runtime yazmalarının ARDINDAKİ imaj; motor 2. dökümle sürer).
cd /home/z/my-project
TAG=v378g
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128130000
export V373_SNAPFROM=999000000
export V373_IMGDUMP=123229730,128122180
export V373_TAG=$TAG
echo "KOŞU: $TAG — İMGDUMP @#123,229,730 + #128,122,180 (bütçe 128.13M)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "IMGDUMP|bitti:|crash" work/v378/log/$TAG.log | head -6
