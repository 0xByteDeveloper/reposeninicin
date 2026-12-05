#!/bin/bash
# V406s: SING FN1-EŞDEĞERİ (0x10b45994) CANLI SÜPÜRMESİ (Görev 2).
# REGPATCH Δk_sing=0x862a063d → verdict → el-sıkışma @~#141,307,707 →
# 1173 senaryo: ctrl + SING envanteri (uz>=5, 1172 yuva) × fn1-eş çağrısı.
# ÖNGÖRÜ: LoadLibraryA arg0 = statik çözülen isim + NUL (MOB 521/521 gibi).
cd /home/z/my-project
TAG=v406s
mkdir -p work/v384/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v384
export V372_BUDGET=141600000
export V373_KEYLOG=1
export V373_KLLO=141200000
export V373_KLHI=141310000
export V373_EIPS=0x042bb869
export V373_EIPSLO=141200000
export V373_EIPSHI=999999999
export V373_EIPLOGMAX=2000
export V373_YAZRING=200000
export V373_OKRING=100000
export V373_REGPATCH=EBX:0x862a063d@141307690
export V373_MINIHOST=0x042bb869
export V373_SHIMLOG=1
export V376_NAMELOG=1
export V388_HOST=1
export V388_HOSTBUTCE=25000
export V388_SURE=8
export V388_SENARYOLAR=/home/z/my-project/scripts/v406_sing_senaryolar.json
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING fn1-eş süpürmesi (1173 senaryo) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v384/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "EL-SIKIŞMA|SÜPÜRME TAMAM" work/v384/log/$TAG.log | head -4
grep -cE "minihost-donus" work/v384/log/$TAG.log
