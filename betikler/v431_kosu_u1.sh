#!/bin/bash
# V431-1: b121 ÖNGÖRÜ TESTİ — beşinci çift-eksen-kesin + ZİNCİR 6/6.
# V430-1D keşfi: b121 yürüyüş-başı @#101.805.015 (v430u1 izinde görüldü),
# taban 0x105c69c5, 24.359 bayt, statik crc 0x7e61bb61 (KESİN — öz-checksum
# yasası), commit @#102.194.764 (KESİN — Y362 denklemi:
#   = 101.805.015 + 16×24.359 + 5 = 101.805.015 + 389.744 + 5).
# ZİNCİR 6. boşluk (Y372): b120 commit 101.765.521 + 39.494 = 101.805.015.
# TRACE_FROM=101.0M: v430u1 iziyle [101.0M, 101.85M] tam-band çakışması
# (BEŞİNCİ ham-iz determinizm çapası — 850K satır, şimdiye kadarki en
# geniş) + b120 commit kuyruğu + ÜRETİCİ GAP-4 bandı (b121 RVA kelebeği
# 5. örnek — ECX_pre/EAX_mid izlenmesi) + b121 yürüyüşü (24.359 bayt × 16
# = 389.744 talimat) + commiti + GAP-5 başı + b122 yürüyüş-başı (zincir
# öngörüsü: 102.194.764 + 39.494 = 102.234.258) → iz ~1,26M satır.
# Bütçe 102.26M = b122-başı öngörüsü + ~26K pay.
cd /home/z/my-project
TAG=v431u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=102260000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=102260000
export V373_YAZPLO=0
export V373_YAZPHI=102260000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b121 testi (bütçe 102,26M, iz #101,0M'den) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
