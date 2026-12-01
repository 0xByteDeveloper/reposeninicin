#!/bin/bash
# V375 unicorn-2.0.1 diferansiyeli: emülatör-hatası hipotezi testi (mu201)
cd /home/z/my-project
TAG=mu201
mkdir -p work/v375/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v375
export V372_BUDGET=128300000
export V373_EIPS=0x1060b356,0x1077055c
export V373_EIPSLO=120000000
export V373_EIPSHI=128300000
export V373_EIPLOGMAX=20000
export V373_TAG=$TAG
echo "KOŞU: $TAG (unicorn 2.0.1 — emülatör diferansiyeli)"
python3 scripts/v373_diff.py > work/v375/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "OLAY ÖZETİ|bitti:" work/v375/log/$TAG.log | head -3
