#!/bin/bash
# V405b: fn2 İZLERİ (Görev 1) — TRACEDUMP hatası düzeltildikten sonra tekrar.
# (v405a'da fn2 senaryoları koştu ama iz-dökümü kapanış hatasıyla yazılamadı;
#  fn1 süpürmesi etkilenmedi. Bu koşu yalnızca 2 fn2 senaryosu — izli.)
cd /home/z/my-project
TAG=v405b
mkdir -p work/v382/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v382
export V372_BUDGET=128600000
export V373_KEYLOG=1
export V373_KLLO=128090000
export V373_KLHI=128100000
export V373_EIPS=0x042bb869,0x106c4817,0x106e4c96
export V373_EIPSLO=128000000
export V373_EIPSHI=999999999
export V373_EIPLOGMAX=2000
export V373_YAZRING=200000
export V373_OKRING=100000
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_MINIHOST=0x042bb869
export V373_MODREAD=1
export V373_SHIMLOG=1
export V376_NAMELOG=1
export V388_HOST=1
export V388_HOSTBUTCE=120000
export V388_SURE=15
export V388_SENARYOLAR=/home/z/my-project/scripts/v405_fn2_senaryolar.json
export V373_TAG=$TAG
echo "KOŞU: $TAG — fn2 izleri (TRACEDUMP düzeltmesi) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v382/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "EL-SIKIŞMA|TRACE|bitti:|SÜPÜRME" work/v382/log/$TAG.log | head -12
