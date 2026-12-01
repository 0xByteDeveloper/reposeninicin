#!/bin/bash
# V378c: MODREAD + SHIMLOG — import çözümleme mekaniğinin TAM koşu gözlemi.
# Soru: 521 isimlik tablo ne zaman çözümleniyor?
#   - orta fazda toplu çözümleme → mod_reads'ta yüzlerce ihracat-yürüyüşü + shim_yaz dolu
#   - tembel/çagrı-başına → ~10 yürüyüş (yalnız çağrılan API'ler)
cd /home/z/my-project
TAG=v378c
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V373_MODREAD=1
export V373_SHIMLOG=1
export V373_EIPS=0x1077055c
export V373_EIPSLO=128000000
export V373_EIPSHI=128200000
export V373_EIPLOGMAX=30000
export V373_TAG=$TAG
echo "KOŞU: $TAG — MODREAD+SHIMLOG tam koşu (bütçe 128.2M)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "MODREAD|SHIMLOG|OLAY ÖZETİ|bitti:|crash" work/v378/log/$TAG.log | head -8
