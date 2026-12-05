#!/bin/bash
# V407s: SING GMHA/GPA EŞDEĞERLERİNİN CANLI SÜPÜRMESİ (Görev 2).
# 1,313 senaryo: 3 kontrol + GMHA-eş×1,172 (0x10b920b6 — v407_2a düzeltmesi)
# + GPA-eş×118 (0x1058ed5a, sahte-çerçeve) + fn1-eş×20 sağlama.
# ÖNGÖRÜ: Ö6 GMHA-eş 1,172/1,172 · Ö7 GPA-eş 118/118 · Ö8 fn1-eş 20/20.
# SING el-sıkışması: REGPATCH Δk_sing @#141,307,690 → handshake ~#141,307,707.
cd /home/z/my-project
TAG=v407s
mkdir -p work/v386/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v386
export V372_BUDGET=141600000
export V373_REGPATCH=EBX:0x862a063d@141307690
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_YAZRING=200000
export V373_OKRING=100000
export V376_NAMELOG=1
export V388_HOST=1
export V388_HOSTBUTCE=25000
export V388_SURE=8
export V388_ISIMENV=/home/z/my-project/download/sing_isim_envanteri.json
export V388_SENARYOLAR=/home/z/my-project/scripts/v407_sing_senaryolar.json
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING GMHA/GPA-eş süpürmesi (1,313 senaryo) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v386/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "EL-SIKIŞMA|SÜPÜRME TAMAM" work/v386/log/$TAG.log | head -4
grep -cE "minihost-donus" work/v386/log/$TAG.log
