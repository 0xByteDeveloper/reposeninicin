#!/bin/bash
# V383: v378d — v378c kanalı YENİDEN + ÜÇ kanca (hızlandırılmış):
#   1. RDTSC-DEĞER (V373_TSCLOG=1): post-handshake 2 görünmez rdtsc değeri
#   2. RETARD1-YAZMA (V373_RETARDLOG=1): C(-106) anındaki retard1 gerçek baytları
#   3. DAR TAM-İZ (V373_TRACE_FROM=123229730, MAX 60k): C(-106) gerçek EIP zinciri
# Hız: MODREAD/SHIMLOG/SNAPSHOT KAPALI (yalnız izleme — akış etkilemez),
#      bütçe 128.14M (TSC#2 #128,126,565 + marj; ölüm-öncesi motor hattı için yeter).
# Kanal: v378c ile birebir (REGPATCH yok, MEMPATCH yok → statik kuyruk-delta).
cd /home/z/my-project
TAG=v378d
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128140000
export V373_SNAPFROM=999000000
export V373_EIPS=0x1077055c
export V373_EIPSLO=128000000
export V373_EIPSHI=128140000
export V373_EIPLOGMAX=30000
export V373_KEYLOG=1
export V373_KLLO=128050000
export V373_KLHI=128140000
export V373_TSCLOG=1
export V373_RETARDLOG=1
export V373_TRACE_FROM=123229730
export V373_TRACE_MAX=60000
export V373_TAG=$TAG
echo "KOŞU: $TAG — v378c kanalı + TSCLOG + RETARDLOG + DAR İZ (bütçe 128.14M)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "RDTSC-DEGER|RETARD-YAZ|OLAY ÖZETİ|KEYLOG:|EIPS:|TAM İZ" work/v378/log/$TAG.log | head -8
