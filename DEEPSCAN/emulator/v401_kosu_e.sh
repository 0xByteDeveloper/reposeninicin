#!/bin/bash
# V401e: MOB FAZ-A KARIŞTIRMASI — zehir-doğum (#128,059-128,066M) okuma yakalama.
# Bilinen: zehir 0xf3faa6e0 #128,066,654'te doğuyor (yazıcı 0x106abd42); anahtar
# süpürmede sabit (0xef340745), kapılar imaja yazmıyor, imaj = dosya. SORU: faz-A
# karıştırması HANGİ baytları okuyor? (v401a'nın img2 filtresi bu pencereyi KAÇIRDI)
# KANAL: img_rd2 FİLTRESİZ (tüm imaj) max=400K → halka kuyruğu = süpürme-sonu +
# kontrol-kümesi + tüketim + tekrarlar + FAZ-A + hash2 + 291-döngü okumaları (eip'li);
# EIPS verdict zinciri + zehir-yazıcı (41 kez, tam yazmaçlarla);
# keylog [127.9M, 128.2M] — faz-A EBX evrimi + zehir doğum zinciri.
cd /home/z/my-project
TAG=v401e
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128300000
export V373_EIPS=0x1060b378,0x10bee879,0x1077055a,0x106abd42
export V373_EIPSLO=120000000
export V373_EIPSHI=128300000
export V373_EIPLOGMAX=60000
export V373_KEYLOG=1
export V373_KLLO=127900000
export V373_KLHI=128200000
export V373_IMGRING2=400000
export V373_IMGFILT2LO=0x10000000
export V373_IMGFILT2HI=0x10c03000
export V373_IMGRING=0
export V373_YAZRING=0
export V373_OKRING=0
export V373_RINGEIP=0
export V373_HEAPRING=0
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — MOB faz-A karıştırma okuma yakalama (filtresiz halka) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "EIPS:|İKİNCİ img-ring|KEYLOG|OLAY: MessageBoxW|crash|KOŞU-SONU" work/v378/log/$TAG.log | head -8
