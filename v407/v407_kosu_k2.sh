#!/bin/bash
# V407k2: MOB DOĞAL FAZ — GEÇ-FAZ CRC YÜRÜYÜŞÜ (Görev 3, ikinci dalga).
# v407k dersleri: (1) CRCFETCH 300k limiti ilk 6M insn'de doldu (21 bölge
# yakalandı, hepsi zincir-TAM) → insn filtresi eklendi (LO=109.5M);
# (2) OKP penceresi [0x106e4b00,0x106e5200) yürüyüşün HER İKİ ucundan taştı
# (1792 okuma = pencere tamamen dolu) → gerçek bölge ≥0x700 bayt, pencere
# genişletildi [0x106e4000,0x106f0000).
# HEDEF: #110.92M yürüyüşünün TAM bölge sınırları + CRC zinciri + sonucu.
# ÖNGÖRÜ (Ö12): bölge 0x106dxxxx-0x106exxxx aralığında, boyut onlarca KB;
# zincir TAM; depolanan değer zlib.crc32(bölge, 0xFFFFFFFF).
cd /home/z/my-project
TAG=v407k2
mkdir -p work/v385/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v385
export V372_BUDGET=113000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_OKPLO=106e4000
export V373_OKPHI=106f0000
export V373_OKPREG=1
export V373_CRCFETCH=0x10721d6d,0x106141f1
export V373_CRCFETCHLO=109500000
export V373_CRCWRITE=0x106141e9
export V373_TAG=$TAG
echo "KOŞU: $TAG — geç-faz CRC yürüyüşü (LO=109.5M, geniş pencere) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v385/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "CRCFETCH|CRCWRITE|OKPREG|OKU-PENCERE" work/v385/log/$TAG.log | tail -5
