#!/bin/bash
# V450-2: İMGDUMP KOŞUSU — karakter dönüşüm anında retard0+1 bellek dökümü.
# insn 123,253,345 = tur-0'da 0x1059303c talimatından hemen önce.
# Döküm: [0x154000, 0xc01000) → v450s1_imgdump_123253345.bin
# Ayrıca insn 123,286,833 = tur-1'deki aynı an (karşılaştırma için —
# talimat baytları turdan tura DEĞİŞİYOR MU? kendi-kendini-değiştiren
# kod araştırması kesin kapanır).
cd /home/z/my-project
TAG=v450s1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=123320000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=1000000000
export V373_TRACE_MAX=0
export V373_KEYLOG=0
export V373_OKPLO=0
export V373_OKPHI=0
export V373_YAZPLO=0
export V373_YAZPHI=0
export V373_OKRING=1000
export V373_IMGDUMP=123253345,123286833,123320321
export V373_TAG=$TAG
echo "KOSU: $TAG — IMGDUMP @123253345 (tur-0) +123286833 (tur-1) +123320321 (tur-2) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
ls -la work/v393/${TAG}_imgdump_*.bin 2>/dev/null
