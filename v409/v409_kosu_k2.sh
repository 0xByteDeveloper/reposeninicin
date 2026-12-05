#!/bin/bash
# V409k2: MOB CRC-FAZI ORKESTRASYONU — SVM'in 161-bölge süpürmesini nasıl
# yönettiği: bölge geçişlerindeki VM adımları + tanımlayıcı okumaları.
# Düzeltme (v409k1 dersi): tablo-okuma EIP'i 0x105813c2 DA hariç tutuldu
# (15.211 CRC iterasyonu izi dolduruyordu). CRC motoru 3-blok:
# 0x10721d6d (veri) → 0x105813c2 (tablo) → 0x106141d9 (koşul).
cd /home/z/my-project
TAG=v409k2
mkdir -p work/v390/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v390
export V372_BUDGET=9000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_OKPLO=10550000
export V373_OKPHI=10c00320
export V373_OKPREG=0
export V373_CRCWRITE=0x106141e9
export V373_IZP=1
export V373_IZPN=48
export V373_IZPFROM=800000
export V373_IZPTO=8999000
export V373_IZPMAX=900000
export V373_IZPEXCL=0x10721d6d,0x105813c2
export V373_TAG=$TAG
echo "KOŞU: $TAG — MOB CRC-faz orkestrasyonu $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v390/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "IZP|CRCWRITE" work/v390/log/$TAG.log | tail -5
