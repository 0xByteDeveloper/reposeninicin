#!/bin/bash
# V435-1: b141 KOMİT TESTİ + b142 A-ÇİZELGE ÖNCÜL TESTİ.
# Zincir bilgisi (V434-1): b141 yürüyüşü GÖRÜLDÜ @#105.648.659 (zincir 27/27,
# taban 0x106f6d8e, gövde 31.624) — komit denklemle #106.154.648.
# BÜTÇE 106,93M (Y385 üst-seviye — rekor gövde 45.024):
#   b141 komiti = 106.154.648 (denklem) · b142 yürüyüşü = +39.494 → 106.194.142
#   b142 komiti (en kötü) = 106.194.142 + 16×45.024 + 5 = 106.914.531
#   → 106.930.000: b141 komiti + b142 yürüyüşü + b142 komiti TEK KOŞUDA.
# ORTAM HİZALAMA: V372_UZA0=0 — v434u1/v433u1/v432u1/v431u1 ile birebir.
# TRACE_FROM=101.0M: v434u1 iziyle TAM-BAND çakışması — önceki izin TAMAMI
#   [101.0M, 106.12M) = 5.120.000 satır → DOKUZUNCU ikili-katman çapası
#   (dördüncü kez 'önceki izin tamamı') + 4 olay çapası.
# ÖNCÜL (Y398): v435_pre_ongoru.json zaman damgalı yazıldı — b142 A=0x691453f8.
cd /home/z/my-project
TAG=v435u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=106930000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=106930000
export V373_YAZPLO=0
export V373_YAZPHI=106930000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b141 komit + b142 A-öncül (bütçe 106,93M, iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
