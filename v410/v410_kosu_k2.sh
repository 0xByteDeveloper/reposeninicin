#!/bin/bash
# V410k2: MOB 62.6M BOŞLUK SONDASI — yazım#83 (#29,322,267) ile #84
# (#91,935,894) arası boşluk: OKP akış-penceresinde 0 okuma (SVM akışları
# çalışmıyor), API çağrısı 0, çerçeve okuma seyrek (1.672, zincir düğümleri).
# Peki HANGİ kod çalışıyor? Bütçe 45M (boşluk ortasında sona er) → RINGEIP
# halkası = #44.6M-45M EIP'leri (boşluğun kimliği). IZP boşluk-girişi
# [29.31M-29.6M]: son ön-boşluk yazımı + 280k. SNAP 500k adım: boşluk
# boyunca çerçeve evrimi. CRCWRITE: boşlukta sıfır-yazım kanıtı.
cd /home/z/my-project
TAG=v410k2
mkdir -p work/v392/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v392
export V372_BUDGET=45000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_SNAPFROM=29300000
export V373_SNAPSTEP=500000
export V373_OKPLO=10550000
export V373_OKPHI=10c00320
export V373_OKPREG=0
export V373_CRCWRITE=0x106141e9
export V373_IZP=1
export V373_IZPN=48
export V373_IZPFROM=29310000
export V373_IZPTO=29600000
export V373_IZPMAX=300000
export V373_IZPEXCL=0x10721d6d,0x105813c2,0x10721d7f
export V373_TAG=$TAG
echo "KOŞU: $TAG — 62.6M boşluk sondası (bütçe 45M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v392/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "IZP|CRCWRITE|Bitti" work/v392/log/$TAG.log | tail -6
