#!/bin/bash
# V383: v378i — KURULUM BAŞI İMGDUP'u: #123,200,025 (kl[0] anı) — kurulum fazı
# iz-iterasyonu için imaj-tohum (retard0 C(-106)'dan DAHA erken hali).
cd /home/z/my-project
TAG=v378i
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=123230000
export V373_SNAPFROM=999000000
export V373_IMGDUMP=123200025
export V373_TAG=$TAG
echo "KOŞU: $TAG — İMGDUMP @#123,200,025 (kurulum başı)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "IMGDUMP|bitti:" work/v378/log/$TAG.log | head -4
