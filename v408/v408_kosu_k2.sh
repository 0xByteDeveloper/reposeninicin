#!/bin/bash
# V408k2: IZP DÜZELTME KOŞUSU — OKP penceresi v407k2'nin geniş penceresi
# [0x106e4000, 0x106f0000): SVM akış bölgesi [0x106ea6aa+] bu kez içeride.
# Kanallar: OKP + OKPREG + IZP(N=48, insn 400k-430k) + CRCWRITE.
cd /home/z/my-project
TAG=v408k2
mkdir -p work/v387/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v387
export V372_BUDGET=113000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_OKPLO=106e4000
export V373_OKPHI=106f0000
export V373_OKPREG=1
export V373_CRCWRITE=0x106141e9
export V373_IZP=1
export V373_IZPN=48
export V373_IZPFROM=400000
export V373_IZPTO=430000
export V373_IZPEXCL=0x10721d6d
export V373_TAG=$TAG
echo "KOŞU: $TAG — IZP geniş OKP penceresi $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v387/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "IZP|CRCWRITE|OKPREG" work/v387/log/$TAG.log | tail -5
