#!/bin/bash
# V377a: MOB bütünlük kontrol kümesinin DERİN izi (#123,21M-#123,23M)
# Amaç (Görev 2): 5+ kontrolün işlenenleri, hash karışma noktası, ilk zehirli güncelleme
cd /home/z/my-project
TAG=v377a
mkdir -p work/v377/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v377
export V372_BUDGET=123400000
export V373_TRACE_FROM=123210000
export V373_KEYLOG=1
export V373_KLLO=123000000
export V373_KLHI=123400000
export V373_EIPS=0x10be1192,0x105b8810,0x107352e4,0x10741c42,0x10b66d03,0x1055129c,0x10b8f6bb,0x1076243e,0x1056fc23,0x1077af2f,0x10bb70ac,0x10706702,0x105fddf4,0x1060b356,0x1077055c,0x1076bc3e,0x106df3c6,0x10bca98a,0x10b51143,0x106141e0
export V373_EIPSLO=123000000
export V373_EIPSHI=123400000
export V373_EIPLOGMAX=30000
export V373_VADDLOG=1
export V373_VLLO=123210000
export V373_VLHI=123240000
export V373_TAG=$TAG
echo "KOŞU: $TAG — kontrol kümesi derin iz (bütçe 123.4M)"
python3 scripts/v373_diff.py > work/v377/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "TAM İZ|KEYLOG|EIPS|OLAY ÖZETİ|VADDLOG" work/v377/log/$TAG.log | head -6
wc -l work/v377/${TAG}_tamiz.txt 2>/dev/null
