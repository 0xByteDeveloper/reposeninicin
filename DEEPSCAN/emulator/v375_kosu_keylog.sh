#!/bin/bash
# V375 KEYLOG koşusu: verdict anahtar zincirinin tam kaydı
# mkey1 — mobware, EBX değişimleri [123.2M, 128.15M] + rdtsc siteleri + verdict/FINAL EIPS
cd /home/z/my-project
TAG=mkey1
mkdir -p work/v375/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v375
export V372_BUDGET=128300000
export V373_KEYLOG=1
export V373_KLLO=123200000
export V373_KLHI=128200000
export V373_EIPS=0x1060b356,0x1077055c,0x1076bc3e,0x106df3c6,0x105fddf4,0x10bca98a
export V373_EIPSLO=123000000
export V373_EIPSHI=128300000
export V373_EIPLOGMAX=20000
export V373_TAG=$TAG
echo "KOŞU: $TAG (KEYLOG) başlıyor..."
python3 scripts/v373_diff.py > work/v375/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "OLAY ÖZETİ|bitti:|KEYLOG:|RDTSC:|DllMain dönüşü" work/v375/log/$TAG.log | head -8
