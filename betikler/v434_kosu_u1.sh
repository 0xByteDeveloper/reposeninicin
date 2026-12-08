#!/bin/bash
# V434-1: b136 KOMİT TESTİ — zincir 22. boşluk öngörüsü + (Y385 üst-seviye).
# Zincir bilgisi (V433-1): b136 yürüyüşü GÖRÜLDÜ @#104.619.276 (zincir 21/21,
# taban 0x1060f327) — komit keşfedilecek; sonraki zincir b137.
# BÜTÇE 106,12M (Y385 üst-seviye, YENİ REKOR gövde 45.024 ile):
#   b136 komiti (en kötü): ≤ 104.619.276 + 16×45.024 + 5 = 105.339.665;
#   b137 yürüyüş-başı ≤ 105.379.159; b137 komiti (en kötü) ≤ 106.099.548
#   → 106.120.000 ile b136 komiti + b137 yürüyüş-başı + b137 komiti TEK
#   KOŞUDA. Gövde küçük çıkarsa 3-6+ döngü daha görülür.
# ORTAM HİZALAMA: V372_UZA0=0 — v433u1/v432u1/v431u1 ile birebir.
# TRACE_FROM=101.0M: v433u1 iziyle TAM-BAND çakışması — önceki izin TAMAMI
#   [101.0M, 105.15M) = 4,15M satır → SEKİZİNCİ ikili-katman çapası (üçüncü
#   kez 'önceki izin tamamı', tarihin en genişi) + 4 olay çapası.
cd /home/z/my-project
TAG=v434u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=106120000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=106120000
export V373_YAZPLO=0
export V373_YAZPHI=106120000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b136 komit testi (bütçe 106,12M, iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
