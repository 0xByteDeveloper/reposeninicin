#!/bin/bash
# V401f: MOB VERDICT-GEÇİŞ DENEYİ (Görev 3 — KAPI AÇILIYOR MU?)
# Zehir-doğum formülü (v401e + v399b halkasından TAM çözüldü):
#   EBX_final = EBX_yürüyüş ⊕ (rol2([0x10615b67] ⊕ EBX_yürüyüş) + 1)
#   0xf3faa6e0 = 0xf3abe4f8 ⊕ (rol2(0x33bfb47d ⊕ 0xf3abe4f8)+1)  ✓ birebir
# YAMA: [0x10615b67] = 0x1137732f (orijinal 0x33bfb47d) @insn 128,000,000
#   (süpürme-bitiş #120,489,888'den SONRA, yürüyüş-okuma #128,066,646'dan ÖNCE —
#   süpürme orijinal baytları okur → akış değişmez; yalnız son karıştırma adımı
#   yamalı değeri okur → EBX = 0x79d9bb98 = TASARIM ANAHTARI)
# BEKLENTİ: verdict cmp EŞİTLİK → MessageBoxW YOK → OK-yolu → bölüm deşifresi!
# KANALLAR: EIPS (doğum-yazıcı + verdict zinciri) · keylog · img2 filtresiz ·
#   İMGDUMPFULL 129M + 135M (OK-yolu sonrası imaj — DEŞİFRE BÖLÜMLERİ!)
cd /home/z/my-project
TAG=v401f
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=160000000
export V373_PATCH=0x10615b67:0x1137732f@128000000
export V373_EIPS=0x106abd42,0x1060b378,0x10bee879,0x1077055a,0x106141e9
export V373_EIPSLO=120000000
export V373_EIPSHI=160000000
export V373_EIPLOGMAX=60000
export V373_KEYLOG=1
export V373_KLLO=127900000
export V373_KLHI=160000000
export V373_IMGRING2=400000
export V373_IMGFILT2LO=0x10000000
export V373_IMGFILT2HI=0x10c03000
export V373_IMGDUMPFULL=129000000,135000000
export V373_IMGRING=0
export V373_YAZRING=0
export V373_OKRING=0
export V373_RINGEIP=1
export V373_HEAPRING=0
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — VERDICT-GEÇİŞ DENEYİ (kapı açılışı) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "PATCH|EIPS:|KEYLOG|İMGDUMPFULL|OLAY|crash|KOŞU-SONU|OEP" work/v378/log/$TAG.log | head -14
