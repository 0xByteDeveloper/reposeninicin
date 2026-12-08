#!/bin/bash
# V433-1: b133 ÖNGÖRÜ TESTİ — zincir 9. boşluk + (Y385 üst-seviye bütçe-payı).
# Zincir öngörüsü (V432-1E): b132 commit 103.672.997 + 39.494
#   = yürüyüş-başı @#103.712.491 (b133).
# BÜTÇE 105,15M (V432'nin ≥104,2M önerisinin ÜSTÜNDE — Y385 üst-seviye):
#   b133 komiti (en kötü durum, gövde 42.737): ≤ 104.396.288;
#   b134 yürüyüş-başı ≤ 104.435.782; b134 komiti (en kötü) ≤ 105.119.579
#   → 105.150.000 ile b133 komiti + b134 yürüyüş-başı + b134 komiti TEK
#   KOŞUDA. Gövde küçük çıkarsa aynı iz 5-10+ döngü daha ileriyi görür.
# ORTAM HİZALAMA: V372_UZA0=0 — v432u1/v431u1 ile birebir (izlenen bantta
#   enjeksiyon farkı önemsiz — V430↔V431 çapaları kanıtladı).
# TRACE_FROM=101.0M: v432u1 iziyle TAM-BAND çakışması — bu kez önceki izin
#   TAMAMI [101.0M, 103.7M) = 2,7M satır → YEDİNCİ ikili-katman çapası
#   (üst üste ikinci kez "önceki izin tamamı" — tarihte bir ilk) + 4 olay
#   çapası (önek birebir).
# İçerdiği bantlar: GAP-6 (üretici 15. bant) + b133 yürüyüşü + komiti +
#   sonrası tüm döngüler + V434 öngörüsü.
cd /home/z/my-project
TAG=v433u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=105150000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=105150000
export V373_YAZPLO=0
export V373_YAZPHI=105150000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b133 testi (bütçe 105,15M, iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
