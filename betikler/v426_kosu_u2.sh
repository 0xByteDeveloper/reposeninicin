#!/bin/bash
# V426-1e: b116 SINAMA KOŞUSU — +5 KONUM YASASININ (Y362) ÖRNEK-DIŞI TESTİ.
# Öngörü (tam denklem, bant DEĞİL): b116 commit @#99.500.997 · crc 0x2b4aa0bb
# (statik, yasa). Yürüyüş-başı @#98.216.704 zaten v426u1'de görüldü.
# TRACE_FROM=98.2M: b116 yürüyüşü + commiti + b117 yürüyüş-başı (~#99.54M).
# Bütçe 99,6M = commit + 99K pay (b117 walk-start için).
cd /home/z/my-project
TAG=v426u2
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=99600000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=98200000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=99600000
export V373_YAZPLO=0
export V373_YAZPHI=99600000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b116 sinama (+5 yasa örnek-dışı) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY" work/v393/log/$TAG.log | tail -5
