#!/bin/bash
# V413k2: MOB SÜPÜRME-FAZI PARAMETRE KAYNAĞI (Görev 4 — bölge 10-197).
# Soru: tanımlayıcı akış bölge-9'da tükenince, bölgeler 10-197'nin
# (taban, uzunluk) parametreleri nereden geliyor?
# Kanallar:
#   - IMGRING 6M + IMGSZ=1: TÜM 1-bayt imaj okumaları (NPZ) — bölge veri-okuma
#     yürüyüşleri + parametre-akış fetch'leri (adres coğrafyası ayırımı)
#   - KEYLOG [840k, 120.55M]: tüm EBX değişimleri (yazan EIP + ESI + EBP)
#     → süpürme-fazı anahtar evrimi + akış işaretçileri
#   - YAZP [840k, 120.55M] 2.5M: tüm yazmalar → taban-yazım imzası (SING aynası)
#   - TRACEREG #3,018,000+4000: bölge-10→11 geçiş örneği (parametre kurulum makinesi)
#   - CRCWRITE: 197 CRC + EAX=taban zaman çizelgesi (koşu-içi teyit)
cd /home/z/my-project
TAG=v413k2
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=120550000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_IMGRING=6000000
export V373_IMGSZ=1
export V373_KEYLOG=1
export V373_KLLO=840000
export V373_KLHI=120550000
export V373_CRCWRITE=0x106141e9
export V373_YAZPLO=840000
export V373_YAZPHI=120550000
export V373_YAZRING=2500000
export V373_TRACE_FROM=3018000
export V373_TRACEREG=1
export V373_TRACE_MAX=4000
export V373_TAG=$TAG
echo "KOŞU: $TAG — süpürme parametre kaynağı (bütçe 120.55M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "KEYLOG|IMG-OKUMA|imaj-okuma|TAM İZ|YAZ-PENCERE|Bitti|CRC-WRITE" work/v393/log/$TAG.log | tail -8
