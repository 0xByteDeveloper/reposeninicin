#!/bin/bash
# V413k4: TSC ÇOK-YAVAŞ ÇARPAN KONTROL KOŞUSU (diferansiyel yön 2).
# Çarpan 8 (varsayılan 4'ün 2 katı yavaş) — eğer k3'te (fast) mesaj KAYBOLURSA
# bu koşu yönü teyit eder (yavaş → mesaj devam); ikisi de değişmezse hüküm
# TSC-bağımsız (oranolu/içsel) demektir.
cd /home/z/my-project
TAG=v413k4
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=128300000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V370_TSC=8
export V373_YAZPLO=127400000
export V373_YAZPHI=128300000
export V373_YAZRING=100000
export V373_TAG=$TAG
echo "KOŞU: $TAG — TSC=8 kontrolü $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|Bitti" work/v393/log/$TAG.log | tail -3
