#!/bin/bash
# V396 zaman-ölçüm: kurulum + döküm taban süresi (küçük bütçeyle)
cd /home/z/my-project
TAG=v396t
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=30000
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
T0=$(date +%s)
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
T1=$(date +%s)
echo "TOPLAM kurulum+döküm tabanı: $((T1-T0)) sn (bütçe 30K — emulator ihmal edilebilir)"
grep -E "bitti|V396" work/v379/log/$TAG.log | head -5
