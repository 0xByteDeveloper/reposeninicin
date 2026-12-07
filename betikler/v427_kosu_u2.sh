#!/bin/bash
# V427-4: SING VM PROLOG SEMANTİĞİ — iz-Genişletilmiş koşu (v427u2).
# V421s5 yalnız yazma günlüğü yakaladı (#139,66M-#141,3M VM penceresi);
# yazmaç izi YOKTU (TRACE_FROM=141,3M — kapı sonrası). Bu koşu:
#   TRACE_FROM=139,660,000 → VM iç çevrim (dispatch 0x1053b70b) YAZMAÇLI
#   TRACE_MAX=1,700,000 → #141,36M'e dek (kapı #141,307,785 dahil)
# Çapalar (v421s5 ile birebir beklenir):
#   - keylog: KLLO=141M (v421s5 ile aynı pencere) → 7.657 giriş
#   - olay_yazma: YAZP 141M-143,1M + ring 600K → kapı anı dökümü
#   - kapı olayı: NtRaiseHardError @#141,307,785 aynı mesaj
# Kampanya pozitif kontrolü (819 adım TAM) SING motor soyunu doğruladı.
cd /home/z/my-project
TAG=v427u2
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=143100000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=139660000
export V373_TRACE_MAX=1700000
export V373_KEYLOG=1
export V373_KLLO=141000000
export V373_KLHI=143100000
export V373_YAZPLO=141000000
export V373_YAZPHI=143100000
export V373_YAZRING=600000
export V373_OKRING=600000
export V373_TAG=$TAG
echo "KOSU: $TAG — SING VM prolog izi (bütçe 143,1M, iz #139,66M'den) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "OLAY|KEYLOG|TAM İZ|crash|Bitti" work/v393/log/$TAG.log | tail -8
