#!/bin/bash
# V411k3: DEV BÖLGE SONU + ÇALIŞMA-ZAMANI İMAJ DÖKÜMÜ (Görev 4) + tüm-süpürme
# yığın yazımları (Görev 2). Yazım#84 (#91,935,894) dev bölgenin CRC'sini yazar
# (eax=0x10b4501e=son adres). IMGDUMPFULL @#91,940,000: yazımdan 4.1k talimat
# sonra TAM imaj → [başlangıç, 0x10b4501e) CRC'si 0x389ecd08 ile statik doğrulanır
# (retard1'in 107 çalışma-zamanı değişikliği dahil). CRCFETCH [91.75M, 92.1M]:
# dev kuyruk + bölge-85 başlangıcı. YAZRING=1.2M: #~20M-121M yığın yazımları
# (k2 ile birleşince 197 bölgenin tamamı).
cd /home/z/my-project
TAG=v411k3
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=121000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_SNAPFROM=91800000
export V373_SNAPSTEP=250000
export V373_CRCWRITE=0x106141e9
export V373_CRCFETCH=0x10721d6d,0x10721d7f
export V373_CRCFETCHLO=91750000
export V373_CRCFETCHHI=92100000
export V373_IMGDUMPFULL=91940000
export V373_YAZRING=1200000
export V373_TAG=$TAG
echo "KOŞU: $TAG — dev bölge sonu + imaj dökümü (bütçe 121M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "CRCFETCH|CRCWRITE|İMG|Bitti|yazma dökümü" work/v393/log/$TAG.log | tail -6
