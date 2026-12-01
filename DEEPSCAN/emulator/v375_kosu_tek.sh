#!/bin/bash
# V375 tek-koşu başlatıcı: $1 = TAG, $2 = TSC çarpanı (opsiyonel)
cd /home/z/my-project
TAG=${1:?TAG gerekli}
TSC=${2:-}
mkdir -p work/v375/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v375
export V372_BUDGET=128300000
export V373_VADDLOG=1
export V373_VLLO=123000000
export V373_VLHI=128300000
export V373_EIPLOG=0x106141e0
export V373_IATLOG=1
[ -n "$TSC" ] && export V370_TSC=$TSC
export V373_TAG=$TAG
echo "KOŞU: TAG=$TAG TSC=${TSC:-varsayılan(×4)}"
python3 scripts/v373_diff.py > work/v375/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "OLAY ÖZETİ|bitti:|DllMain dönüşü" work/v375/log/$TAG.log | head -5
