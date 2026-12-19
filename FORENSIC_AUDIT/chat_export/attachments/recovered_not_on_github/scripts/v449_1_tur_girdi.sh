#!/bin/bash
# V449-1: TUR GİRDİ TABLOSU OKUMA KOŞUSU (tam-tur kapsamı).
# OKU-PENCERE: [0x10702e00, 0x10704000) — tur veri tabanı 0x10702ec6 ±.
# BÜTÇE 127,6M: 126 turun TAMAMI ([123,23M-127,45M]) + yürüyüş-sonu taraması
# (120,52M) + erken evre (11,17M) kapsam içi (v448s1'in 123,27M bütçesi tur
# ~64'te duruyordu — bu koşu tur-125'e kadar görür).
# OKPMAX 500k (V449 yaması): erken-tarama taşması turları maskellemesin.
# Hizalama: v445u1 ile birebir (UZA0=0, aynı DLL) — pasif günlükleme.
cd /home/z/my-project
TAG=v449s1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=127600000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=1000000000
export V373_TRACE_MAX=0
export V373_KEYLOG=0
export V373_OKPLO=10702e00
export V373_OKPHI=10704000
export V373_OKPMAX=500000
export V373_OKPREG=0
export V373_YAZPLO=0
export V373_YAZPHI=0
export V373_OKRING=1000
export V373_TAG=$TAG
echo "KOSU: $TAG — tur girdi tablosu okuma (bütçe 127,6M — tam tur kapsamı) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OKU-PENCERE|Bitti|Son EIP" work/v393/log/$TAG.log | tail -5
