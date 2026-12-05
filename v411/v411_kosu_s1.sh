#!/bin/bash
# V411s1: SING SÜPÜRME-BÖLGE HARİTASI (Görev 3 kapanışı).
# Bilinen: SING motoru okuyucu 0x1076e177 (tablo 0x10bc4210, maske 0x384a30e7,
# EAX=durum, ECX=işaretçi, EDX=geri-sayaç). Geçişler #446k-559k / #895k-899k /
# #1.37M-1.45M. Kanallar: CRCFETCH=0x1076e177 [0, 2M] (tüm motor veri-okumaları
# + değerler + yazmaçlar) · YAZP [0, 2M] (tüm yazmalar → sonuç hedefleri).
# Amaç: (a) SING'in süpürme bölge listesi (adres aralıkları); (b) sonuç yazım
# EIP'leri; (c) tanımlayıcı adayı [0x10ae344f+) 76 çiftinin ROLÜ — bölge
# tanımlayıcısı mu anahtar çizelgesi mi: bölge sayısı/uzunlukları ile eşleşme.
cd /home/z/my-project
TAG=v411s1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=5000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_CRCFETCH=0x1076e177,0x106ff6a6,0x10b44055
export V373_CRCFETCHLO=0
export V373_CRCFETCHHI=5000000
export V373_YAZPLO=100000
export V373_YAZPHI=5000000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING bölge haritası (bütçe 5M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "CRCFETCH|YAZ-PENCERE|Bitti" work/v393/log/$TAG.log | tail -4
