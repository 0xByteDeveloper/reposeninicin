#!/bin/bash
# V438-1: b155 KOMİT TESTİ + b156 TABAN ÖNCÜL TESTİ.
# Zincir bilgisi (V437-1): b155 yürüyüşü GÖRÜLDÜ @#109.758.173 (zincir +0,
# taban 0x1075309d, gövde 20.249) — komit denklemle #110.082.162.
# BÜTÇE 111,13M (Y385/Y395 — rekor gövde 59.653 hâlâ rekor):
#   b155 komiti = 110.082.162 (denklem) · b156 yürüyüşü = +39.494 → 110.121.656
#   b156 komiti (en kötü) = 110.121.656 + 16×59.653 + 5 = 111.076.109
#   → 111.130.000: b155 komiti + b156 yürüyüşü + b156 komiti TEK KOŞUDA
#   (bonus: b157+ komitleri bütçe izin verdiğince).
# ORTAM HİZALAMA: V372_UZA0=0 — v435u1/v436u1/v437u1 ile birebir.
# TRACE_FROM=101.0M: ON İKİNCİ ikili-katman çapası — önceki izin (v437u1)
#   TAMAMI [101.0M, 109.86M) = 8.860.000 satır birebir (yedinci kez).
# ÖNCÜL (Y398): v438_pre_ongoru.json zaman damgalı — b155 crc 0xb6985e30 +
#   b156 TABAN 0x105a7866 (A⊕B — üçüncü koşu-öncesi taban öngörüsü) +
#   w_b155 = 0x4048f4f0 (shld @109.754.641 = Y407 yörünge çözümü — çifte yol).
cd /home/z/my-project
TAG=v438u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=111130000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=111130000
export V373_YAZPLO=0
export V373_YAZPHI=111130000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b155 komit + b156 taban öncülü (bütçe 111,13M, iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
