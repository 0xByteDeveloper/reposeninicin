#!/bin/bash
# V429-2f: AMPİRİK F-ÖRNEKLEME — üretici F(crc, son-işaretçi) tersine çevirme.
# REGPIN ile b117 commit satırında (insn 100.248.576) EAX/ECX sabitlenir;
# koşu boşluk sonuna dek (bütçe 100.288.060) sürer; çıktılar
# {TAG}_son_yazma.json içindeki sabit dizinli malzeme yazmalarından okunur:
#   dizin 1492 → boyut · 1566 → crc · 1726 → taban (yuva 0x2f7b58)
# Batch 1: kontrol (doğal girdiler → b118 beklenir) + 2 varyasyon.
cd /home/z/my-project
mkdir -p work/v393/log

kosu () {   # $1=TAG $2=EAX $3=ECX
  TAG=$1; EAXV=$2; ECXV=$3
  echo "KOSU: $TAG EAX=$EAXV ECX=$ECXV $(date +%H:%M:%S)"
  V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll \
  V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll \
  V373_OUTDIR=/home/z/my-project/work/v393 \
  V372_BUDGET=100288060 \
  V373_MINIHOST=0x042bb869 \
  V373_REGPIN="EAX@100248576=$EAXV,ECX@100248576=$ECXV" \
  V373_KEYLOG=0 \
  V373_TAG=$TAG \
  /home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
  echo "  bitti ($?) $(date +%H:%M:%S)"
}

kosu v429f1 0x10624ffb 0xc47251fc     # KONTROL: doğal girdi → b118 çıkmalı
kosu v429f2 0x10624ffb 0x00000000     # ECX=0 probu
kosu v429f3 0x10624ffb 0xc47251fd     # ECX bit0 çevir
echo "BATCH-1 TAMAM $(date +%H:%M:%S)"
