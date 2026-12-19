#!/bin/bash
# V449-1b: ORTA BÖLGE OKUMA KOŞUSU (v448s2'nin tamamlanmamış penceresi).
# OKU-PENCERE: [0x106c0000, 0x10700000) — tur sayacı bölgesi ile tur veri
# tabanı ARASINDAKİ 256KB'lık bölge. Soru: bu bölgede erken-tarama ne kadar
# uzanıyor? Turlar sırasında okuma var mı? (v448s2 koşusu sandbox
# geri-döngümünde öldü — V449'da tamamlanır.)
# BÜTÇE 127,6M (tam tur kapsamı) · OKPMAX 500k.
cd /home/z/my-project
TAG=v449s2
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
export V373_OKPLO=106c0000
export V373_OKPHI=10700000
export V373_OKPMAX=500000
export V373_OKPREG=0
export V373_YAZPLO=0
export V373_YAZPHI=0
export V373_OKRING=1000
export V373_TAG=$TAG
echo "KOSU: $TAG — orta bölge okuma (bütçe 127,6M — tam tur kapsamı) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OKU-PENCERE|Bitti|Son EIP" work/v393/log/$TAG.log | tail -5
