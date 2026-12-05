#!/bin/bash
# V406a: GMHA/GPA CANLI SÜPÜRME (Görev 1) + KAYIT-OKUYUCU AVI (Görev 3).
# 622 senaryo: 3 kontrol + GMHA×521 + GPA×53 (sahte-çerçeve) + 45 OK-yol adayı.
# OKP penceresi [0x106e4c60,0x106e4ca0): fn2 görev-kaydı bölgesi — tüm koşu
# boyunca VERİ okumaları (insn+adres+değer+EIP) toplanır → kaydı kim okuyor?
cd /home/z/my-project
TAG=v406a
mkdir -p work/v383/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v383
export V372_BUDGET=140000000
export V373_KEYLOG=1
export V373_KLLO=128090000
export V373_KLHI=128100000
export V373_EIPS=0x042bb869
export V373_EIPSLO=128000000
export V373_EIPSHI=999999999
export V373_EIPLOGMAX=2000
export V373_YAZRING=200000
export V373_OKRING=100000
export V373_OKPLO=106e4c60
export V373_OKPHI=106e4ca0
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_MINIHOST=0x042bb869
export V373_MODREAD=1
export V373_SHIMLOG=1
export V376_NAMELOG=1
export V388_HOST=1
export V388_HOSTBUTCE=60000
export V388_SURE=10
export V388_SENARYOLAR=/home/z/my-project/scripts/v406_senaryolar.json
export V373_TAG=$TAG
echo "KOŞU: $TAG — GMHA/GPA süpürme + kayıt-avı (622 senaryo) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v383/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "EL-SIKIŞMA|SÜPÜRME TAMAM|OKU-PENCERE" work/v383/log/$TAG.log | head -6
grep -cE "minihost-donus" work/v383/log/$TAG.log
