#!/bin/bash
# V413k1: GİZEMLİ FAZ TAM YAKALAMA (Görev 1 — kaskad VM-programı deşifresi).
# Faz: iki GMFN arası #120.55M-#127.48M (6.93M talimat, API'siz, süpürme sonrası).
# V412 bulgusu: "bozuk" hükmü bu fazda VM mantığında verildi.
# Kanallar:
#   - KEYLOG [120.5M, 127.5M]: HER EBX değişimi (yazan EIP + ESI + EBP)
#     → VM anahtar evrimi + akış işaretçileri (V409 gramer girdisi)
#   - IMGRING2 2M (EIP'li): imaj veri-okumaları (insn, addr, size, EIP)
#     → gizemli fazın akış coğrafyası + fetch-site EIP envanteri
#   - SAYFAHARITA=1: sayfa → (ilk insn, son insn, sayaç) zaman ekseni
#   - TRACEREG #123.5M+5000: faz ortası yoğun tam-yazmaç izi
#   - EIPS dispatch-düğümleri: ek yazmaç kontrol noktaları
#   - YAZP [120.5M, 127.5M]: yuva yazım zaman çizelgesi
#   - CRCWRITE: süpürme EIP'i fazda ateşlenirse yakalar
cd /home/z/my-project
TAG=v413k1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=127500000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_KEYLOG=1
export V373_KLLO=120500000
export V373_KLHI=127500000
export V373_IMGRING2=2000000
export V373_SAYFAHARITA=1
export V373_TRACE_FROM=123500000
export V373_TRACEREG=1
export V373_TRACE_MAX=5000
export V373_EIPS=0x106b06ec,0x1070056e,0x10b76739,0x10570740
export V373_EIPSLO=120500000
export V373_EIPSHI=127500000
export V373_EIPLOGMAX=200000
export V373_CRCWRITE=0x106141e9
export V373_YAZPLO=120500000
export V373_YAZPHI=127500000
export V373_YAZRING=400000
export V373_SNAPFROM=120500000
export V373_SNAPSTEP=1000000
export V373_TAG=$TAG
echo "KOŞU: $TAG — gizemli faz tam yakalama (bütçe 127.5M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "KEYLOG|IMG-RING|SAYFA|EIPS|TAM İZ|YAZ-PENCERE|Bitti|CRC-WRITE" work/v393/log/$TAG.log | tail -10
