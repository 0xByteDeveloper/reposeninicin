#!/bin/bash
# V411k1: KASKAD HARİTASI (Görev 1) — süpürme-sonrası fazın tam envanteri.
# CRCFETCH [120.4M+]: M2 okuyucu 0x10b77b24 + M2 tablo-okuyucu 0x10b77b33 +
# M3 okuyucu 0x105824db + M3 tablo-okuyucu 0x105824ee → kaskadın VERİ BÖLGE
# LİSTESİ (bayt-okuma adresleri + değerler; tablo-okuma adresi motora sınıflandırır:
# 0x10780a9c+idx*4 = M2, 0x10572628+idx*4 = M3). YAZP [120.4M, 145M]: TÜM yazmalar
# → SONUÇ HEDEFLERİ (CRCWRITE2 — motor sonucunun yazıldığı adres+EIP; değeri
# CRCFETCH baytlarından yeniden hesaplayıp yazmayla eşleştirerek bulunur).
# Bütçe 145M: kaskadın 24.5M talimatı daha.
cd /home/z/my-project
TAG=v411k1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=145000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_SNAPFROM=120400000
export V373_SNAPSTEP=250000
export V373_CRCWRITE=0x106141e9
export V373_CRCFETCH=0x10b77b24,0x10b77b33,0x105824db,0x105824ee
export V373_CRCFETCHLO=120400000
export V373_YAZPLO=120400000
export V373_YAZPHI=145000000
export V373_YAZRING=200000
export V373_TAG=$TAG
echo "KOŞU: $TAG — kaskad haritası (bütçe 145M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "CRCFETCH|CRCWRITE|YAZ-PENCERE|Bitti" work/v393/log/$TAG.log | tail -6
