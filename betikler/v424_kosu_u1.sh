#!/bin/bash
# V424-1: 96M İZ-UFKU — b84-b100 commit'lerinin (#91.9M-#94.8M) İZ ZEMİN
# testi + b101+ keşfi (bekleyen: b101 @~#95.06M — v423_1d serbest-koşu
# öngörüsü) + dump-cap yamasının saha doğrulaması (Y349/Y350: TAM yazma
# günlüğü — [-60000:] dilimleyici kaldırıldı).
# Zemin kanıt zinciri:
#   · 0-#32M: v423u1 iziyle bayt-bayt (yeniden birleştirilen 32M iz)
#   · yazma/okuma günlükleri: v423u1 olay_yazma/olay_okuma (163.159 /
#     156.628 kayıt ≤#29.36M) birebir — yazma-olay düzeyi determinizm
#   · #29.4M-#97.1M: YENİ bölge — b84-b100 commit zemin testi + b101+
# MOB · TRACE_FROM=1 · TRACE_MAX=97.2M · yazma/okuma pencere 0-97.1M ·
# YAZRING/OKRING=2M (tam günlük garantisi; 32M koşusu 163K<800K hiç
# dönmedi — 96M ~490K beklenir, 2M güvenli).
# v423_kosu_u1.sh ile birebir aynı env (yalnız bütçe/pencere/ring boyutu).
cd /home/z/my-project
TAG=v424u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=97100000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=1
export V373_TRACE_MAX=97200000
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=97100000
export V373_YAZPLO=0
export V373_YAZPHI=97100000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — 96M iz-ufku (b84-b100 zemin + b101+ keşfi) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "Bitti|bitti|KEYLOG|TAM İZ|OLAY" work/v393/log/$TAG.log | tail -8
