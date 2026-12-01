#!/bin/bash
# V376 KDF pencere koşusu: erken loader fazı + tam iz + imaj okuma kaydı
cd /home/z/my-project
TAG=${1:?TAG}
BUTCE=${2:-110000}
KLO=${3:-55000}
mkdir -p work/v376/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v376
export V372_BUDGET=$BUTCE
export V376_NAMELOG=1
export V376_KLO=$KLO
export V376_KHI=$BUTCE
export V373_TRACE_FROM=1
export V373_TAG=$TAG
echo "KOŞU: TAG=$TAG bütçe=$BUTCE KDF-oku=[$KLO,$BUTCE]"
python3 scripts/v373_diff.py > work/v376/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "V376|TAM İZ|OLAY ÖZETİ" work/v376/log/$TAG.log | head -12
