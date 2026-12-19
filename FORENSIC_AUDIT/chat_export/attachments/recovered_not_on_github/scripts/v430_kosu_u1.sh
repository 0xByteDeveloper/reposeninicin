#!/bin/bash
# V430-1: b120 ÖNGÖRÜ TESTİ — dördüncü çift-eksen-kesin + ZİNCİR 5/5.
# V429-1D keşfi: b120 yürüyüş-başı @#101.081.724 (v429u1 izinde görüldü),
# taban 0x10595fb2, 42.737 bayt, statik crc 0x13668c46 (KESİN — öz-checksum
# yasası), commit @#101.765.521 (KESİN — Y362 denklemi:
#   = 101.081.724 + 16×42.737 + 5 = 101.081.724 + 683.792 + 5).
# ZİNCİR 5. boşluk (Y372): b119 commit 101.042.230 + 39.494 = 101.081.724.
# TRACE_FROM=101.0M: v429u1 iziyle [101.0M, 101.15M] çakışması (dördüncü
# ham-iz determinizm çapası) + b119 commit kuyruğu + ÜRETİCİ GAP-3 kuyruğu
# + b120 yürüyüşü (42.737 bayt × 16 = 683.792 talimat) + commiti
# + GAP-4 + b121 yürüyüş-başı (zincir öngörüsü: 101.765.521 + 39.494
#   = 101.805.015) → iz ~850K satır.
# Bütçe 101.85M = b121-başı + ~45K pay.
cd /home/z/my-project
TAG=v430u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=101850000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=101850000
export V373_YAZPLO=0
export V373_YAZPHI=101850000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b120 testi (bütçe 101,85M, iz #101,0M'den) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
