#!/bin/bash
# V421-5: SING İZ-UFKU AYNASI — MOB 4M başarısının SING karşılığı.
# Kapı #141.307.785 (NtRaiseHardError "File corrupted!") SONRASI faz:
# #141.307.785 → #142.988.310 (FETCH-UNMAPPED 0x00003000 kontrol kaybı)
# ≈ 1,68M talimat HİÇ İZLENMEDİ (v414s3: yalnız kapı-öncesi 215k iz).
# TRACE_FROM=141.3M (kapı dahil) · TRACE_MAX=1,8M (bütçe sonuna dek)
# · KEYLOG/YAZP kapı-öncesi 300k + post-gate tam pencere.
# Hedef: post-OEP faza giriş (bölge üretimi? epilogue? yeni faz?).
cd /home/z/my-project
TAG=v421s5
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=143100000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=141300000
export V373_TRACE_MAX=1800000
export V373_KEYLOG=1
export V373_KLLO=141000000
export V373_KLHI=143100000
export V373_YAZPLO=141000000
export V373_YAZPHI=143100000
export V373_YAZRING=600000
export V373_OKRING=600000
export V373_TAG=$TAG
echo "KOSU: $TAG — SING iz-ufku aynası (post-gate faz) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|Bitti|KEYLOG|TAM İZ|crash" work/v393/log/$TAG.log | tail -8
