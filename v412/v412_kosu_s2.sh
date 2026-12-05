#!/bin/bash
# V412s2: SING BÖLGE LİSTESİ DEVAMI — dev bölge sonu + kalan bölgeler.
# v412s1 CAP'i #18.86M'de doldu (bölge-32 dev süpürülüyor). Bu koşu:
# CRCFETCH = YALNIZ kapı-okuyucu 0x106ff6a6, pencere [9.2M+] → 2M kayıt CAP'i
# yalnız veri-okumalara harcanır. Bütçe 120M → doğal bitiş umudu (~90-120M).
cd /home/z/my-project
TAG=v412s2
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=120000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_CRCFETCH=0x106ff6a6
export V373_CRCFETCHLO=9200000
export V373_CRCFETCHHI=120000000
export V373_YAZPLO=100000
export V373_YAZPHI=120000000
export V373_YAZRING=400000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING bölge devamı (bütçe 120M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "CRCFETCH|Bitti|OLAY" work/v393/log/$TAG.log | tail -5
