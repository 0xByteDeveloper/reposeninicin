#!/bin/bash
# V376 isim-KDF avı koşusu: $1 = TAG, $2 = bütçe (varsayılan 2.5M — erken loader fazı)
# NAMELOG: GetModuleHandle/LoadLibrary/GetProcAddress çağrı anında string dökümü
cd /home/z/my-project
TAG=${1:?TAG gerekli}
BUTCE=${2:-2500000}
mkdir -p work/v376/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v376
export V372_BUDGET=$BUTCE
export V376_NAMELOG=1
export V373_TAG=$TAG
echo "KOŞU: TAG=$TAG bütçe=$BUTCE"
python3 scripts/v373_diff.py > work/v376/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "V376-NAME|OLAY|imaj durumu|sonuç" work/v376/log/$TAG.log | head -20
