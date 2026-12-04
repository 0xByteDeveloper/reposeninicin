#!/bin/bash
# V403d: MİNİ-HOST İŞ-LİSTESİ İŞARETÇİLERİ (Görev 4 — T-tablosu sondası canlı dalga)
# Yeni bulgu: el-sıkışma anında iş-listesinde [EDI+4]=0x106c4817, [EDI+8]=0x106e4c96
# (imaj-içi, hiç yürütülmemiş DOĞAL fonksiyonlar; 0x106c4817'in 0x104=260 bayt
# çerçevesi GMFNW nSize ile aynı). v388'in 43 senaryosunda YOK — yeni köşe.
# Konfig: v402c kanal env'i (REGPATCH Δk @#128,066,700 → verdict geçer → el-sıkışma)
# + V388_HOST sürücüsü + V403 senaryo-bazlı yazmaç override (eax/esi/edi/edx).
cd /home/z/my-project
TAG=v403d
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=140000000
export V373_KEYLOG=1
export V373_KLLO=128090000
export V373_KLHI=999999999
export V373_EIPS=0x042bb869,0x106c4817,0x106e4c96
export V373_EIPSLO=128000000
export V373_EIPSHI=999999999
export V373_EIPLOGMAX=30000
export V373_YAZRING=100000
export V373_OKRING=100000
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_MINIHOST=0x042bb869
export V373_MODREAD=1
export V373_SHIMLOG=1
export V373_RAWRING=1
export V388_HOST=1
export V388_HOSTBUTCE=60000
export V388_SURE=5
export V388_SENARYOLAR=/home/z/my-project/scripts/v403_host_senaryolar.json
export V373_TAG=$TAG
echo "KOŞU: $TAG — iş-listesi işaretçisi senaryoları (8 senaryo) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "MİNİ-HOST|V388|EL-SIKIŞMA|REGPATCH|crash|KOŞU-SONU" work/v378/log/$TAG.log | head -30
