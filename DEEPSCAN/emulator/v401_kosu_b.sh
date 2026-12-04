#!/bin/bash
# V401b: SING TAM KOŞU — SING'İN KENDİ DEĞER-AKIŞI (Görev 4 — kullanıcı önceliği)
# (a) EIPS 0x10b79f4d (süpürme-çıkış mağazası: eax=segment-CRC, edi=hücre) TAM KOŞU
#     → SING'in TÜM segment CRC'leri + her segmentte yazmaç anlık görüntüsü
#     (MOB'un 49/49 izdüşümü: init=0? segment yapısı? anahtar evrimi?)
# (b) keylog [131M, 141.32M] → süpürme-sonu anahtar kaderi + zehir k_sing
# (c) cmp-günlüğü [139.7M, 141.31M] (tam yazmaç anlık görüntüleriyle) → SING verdict
#     cmp avı: MOB formülü ~rol1((w^k)-C) ile eşleşen cmp imm32 → w_sing/C/S sabitleri
# (d) img-ring boyut-filtreli (IMGSZ=1) → SING süpürme dizisi → SING segment tablosu
# (e) İMGDUMPFULL 500000 (süpürme-öncesi) + 140500000 (verdict-öncesi) → içerik-farkı
cd /home/z/my-project
TAG=v401b
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=141400000
export V373_KEYLOG=1
export V373_KLLO=131000000
export V373_KLHI=141320000
export V373_CMPLO=139700000
export V373_CMPHI=141310000
export V373_EIPS=0x10b79f4d
export V373_EIPSLO=500000
export V373_EIPSHI=132500000
export V373_EIPLOGMAX=40000
export V373_IMGRING=8500000
export V373_IMGFILTLO=0x10000000
export V373_IMGFILTHI=0x10bf9000
export V373_IMGSZ=1
export V373_YAZRING=0
export V373_OKRING=0
export V373_RINGEIP=0
export V373_HEAPRING=0
export V373_IMGDUMPFULL=500000,140500000
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING değer-akışı (EIPS + keylog + cmp + img-ring) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "EIPS:|img-ring|İMGDUMPFULL|KEYLOG|cmp/test|KOŞU-SONU|OLAY|crash|IAT dolduruldu" work/v379/log/$TAG.log | head -16
