#!/bin/bash
# V375 tam-zincir koşuları: mtam4 (TSC×4 referans) + mtam5 (TSC×5 diferansiyel)
cd /home/z/my-project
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

V373_TAG=mtam4 python3 scripts/v373_diff.py > work/v375/log/mtam4.log 2>&1 &
P1=$!
V373_TAG=mtam5 V370_TSC=5 python3 scripts/v373_diff.py > work/v375/log/mtam5.log 2>&1 &
P2=$!
echo "mtam4 PID=$P1, mtam5 PID=$P2 — bekleniyor..."
wait $P1; echo "mtam4 bitti ($?)"
wait $P2; echo "mtam5 bitti ($?)"
echo "=== ÖZETLER ==="
tail -4 work/v375/log/mtam4.log
tail -4 work/v375/log/mtam5.log
