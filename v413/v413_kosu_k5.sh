#!/bin/bash
# V413k5: SABİT DÖNGÜ TAM İZ + AKIŞ-A IZP (Görev 1 — VM program çözümü).
# k1 bulguları: sabit faz #123.25M-#127.3M = ~127 iterasyon × ~230 kayıt;
#   tam bir iterasyon ≈ 31.500 talimat. TRACE 120k = ~3.8 tam iterasyon
#   → döngü programının TAM bayt-kod gövdesi.
# IZP: OKP [0x10702d40, 0x10703350) (akış A) → her fetch'te 40-talimat iz;
#   fetch-site rotasyon envanteri + çözüm zincirleri (V409 gramer girdisi).
cd /home/z/my-project
TAG=v413k5
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=128300000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_TRACE_FROM=123300000
export V373_TRACEREG=1
export V373_TRACE_MAX=120000
export V373_OKPLO=0x10702d40
export V373_OKPHI=0x10703350
export V373_OKPREG=1
export V373_IZP=1
export V373_IZPN=40
export V373_IZPFROM=123200000
export V373_IZPMAX=300000
export V373_YAZPLO=127400000
export V373_YAZPHI=128300000
export V373_YAZRING=100000
export V373_TAG=$TAG
echo "KOŞU: $TAG — sabit döngü izi + akış-A IZP $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|Bitti|TAM İZ|IZP|OKU-PENCERE" work/v393/log/$TAG.log | tail -6
