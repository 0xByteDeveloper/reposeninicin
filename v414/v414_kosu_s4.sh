#!/bin/bash
# V414s4: SING BYPASS AYNASI (Görev 2+4 birleşik — Δk_sing tutarlı-durum).
# v414_3a: SING hüküm anahtarı 0x8128c1fc @#141,307,683'te oluşur; verdict
# kullanımı #141,307,692 (xor edx,ebx). Pencere (141307683,141307692) arası
# EBX'e dokunulmuyor. REGPATCH: EBX ^= Δk_sing=0x862a063d @#141,307,685
# → k=0x0702c7c1 (tasarım) → delta=0xf3d98eb0 → iniş 0x105229b9+0xf3d98eb0
# = 0x042bb869 (el-sıkışma). NtRaiseHardError HİÇ OLMAMALI.
# MOB k4 aynası: minihost ret → NULL dönüş → yapısal tavanın SING kanıtı.
cd /home/z/my-project
TAG=v414s4
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=141400000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_REGPATCH=EBX:0x862a063d@141307685
export V373_TRACE_FROM=141290000
export V373_TRACEREG=1
export V373_TRACE_MAX=180000
export V373_KEYLOG=1
export V373_KLLO=141200000
export V373_KLHI=141400000
export V373_EIPS=0x10ba125b,0x10ba127e,0x042bb869
export V373_EIPSLO=141200000
export V373_EIPSHI=141400000
export V373_EIPLOGMAX=20000
export V373_YAZPLO=141200000
export V373_YAZPHI=141400000
export V373_YAZRING=300000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING Δk bypass aynası $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|Bitti|REGPATCH|EIPS|KEYLOG" work/v393/log/$TAG.log | tail -8
