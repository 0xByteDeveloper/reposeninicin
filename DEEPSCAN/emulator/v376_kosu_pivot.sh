#!/bin/bash
# V376 PIVOT koşusu: $1=TAG $2=DLL(mob|sing) $3=PIVOT_EIP $4=PIVOT_AT $5=BUTCE
cd /home/z/my-project
TAG=${1:?TAG}; HANGI=${2:?mob|sing}; PEIP=${3:?}; PAT=${4:?}; BUTCE=${5:-145000000}
mkdir -p work/v376/log
if [ "$HANGI" = "mob" ]; then
  export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
  export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
else
  export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
  export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
fi
export V373_OUTDIR=/home/z/my-project/work/v376
export V372_BUDGET=$BUTCE
export V376_PIVOT_EIP=$PEIP
export V376_PIVOT_AT=$PAT
export V376_KLO=$PAT
export V376_KHI=$((BUTCE))
export V373_TAG=$TAG
echo "KOŞU: TAG=$TAG DLL=$HANGI PIVOT 0x$PEIP @#$PAT bütçe=$BUTCE"
python3 scripts/v373_diff.py > work/v376/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "V376|PIVOT|OLAY ÖZETİ|crash" work/v376/log/$TAG.log | head -15
