#!/bin/bash
# V395-2: SING 0x10aa fazının img-ring'li yeniden koşusu
# v392c'nin birebir eşleniği + V373_IMGRING (kayıt-düzeyi imaj-okuma DEĞERLERİ,
# .UzA2 bölge filtreli) → 127-geçiş fazının okuduğu değerlerin yakalanması
cd /home/z/my-project
TAG=v395a
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=145500000
export V373_KEYLOG=1
export V373_KLLO=141000000
export V373_KLHI=145500000
export V373_YAZRING=150000
export V373_OKRING=150000
export V373_IMGRING=12000000
export V373_IMGFILTLO=0x10506000
export V373_IMGFILTHI=0x10bf7000
export V373_TAG=$TAG
echo "KOŞU: $TAG — img-ring (UzA2 filtreli 12M) bütçe 145.5M $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "imaj-okuma dökümü|KEYLOG|KOŞU-SONU|img_yaz|Bitti|crash" work/v379/log/$TAG.log | head -10
