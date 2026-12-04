#!/bin/bash
# V401c: MOB NEDENSELLİK SONDASI — seg137 (PE bölüm-tablosu segmenti) 1-bayt yama.
# Hipotez zinciri: (a) imaj hiç değişmiyor (3 döküm birebir) → anahtar = statik
#   içerik fonksiyonu; (b) EBX süpürme boyunca sabit → CRC'ler süpürme-içi anahtara
#   karışmıyor; (c) ANAHTAR SORUSU: seg137 CRC'si anahtara giriyor mu?
# Sonda: ".retard0" adının son baytı '0'→'X' (VA 0x1000019c dword'u
#   0x30647261→0x58647261) @insn 500.000 (süpürme-öncesi).
# ÖLÇÜM: (1) EIPS 0x106141e9 → seg137 makine-CRC'si öngörülen δ ile değişti mi?
#   (2) EIPS verdict zinciri → son anahtar değişti mi? Δanahtar ↔ δCRC → transfer
#   fonksiyonu (XOR-doğrusalsa: verdict-geçiş yaması hesaplanabilir!)
# KANAL: EIPS (5 site) + keylog [120.3M,128.2M] (v400b ile fark = yama etkisi).
cd /home/z/my-project
TAG=v401c
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128300000
export V373_PATCH=0x1000019c:0x58647261@500000
export V373_EIPS=0x106141e9,0x1060b378,0x10bee879,0x1077055a,0x106abd42
export V373_EIPSLO=500000
export V373_EIPSHI=128300000
export V373_EIPLOGMAX=60000
export V373_KEYLOG=1
export V373_KLLO=120300000
export V373_KLHI=128200000
export V373_IMGRING=0
export V373_IMGRING2=0
export V373_YAZRING=0
export V373_OKRING=0
export V373_RINGEIP=0
export V373_HEAPRING=0
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — MOB nedensellik sondası (seg137 1-bayt yama) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "PATCH|EIPS:|KEYLOG|OLAY: MessageBoxW|crash|KOŞU-SONU" work/v378/log/$TAG.log | head -10
