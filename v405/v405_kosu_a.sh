#!/bin/bash
# V405a: fn2 İZ (Görev 1) + fn1 521-ADRES SÜPÜRMESİ (Görev 4) — tek koşu.
# Doğal koşu → REGPATCH EBX:0x8a231d78@128066700 (v404b ile özdeş) →
# verdict geçer → el-sıkışma 0x042bb869 @~#128,096,464 → anlık-görüntü →
# 524 senaryo:
#   fn2-iz / fn2-eax-edi-iz   (trace=1, butce=120k) → TRACEDUMP
#   fn1-ctrl-eax0             (push_ret=1)          → temiz-kontrol
#   fn1-000..fn1-520 × 521    (EAX=envanter adresi) → NAMELOG+FN1DUMP
# ÖNGÖRÜ (Görev 4): her envanter adresinde LoadLibraryA arg0 tamponu =
# statik çözülen isim (dec[i]=((rol32(SEED,i%32)&0xFF)+i)^enc[i]).
cd /home/z/my-project
TAG=v405a
mkdir -p work/v381/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v381
export V372_BUDGET=140000000
export V373_KEYLOG=1
export V373_KLLO=128090000
export V373_KLHI=128100000
export V373_EIPS=0x042bb869,0x106c4817,0x106e4c96
export V373_EIPSLO=128000000
export V373_EIPSHI=999999999
export V373_EIPLOGMAX=5000
export V373_YAZRING=200000
export V373_OKRING=100000
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_MINIHOST=0x042bb869
export V373_MODREAD=1
export V373_SHIMLOG=1
export V373_RAWRING=1
export V376_NAMELOG=1
export V388_HOST=1
export V388_HOSTBUTCE=60000
export V388_SURE=10
export V388_SENARYOLAR=/home/z/my-project/scripts/v405_senaryolar.json
export V373_TAG=$TAG
echo "KOŞU: $TAG — fn2 iz + fn1 521 süpürme (524 senaryo) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v381/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -cE "minihost-donus" work/v381/log/$TAG.log
grep -E "EL-SIKIŞMA|SÜPÜRME TAMAM|TRACE yazildi|butce|sure" work/v381/log/$TAG.log | head -20
