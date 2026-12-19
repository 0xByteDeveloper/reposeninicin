#!/bin/bash
# V443-1: b193 KOMİT ÖNCÜLÜ + b194 TABAN ÖNCÜLÜ TESTI.
# Zincir bilgisi (V441-1): b173-b178 ALTI blok üç-eksen TAM · b178 komiti
# @117.132.623 → b179 yürüyüşü = 117.172.117 (zincir +39.494; gövde 28.529
# BİLİNİYOR — v441u1 izinden) → b179 komit denklemi = 117.628.586.
# BÜTÇE 119,78M (Y385/Y395 — rekor gövde 86.512 ile kalibre):
#   b179 komiti 117.628.586 + b180 yürüyüşü 117.668.080 + b180 komiti en
#   kötü 119.052.277 + b181 yürüyüşü 119.091.771 + b181 komiti en kötü
#   119.731.776 + pay ~48.000 — ÜÇ blok hedefi (b179+b180+b181).
# ORTAM HİZALAMA: V372_UZA0=0 — v435u1..v441u1 ile birebir.
# TRACE_FROM=101.0M: ON ALTINCI ikili-katman çapası — önceki izin (v441u1)
#   TAMAMI [101.0M, 117.219.784) = 16.219.784 satır birebir (on birinci kez).
# ÖNCÜL (Y398): v442_pre_ongoru.json zaman damgalı — b179 komit
#   @117.628.586 + crc 0x9279017b (YEDİNCİ tur üst üste) + b180 TABAN
#   0x10b9262a (YEDİNCİ koşu-öncesi taban) + b180 yürüyüşü 117.668.080.
cd /home/z/my-project
TAG=v445u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=128200000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=128200000
export V373_YAZPLO=0
export V373_YAZPHI=128200000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b179 komit + b180/b181 zinciri (bütçe 128,20M (verdikt tekrarı), iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
