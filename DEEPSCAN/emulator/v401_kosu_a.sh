#!/bin/bash
# V401a: MOB TAM KOŞU — KESİN SEGMENT TABLOSU + KARIŞIM CEBİRİ + İÇERİK-FARKI
# Görev 1: boyut-filtreli img-ring (V373_IMGSZ=1 → yalnız bayt-okumalar) tam imaj
#   [0x10000000,0x10c03000) → süpürme dizisi bayt-düzeyinde → kesin segment
#   sınırları + kapsam-delikleri (159-bayt IAT deliğinin KESİN bayt-kümesi).
# Görev 2 (karışım cebiri): EIPS 0x106141e9 (segment-CRC mağazası: ecx=CRC, ebp=hücre)
#   + 0x10b51143 (segment-başı: eax=start, edx=len — V377 listesiyle çapraz) TAM KOŞU
#   → her segmentte (CRC, EBX-anahtar) → segment→anahtar karışım cebiri.
# Görev 3 (içerik-farkı): İMGDUMPFULL 500000 (süpürme-öncesi) + 123180000 (kapı-sonrası)
#   + 127900000 (karıştırma-öncesi) → bellek ↔ dosya farkı = zehir-aday baytlar;
#   RETARDLOG → .retard1'e TÜM yazmalar (32-bit + 64-bit HG kapıları!).
#   img-ring2 [0x10780a9c,0x10b82941) eip'li → 291-iterasyon karıştırma-döngüsü okumaları.
# keylog: v400b'den (determinizm) — bu koşuda kapalı.
cd /home/z/my-project
TAG=v401a
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128300000
export V373_KEYLOG=0
export V373_YAZRING=0
export V373_OKRING=0
export V373_RINGEIP=0
export V373_HEAPRING=0
export V373_EIPS=0x106141e9,0x10b51143,0x1060b378,0x10bee879,0x1077055a,0x106abd42
export V373_EIPSLO=500000
export V373_EIPSHI=128300000
export V373_EIPLOGMAX=60000
export V373_IMGRING=8000000
export V373_IMGFILTLO=0x10000000
export V373_IMGFILTHI=0x10c03000
export V373_IMGSZ=1
export V373_IMGRING2=300000
export V373_IMGFILT2LO=0x10780a9c
export V373_IMGFILT2HI=0x10b82941
export V373_IMGDUMPFULL=500000,123180000,127900000
export V373_RETARDLOG=1
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — MOB kesin segment tablosu + karışım cebiri + içerik-farkı $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "EIPS:|img-ring|İMGDUMPFULL|RETARD|KOŞU-SONU|OLAY: MessageBoxW|crash|IAT dolduruldu" work/v378/log/$TAG.log | head -16
