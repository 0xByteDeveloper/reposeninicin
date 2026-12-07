#!/bin/bash
# V429-2f BATCH-2: F örnekleme — EAX ekseni + ek ECX probları.
# (batch-1: kontrol ✓ b118 birebir · ECX=0 yaban · bit0 bekliyor)
cd /home/z/my-project
mkdir -p work/v393/log

kosu () {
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

# batch-1'in bitmesini bekle (v429f3 süreci)
while pgrep -f "V373_TAG=v429f3" > /dev/null 2>&1 || pgrep -f "scripts/v373_diff.py" > /dev/null 2>&1 && ! ls work/v393/v429f3_son_yazma.json >/dev/null 2>&1; do
  sleep 20
done
sleep 5

kosu v429f4 0x1062501b 0xc47251fc     # EAX=b117 gerçek-sonu (taban+boyut TAM) — EAX düzeltme testi
kosu v429f5 0x10624ffb 0x447251fc     # ECX bit30 çevir
kosu v429f6 0x10624ffb 0x12345678     # ECX keyfî
echo "BATCH-2 TAMAM $(date +%H:%M:%S)"
