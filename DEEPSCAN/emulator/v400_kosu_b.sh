#!/bin/bash
# V400b: MOB TAM KOŞU — ÖZET KUYRUĞU değer-akışı (Görev 2) + zehir doğum-zinciri
# Hedef: (a) süpürme kuyruğunda (#120.33-120.45M) EIPS ile zincir durumu (ecx) son
#   değerleri; (b) yaz-pencere (#120.38-120.60M) ile özet sonucunun SAKLANDIĞI yer;
#   (c) keylog [120.3M,128.2M] ile EBX akışı — V377'nin açık sorusu "ilk zehirli
#   girdinin kaynağının kaynağı" (zehir k=0xf3faa6e0 doğum #128,066,654) süpürme
#   sonucuna değer-düzeyinde bağlanır; (d) verdict zinciri siteleri (Y74:
#   0x1060b378/0x10bee879/0x1077055a/0x106abd42) aynı pencerede kancalanır.
#   heap-ring: imaj+yığın dışı yazmalar koşu-boyu (özet saklama + anahtar malzemesi).
cd /home/z/my-project
TAG=v400b
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V373_KEYLOG=1
export V373_KLLO=120300000
export V373_KLHI=128200000
export V373_EIPS=0x10721d6d,0x105813c2,0x105813c5,0x105813c7,0x105813cb,0x1060b378,0x10bee879,0x1077055a,0x106abd42
export V373_EIPSLO=120330000
export V373_EIPSHI=128200000
export V373_EIPLOGMAX=60000
export V373_YAZRING=0
export V373_OKRING=0
export V373_RINGEIP=0
export V373_HEAPRING=2000000
export V373_YAZPLO=120380000
export V373_YAZPHI=120600000
export V373_IMGRING=0
export V373_IMGRING2=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — MOB özet-kuyruğu EIPS + yaz-pencere + geniş keylog $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "EIPS:|KEYLOG|yaz-pencere|heap|KOŞU-SONU|OLAY: MessageBoxW|crash" work/v378/log/$TAG.log | head -14
