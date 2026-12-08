#!/bin/bash
# V437-1: b151 KOMİT TESTİ + b152 TABAN ÖNCÜL TESTİ.
# Zincir bilgisi (V436-1): b151 yürüyüşü GÖRÜLDÜ @#108.657.265 (zincir +0,
# taban 0x10718f48, gövde 9.669) — komit denklemle #108.811.944.
# BÜTÇE 108,75M (Y385/Y395 — rekor gövde 59.653 ile yeniden kalibre):
#   b151 komiti = 108.811.944 (denklem) · b152 yürüyüşü = +39.494 → 108.851.438
#   b152 komiti (en kötü) = 108.851.438 + 16×59.653 + 5 = 109.805.891
#   → 109.860.000: b151 komiti + b152 yürüyüşü + b152 komiti TEK KOŞUDA.
# ORTAM HİZALAMA: V372_UZA0=0 — v435u1/v434u1/v433u1 ile birebir.
# TRACE_FROM=101.0M: ON BİRİNCİ ikili-katman çapası — önceki izin (v436u1)
#   TAMAMI [101.0M, 108.75M) = 7.750.000 satır birebir (altıncı kez).
# ÖNCÜL (Y398): v437_pre_ongoru.json zaman damgalı — b151 crc + b152 TABAN
#   0x10bb228d (A⊕B — ikinci koşu-öncesi taban öngörüsü).
cd /home/z/my-project
TAG=v437u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=109860000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=109860000
export V373_YAZPLO=0
export V373_YAZPHI=109860000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b151 komit + b152 taban öncülü (bütçe 109,86M, iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
