#!/bin/bash
# V429-1: b119 ÖNGÖRÜ TESTİ — üçüncü çift-eksen-kesin + ZİNCİR denklemi üçlüsü.
# V428-1D keşfi: b119 yürüyüş-başı @#100.545.585 (v428u1 izinde görüldü),
# taban 0x105bf081, 31.040 bayt, statik crc 0x1de9e7e4 (KESİN — öz-checksum
# yasası), commit @#101.042.230 (KESİN — Y362 denklemi: baş + 16×boyut + 5
#   = 100.545.585 + 16×31.040 + 5 = 100.545.585 + 496.640 + 5).
# ZİNCİR denklemi üçlüsü (Y372): b116→b117→b118→b119 boşlukları +39.494:
#   b118 commit 100.506.091 + 39.494 = 100.545.585 = b119 yürüyüş-başı ✓
# TRACE_FROM=100.5M: v428u1 iziyle 100.5M-100.6M çakışması (ham-iz determinizm
# çapası #3 — .gz bandı satır-satır) + b118 commit kuyruğu + ÜRETİCİ
# BOŞLUĞU #2 (100.506.091→100.545.585 — V429-2 malzemesi) + b119 yürüyüşü
# (31.040 bayt × 16 = 496.640 talimat) + commiti + b120 yürüyüş-başı
# (zincir öngörüsü: 101.042.230 + 39.494 = 101.081.724) → iz ~650K satır.
# Bütçe 101.15M = b120-başı + ~68K pay.
# Çapalar: v429u1 olay günlükleri ↔ v428u1 (yazma/okuma/rdtsc/keylog) önek
# birebir + ham iz örtüşme bandı [100.5M, 100.6M] satır-satır (üçüncü kez).
cd /home/z/my-project
TAG=v429u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=101150000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=100500000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=101150000
export V373_YAZPLO=0
export V373_YAZPHI=101150000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b119 testi (bütçe 101,15M, iz #100,5M'den) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
