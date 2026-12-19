#!/bin/bash
# V448-3: TUR SAYACI BÖLGESİ OKUMA TESTİ — hedefli koşu (bütçe 123,27M).
# OKU-PENCERE: [0x106bff00, 0x106c0200) — 126-bayt checksum bölgesi ±kenar.
# Amaç: [0x106c0000+t] DEREF mi ediliyor (kod baytı okunuyor mu)?
# Hizalama: v445u1 ile birebir (UZA0=0, aynı DLL) — pasif günlükleme.
cd /home/z/my-project
TAG=v448s1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=123270000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=1000000000
export V373_TRACE_MAX=0
export V373_KEYLOG=0
export V373_OKPLO=106bff00
export V373_OKPHI=106c0200
export V373_OKPREG=0
export V373_YAZPLO=0
export V373_YAZPHI=0
export V373_OKRING=1000
export V373_TAG=$TAG
echo "KOSU: $TAG — tur sayacı bölgesi okuma (bütçe 123,27M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OKU-PENCERE|oku_pencere|Bitti|Son EIP" work/v393/log/$TAG.log | tail -5
