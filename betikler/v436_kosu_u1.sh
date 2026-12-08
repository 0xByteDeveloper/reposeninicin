#!/bin/bash
# V436-1: b147 KOMİT TESTİ + b148 TABAN ÖNCÜL TESTİ.
# Zincir bilgisi (V435-1): b147 yürüyüşü GÖRÜLDÜ @#106.749.045 (zincir +0,
# taban 0x1070a63f, gövde 59.653 — YENİ REKOR) — komit denklemle #107.703.498.
# BÜTÇE 108,75M (Y385/Y395 — rekor gövde 59.653 ile yeniden kalibre):
#   b147 komiti = 107.703.498 (denklem) · b148 yürüyüşü = +39.494 → 107.742.992
#   b148 komiti (en kötü) = 107.742.992 + 16×59.653 + 5 = 108.697.445
#   → 108.750.000: b147 komiti + b148 yürüyüşü + b148 komiti TEK KOŞUDA.
# ORTAM HİZALAMA: V372_UZA0=0 — v435u1/v434u1/v433u1 ile birebir.
# TRACE_FROM=101.0M: ONUNCU ikili-katman çapası — önceki izin (v435u1)
#   TAMAMI [101.0M, 106.93M) = 5.930.000 satır birebir (beşinci kez).
# ÖNCÜL (Y398): v436_pre_ongoru.json zaman damgalı — b147 crc 0x10c057bb ·
#   b148 TABAN 0x106d325c (A⊕B kapalı çevrim — İLK koşu-öncesi taban öngörüsü).
cd /home/z/my-project
TAG=v436u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=108750000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=108750000
export V373_YAZPLO=0
export V373_YAZPHI=108750000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b147 komit + b148 taban öncülü (bütçe 108,75M, iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
