#!/bin/bash
# V410k1: MOB SÜPÜRME-SONRASI TÜKETİCİ — v408k2 düzeltmesi: 161 yazımın
# gerçeği #840k-#112,868,645 (kullanıcının "≈#42M" tahmini yanlıştı; 62.6M
# yazımsız boşluk #29.3M-#91.9M ortada). Bu koşu: son yazım sonrası VM ne
# yapıyor? Kanallar: IZP [112.8M-114M] (son yazım + 1.13M) · SNAP her 200k
# (112.8M-120M çerçeve evrimi) · RINGEIP (son 400k EIP = 119.6M-120M) ·
# CRCWRITE (sonrası sıfır-yazım kanıtı) · OKP tam retard1.
cd /home/z/my-project
TAG=v410k1
mkdir -p work/v392/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v392
export V372_BUDGET=120000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_SNAPFROM=112800000
export V373_SNAPSTEP=200000
export V373_OKPLO=10550000
export V373_OKPHI=10c00320
export V373_OKPREG=0
export V373_CRCWRITE=0x106141e9
export V373_IZP=1
export V373_IZPN=48
export V373_IZPFROM=112800000
export V373_IZPTO=114000000
export V373_IZPMAX=1000000
export V373_IZPEXCL=0x10721d6d,0x105813c2,0x10721d7f
export V373_TAG=$TAG
echo "KOŞU: $TAG — süpürme-sonrası tüketici (bütçe 120M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v392/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "IZP|CRCWRITE|Bitti" work/v392/log/$TAG.log | tail -6
