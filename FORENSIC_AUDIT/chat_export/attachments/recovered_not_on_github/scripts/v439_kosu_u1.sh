#!/bin/bash
# V439-1: b159 KOMİT TESTİ + b160 TABAN ÖNCÜL TESTİ.
# Zincir bilgisi (V438-1): b159 yürüyüşü GÖRÜLDÜ @#110.897.225 (zincir +0,
# taban 0x106e453e, gövde 75.852 = YENİ REKOR) — komit denklemle #112.110.862.
# BÜTÇE 113,42M (Y385/Y395 — rekor gövde 75.852 ile yeniden kalibre):
#   b159 komiti = 112.110.862 (denklem) · b160 yürüyüşü = +39.494 → 112.150.356
#   b160 komiti (en kötü) = 112.150.356 + 16×75.852 + 5 = 113.363.993
#   → 113.420.000: b159 komiti + b160 yürüyüşü + b160 komiti TEK KOŞUDA
#   (bonus: b161+ komitleri bütçe izin verdiğince).
# ORTAM HİZALAMA: V372_UZA0=0 — v435u1..v438u1 ile birebir.
# TRACE_FROM=101.0M: ON ÜÇÜNCÜ ikili-katman çapası — önceki izin (v438u1)
#   TAMAMI [101.0M, 111.13M) = 10.130.000 satır birebir (sekizinci kez).
# ÖNCÜL (Y398): v439_pre_ongoru.json zaman damgalı — b159 crc 0x06b4bc93 +
#   b160 TABAN 0x106b09bd (A⊕B — DÖRDÜNCÜ koşu-öncesi taban öngörüsü) +
#   w_b159 = 0x7077e6ad (shld @110.893.693 = Y407 çözüm tümleyeni — çifte yol).
cd /home/z/my-project
TAG=v439u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=113420000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=113420000
export V373_YAZPLO=0
export V373_YAZPHI=113420000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b159 komit + b160 taban öncülü (bütçe 113,42M, iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
