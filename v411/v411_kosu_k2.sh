#!/bin/bash
# V411k2: DEV BÖLGE BAŞLANGIÇ AVI (Görev 4) + erken-süpürme yığın yazımları (Görev 2).
# Yazım#83 (#29,322,267) sonrası ilk M1 veri-okuması = dev bölgenin BAŞLANGIÇ adresi.
# CRCFETCH [29.31M, 29.45M]: bölge-83 kuyruğu + yazım + dev geçişin ilk ~8.5k baytı.
# YAZRING=1M: #0-29.45M tüm yığın yazımları → bölgeler #1-#83'ün hazırlık slotları
# (gömülü beklenen-CRC envanteri için — S15'in 0xba42e463 kalıbının genelleşmesi).
cd /home/z/my-project
TAG=v411k2
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=29450000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_SNAPFROM=29300000
export V373_SNAPSTEP=100000
export V373_CRCWRITE=0x106141e9
export V373_CRCFETCH=0x10721d6d,0x10721d7f
export V373_CRCFETCHLO=29310000
export V373_CRCFETCHHI=29450000
export V373_YAZRING=1000000
export V373_TAG=$TAG
echo "KOŞU: $TAG — dev bölge başlangıcı + erken yığın yazımları (bütçe 29.45M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "CRCFETCH|CRCWRITE|İMG|Bitti|yazma dökümü" work/v393/log/$TAG.log | tail -6
