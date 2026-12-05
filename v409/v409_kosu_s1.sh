#!/bin/bash
# V409s1: SING SVM-KEŞİF — OKP penceresi TÜM .UzA0+.UzA1+.UzA2
# [0x101b6000, 0x10bf61b0): SING'in kendi SVM akışını bul (MOB aynası).
# IZP AÇIK (insn 150k-4.9M, N=48) — erken faz okumalarından iz yakala.
# Bilinen: 0x1076e177 döngüsü insn 184k+'da 0x10b8e7cb'den okuyor
# (MOB aşama-2 akışı 0x10b8bfd6 ile aynı bölge — ortak yerleşim ipucu).
cd /home/z/my-project
TAG=v409s1
mkdir -p work/v391/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v391
export V372_BUDGET=5000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_OKPLO=101b6000
export V373_OKPHI=10bf61b0
export V373_OKPREG=0
export V373_IZP=1
export V373_IZPN=48
export V373_IZPFROM=150000
export V373_IZPTO=4900000
export V373_IZPEXCL=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING SVM keşif (OKP=tüm .UzA) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v391/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "IZP|OKP|OEP|olay" work/v391/log/$TAG.log | tail -8
