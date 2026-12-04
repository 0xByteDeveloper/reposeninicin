#!/bin/bash
# V404s: SING İŞ-LİSTESİ DÖKÜMÜ (Görev 3 — MOB bulgusunun SING genişletmesi)
# REGPATCH EBX:0x862a063d @#141,307,690 (Δk_sing — v403s doğrulanmış değeri)
# → SING verdict dispatch (#141,307,692-706) → iniş 0x042bb869 @~#141,307,707
# → MINIHOST sayfası eşlenmiş → el-sıkışma YAKALANIR → WLDUMP: [EDI+0..96]
# iş-listesi + yığın + kasa dökümü. MOB'daki [EDI+4]=0x106c4817 /
# [EDI+8]=0x106e4c96 deseninin SING karşılığı — farklı fonksiyonlar beklenir.
cd /home/z/my-project
TAG=v404s
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=141400000
export V373_KEYLOG=1
export V373_KLLO=141200000
export V373_KLHI=999999999
export V373_RRLO=141307500
export V373_RRHI=141308500
export V373_RRMAX=20000
export V373_EIPS=0x042bb869
export V373_EIPSLO=141200000
export V373_EIPSHI=999999999
export V373_EIPLOGMAX=5000
export V373_YAZRING=200000
export V373_OKRING=200000
export V373_RAWRING=1
export V373_REGPATCH=EBX:0x862a063d@141307690
export V373_MINIHOST=0x042bb869
export V373_MODREAD=1
export V373_SHIMLOG=1
export V404_WLDUMP=1
export V388_HOST=1
export V388_HOSTBUTCE=20000
export V388_SURE=4
export V388_SENARYOLAR=/home/z/my-project/scripts/v404_sing_senaryolar.json
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING iş-listesi dökümü (el-sıkışma + WLDUMP) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "WLDUMP|EL-SIKIŞMA|senaryo|crash|KOŞU-SONU" work/v379/log/$TAG.log | head -15
