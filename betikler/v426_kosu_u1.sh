#!/bin/bash
# V426-1: b114 ÖNGÖRÜ TESTİ + b115 KEŞFİ — bütçe 98,5M (≥98,2M şartı sağlandı).
# V425-1c öngörüsü: b114 yürüyüş-başı @#97.453.754, taban 0x106c8c73,
# 42.469 bayt, statik crc 0x19547699 (KESİN — öz-checksum yasası),
# commit bandı #98.133.258-#98.151.094 (Y359: crc kesin, konum bantlı).
# TRACE_FROM=97.4M: izde b113 commiti (#97.414.260) + b114 yürüyüşü +
# b114 commiti + b115 yürüyüş-başı (~#98.19M) → iz ~1,1M satır ≈ 92 MB.
# Bütçe 98,5M = bant sonu + 349K pay: b115 yürüyüş-başı keşfi için yeter.
# Çapalar: v426u1 TAM günlükleri ↔ v425u1 önekleri birebir (yazma 215.239 ·
# okuma 206.788 · rdtsc 30 · keylog 173.459) + v426-0a motor sondası 4/4.
cd /home/z/my-project
TAG=v426u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=98500000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=97400000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=98500000
export V373_YAZPLO=0
export V373_YAZPHI=98500000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b114 testi (bütçe 98,5M, iz #97,4M'den) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY" work/v393/log/$TAG.log | tail -6
