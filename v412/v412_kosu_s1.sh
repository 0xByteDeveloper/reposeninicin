#!/bin/bash
# V412s1: SING TAM BÖLGE LİSTESİ (Görev 3) — uzun koşu.
# V411s1 (5M pencere): 16 bölge / 226.347 B; geçişler #446k-559k, #895k-899k,
# #1.37M-1.45M. Bu koşu 35M bütçeyle süpürmenin TAMAMINI + ikinci aday
# 0x10603f6a+ (328 çift) okuyucularını yakalar.
# Kanallar: CRCFETCH = SING motor okuyucu 0x1076e177 + kapı-okuyucular
# 0x106ff6a6/0x10b44055 + İKİNCİ ADAY okuyucuları (keşif için geniş EIP seti
# yerine OKP penceresi [0x10ae3000, 0x10ae4000) + [0x10603000, 0x10604000)).
cd /home/z/my-project
TAG=v412s1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=35000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_CRCFETCH=0x1076e177,0x106ff6a6,0x10b44055
export V373_CRCFETCHLO=0
export V373_CRCFETCHHI=35000000
export V373_OKPLO=0x10ae3000
export V373_OKPHI=0x10ae4000
export V373_YAZPLO=100000
export V373_YAZPHI=35000000
export V373_YAZRING=1500000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING tam bölge listesi (bütçe 35M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "CRCFETCH|YAZ-PENCERE|OKU-PENCERE|Bitti|OLAY" work/v393/log/$TAG.log | tail -6
