#!/bin/bash
# V428-1: b118 ÖNGÖRÜ TESTİ — ikinci kez ÇİFT EKSEN KESİN (denklem + yasa).
# V427-1D keşfi: b118 yürüyüş-başı @#100.288.070 (v427u1 izinde görüldü),
# taban 0x107763e3, 13.626 bayt, statik crc 0x66daaff7 (KESİN — yasa),
# commit @#100.506.091 (KESİN — Y362 denklemi: baş + 16×boyut + 5
#   = 100.288.070 + 16×13.626 + 5 = 100.288.070 + 218.016 + 5).
# TRACE_FROM=100.2M: v427u1 iziyle 100.2M-100.4M çakışması (ham-iz determinizm
# çapası — .gz öneki satır-satır) + b117 commit sonu + ÜRETİCİ BOŞLUĞU
# (100.248.576→100.288.070 — V428-2 malzemesi) + b118 yürüyüşü + commiti
# + b119 yürüyüş-başı (beklenen ~#100.545.6xx — +39,5K örüntüsü) → iz ~400K satır.
# Bütçe 100.6M = commit + 94K pay.
# Çapalar: v428u1 olay günlükleri ↔ v427u1 (yazma/okuma/rdtsc/keylog) önek birebir
# + ham iz örtüşme satırları birebir (ilk kez ikili katman).
cd /home/z/my-project
TAG=v428u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=100600000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=100200000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=100600000
export V373_YAZPLO=0
export V373_YAZPHI=100600000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b118 testi (bütçe 100,6M, iz #100,2M'den) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
