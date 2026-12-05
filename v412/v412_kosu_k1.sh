#!/bin/bash
# V412k1: FILE-CORRUPTED TETİKLEYİCİSİ (Görev 1) — karar penceresinin tam yazmaç izi.
# V411 bulgusu: M2/M3 birikimleri 0 (GEÇTİ) → tetikleyici #128,121,357-#128,141,565
# arası ~20k talimatta. Bu koşu:
#   - TRACEREG: #128,120,800'den itibaren 22.500 talimat TAM YAZMAÇ izi (karar penceresi)
#   - NAMELOG: LoadLibraryA dize argümanı dökümü (user32 hipotezi kanıtı)
#   - MODREAD: sahte-modül okumaları (user32 ihracat yürüyüşü kanıtı)
#   - SNAP: #128.09M'den itibaren sık yığın anlık görüntüleri (dize çözme tamponları)
#   - YAZP: #128.0M+ tüm yığın yazımları
cd /home/z/my-project
TAG=v412k1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=129000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_SNAPFROM=128090000
export V373_SNAPSTEP=2000
export V373_YAZPLO=128000000
export V373_YAZPHI=129000000
export V373_YAZRING=400000
export V376_NAMELOG=1
export V373_MODREAD=1
export V373_TRACE_FROM=128120800
export V373_TRACEREG=1
export V373_TRACE_MAX=22500
export V373_TAG=$TAG
echo "KOŞU: $TAG — tetikleyici izi (bütçe 129M, doğal bitiş) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|Bitti|NAMELOG|MODREAD|TAM İZ" work/v393/log/$TAG.log | tail -8
