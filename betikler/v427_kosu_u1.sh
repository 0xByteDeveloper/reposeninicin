#!/bin/bash
# V427-1: b117 ÖNGÖRÜ TESTİ — İLK KEZ ÇİFT EKSEN KESİN (denklem + yasa).
# V426-1e keşfi: b117 yürüyüş-başı @#99.540.491 (v426u2 izinde görüldü),
# taban 0x1061a31c, 44.255 bayt, statik crc 0xc47251fc (KESİN — yasa),
# commit @#100.248.576 (KESİN — Y362 denklemi: baş + 16×boyut + 5).
# TRACE_FROM=99.5M: v426u2 iziyle 99.5M-99.6M çakışması (determinizm çapası)
# + b117 yürüyüşü + commiti + b118 yürüyüş-başı (~#100.29M) → iz ~900K satır.
# Bütçe 100.4M = commit + 151K pay: b118 yürüyüş-başı keşfi için yeter.
# Çapalar: v427u1 TAM günlükleri ↔ v426u2 önekleri birebir beklenir
# (yazma 220.447 · okuma 211.804 · rdtsc 30 · keylog 177.653).
cd /home/z/my-project
TAG=v427u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=100400000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=99500000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=100400000
export V373_YAZPLO=0
export V373_YAZPHI=100400000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b117 testi (bütçe 100,4M, iz #99,5M'den) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY" work/v393/log/$TAG.log | tail -6
