#!/bin/bash
# V403e: GPWS-TANITICI TESTİ (Görev 3 — son canlı çevre kanalı)
# GPWS dönüşü 1 (genel shim) — gerçek süreçte HWINSTA tanıtıcısı (≠1) döner.
# Değer #128,029,240'ta ECX'e tüketildi (canlı kanal). Test: V403_GPWSRET=0x66
# (gerçekçi tanıtıcı değeri). BEKLENTİ (kanal anahtara giriyorsa): fark
# #128,029,240 sonrası; girMIYORSA: null-sonuç — çevre-hipotezi tamamen kapanır.
cd /home/z/my-project
TAG=v403e
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V403_GPWSRET=0x66
export V373_RRLO=127400000
export V373_RRHI=128100000
export V373_RRMAX=800000
export V373_EIPS=0x10732c2a,0x106abd42,0x1058d8f7,0x10bca97f
export V373_EIPSLO=127400000
export V373_EIPSHI=128100000
export V373_EIPLOGMAX=200000
export V373_KEYLOG=1
export V373_KLLO=120400000
export V373_KLHI=128200000
export V373_IMGRING2=500000
export V373_IMGFILT2LO=0x10000000
export V373_IMGFILT2HI=0x10c03000
export V373_IMGRING=0
export V373_YAZRING=1500000
export V373_OKRING=1500000
export V373_RINGEIP=1
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — GPWS tanıtıcı testi (dönüş 1→0x66) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|KEYLOG|bitti:" work/v378/log/$TAG.log | head -8
