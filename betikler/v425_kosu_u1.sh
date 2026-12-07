#!/bin/bash
# V425-1: b111 ÖNGÖRÜ TESTİ + BOŞLUK-BAŞLANGICI AVI — bütçe ≥97.438.939
# (V424-1d öngörüsü: commit @#97,338,939 / crc 0x87dc6c02 / taban
# 0x10ba5fbf / 44.553 bayt).
# TRACE_FROM=40.5M: v425d1 kanıtı — 1:1 #40M'ye kadar (8.1M satır, 4 çapa
# birebir); boşluk başlangıcı #40M-#91.24M arasında. Bu koşu İKİ işi birden:
#   (a) boşluk başlangıç anı + atlama deseni (satır h.insn sıçramaları)
#   (b) b101-b110 commit çapaları + b111 commit (#97.34M) + b112 keşfi
# En kötü durum (başlangıç ≥#91M): ~52.6M satır ≈ 4.6GB — disk 6.7GB ✓.
# Determinizm çapaları TAM yazma/okuma/rdtsc/keylog günlükleri (v424u1 ile
# birebir önek: yazma 163.159/≤40M · okuma 156.628 · rdtsc 30 · keylog 131.519).
cd /home/z/my-project
TAG=v425u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=97600000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=40500000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=97600000
export V373_YAZPLO=0
export V373_YAZPHI=97600000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b111 öngörü testi (bütçe 97.6M, iz #95M'den) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "Bitti|bitti|KEYLOG|TAM İZ|OLAY" work/v393/log/$TAG.log | tail -8
