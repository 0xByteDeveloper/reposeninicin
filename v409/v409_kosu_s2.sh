#!/bin/bash
# V409s2: SING SVM ANA KOŞUSU — akış fazının tam IZP yakalaması.
# Hariç tutulan toplu-geçit EIP'leri (v409s1 OKP'den tespit):
#   560-geçit:  0x10ab64a3 (veri) + 0x10ab64b8 (tablo)   #154k
#   1048-geçit: 0x1076e177 (veri) + 0x1076e18b (tablo)   #184k
#   2424-geçit: 0x10764761 (veri) + 0x1058723f (tablo)   #451k
#   83K-geçit:  0x106ff6a6 (veri) + 0x10b44055 (tablo)   #535k+
# Hedef: SING'in kendi (bayt,dword) SVM dilinin tam programı (MOB aynası).
cd /home/z/my-project
TAG=v409s2
mkdir -p work/v391/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v391
export V372_BUDGET=12000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_OKPLO=101b6000
export V373_OKPHI=10bf61b0
export V373_OKPREG=0
export V373_IZP=1
export V373_IZPN=48
export V373_IZPFROM=150000
export V373_IZPTO=11500000
export V373_IZPMAX=1000000
export V373_IZPEXCL=0x10ab64a3,0x10ab64b8,0x1076e177,0x1076e18b,0x106ff6a6,0x10b44055,0x10764761,0x1058723f
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING SVM ana koşusu $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v391/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "IZP" work/v391/log/$TAG.log | tail -5
