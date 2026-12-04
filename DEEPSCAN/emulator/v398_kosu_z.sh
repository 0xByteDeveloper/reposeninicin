#!/bin/bash
# V398-4b (RUN Z): BAŞARI-YOLU SİMÜLASYONU — ZF-force.
# v398c bulguları: kapı kararı yerel cmp'de DEĞİL (son 40 cmp çöp-obfuscation);
# VM-içi karar → pushfd bayrak-yuvalarına ZF=1 (ZFPF) + cmp/test atlama (ZFLO)
# BİRLEŞİK pencere: #139.7M-#141.32M (mesaj-sonu → tablo-yürüyüşü → çağrı → poll).
# Gözlem kanalları:
#   img filtre .UzA0 (0x10097000-0x10505000) — ikiz çiftliğin İLK okumaları
#   keylog #139M-160M — δ/k-zinciri uzantısı
#   sayfa sayaçları (varsayılan) — .UzA0/rezerv okuma ölçümü
# Bütçe 160M (başarı-yolu uzarsa).
cd /home/z/my-project
TAG=v398z
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=160000000
export V373_KEYLOG=1
export V373_KLLO=139000000
export V373_KLHI=160000000
export V373_YAZRING=0
export V373_OKRING=0
export V373_IMGRING=2000000
export V373_IMGFILTLO=0x10097000
export V373_IMGFILTHI=0x10505000
export V373_HEAPRING=0
export V373_RINGEIP=0
export V373_TRACE_FROM=0
export V373_TRACEREG=0
export V373_ZFLO=139700000
export V373_ZFHI=141320000
export V373_ZFPF=1
export V373_TAG=$TAG
echo "KOŞU: $TAG — ZF-force $V373_ZFLO-$V373_ZFHI (ZFPF+ZFLO) img=.UzA0 $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "ZFPF:|Bitti:|OLAY|FETCH|img-okuma" work/v379/log/$TAG.log | head -12
