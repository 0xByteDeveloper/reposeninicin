#!/bin/bash
# V420-6a: İZ-UFKU UZANTISI — v415t1 (1M) koşusunun 4M bütçeyle tekrarı.
# Amaç: bölge 5-8 üretimlerini yakalamak (v415t1 izi #999.999'da bütçeyle
# kapandı; bölge-4 erken yazımı ~969.3k'taydı → bölge 5+ 1M ÖNCESİNDE).
# TRACE_FROM=1 (tam iz baştan) · TRACE_MAX=4.2M · yazma/okuma pencere 0-4M.
cd /home/z/my-project
TAG=v420t2
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=4000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=1
export V373_TRACE_MAX=4200000
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=4000000
export V373_YAZPLO=0
export V373_YAZPHI=4000000
export V373_YAZRING=800000
export V373_OKRING=800000
export V373_TAG=$TAG
echo "KOSU: $TAG — iz-ufku uzantısı 4M $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "Bitti|bitti|KEYLOG|TAM İZ|OLAY" work/v393/log/$TAG.log | tail -8
