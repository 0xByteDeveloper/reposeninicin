#!/bin/bash
# V375 mkey9: BULUNAN GERÇEK DİZİN — C:\mobware_mt2\ (UNPACKED DLL'den)
cd /home/z/my-project
TAG=mkey9
mkdir -p work/v375/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v375
export V372_BUDGET=128300000
export V373_KEYLOG=1
export V373_KLLO=120400000
export V373_KLHI=128300000
export V373_EIPS=0x1060b356,0x1077055c,0x1076bc3e,0x105fddf4
export V373_EIPSLO=120000000
export V373_EIPSHI=128300000
export V373_EIPLOGMAX=20000
export V373_IATLOG=1
export V373_TAG=$TAG
export V370_PATH='C:\mobware_mt2\metin2-mobware-v3.dll'
echo "KOŞU: $TAG (GERÇEK DİZİN: C:\mobware_mt2\ — uzunluk 36)"
python3 scripts/v373_diff.py > work/v375/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "OLAY ÖZETİ|bitti:|KEYLOG:|OEP|DEŞİFRE|bölüm" work/v375/log/$TAG.log | head -10
