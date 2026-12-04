#!/bin/bash
# V403b: YOL-DUYARLILIK KOŞUSU (Görev 3 — çevre-hipotezi testi)
# Hipotez: GMFNW'nin döndürdüğü SAHTE yol ("C:\game\metin2-mobware-v3.dll")
# şablon-imleci (zincir tohumu 0x10615fe0) hesabına giriyorsa, yol değişince
# tohum → akış-baytları → verdict anahtarı KAYAR.
# Deney: V370_PATH ile TEK bayt değişimi ('v'→'w' — uzunluk aynı, içerik farkı:
# "...mobware-w3.dll"). Kanallar v403a ile BİREBİR → fark analizi kesin.
# BEKLENTİ (çevre-hipotezi yanlışsa): tüm kanallar v403a ile bayt-bayt aynı.
# BEKLENTİ (doğruysa): fark GMFNW-2 sonrası ilk path işlemede belirir.
cd /home/z/my-project
TAG=v403b
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V370_PATH='C:\game\metin2-mobware-w3.dll'
export V373_RRLO=127400000
export V373_RRHI=128100000
export V373_RRMAX=800000
export V373_EIPS=0x10732c2a,0x106abd42,0x1058d8f7,0x10bca97f
export V373_EIPSLO=127400000
export V373_EIPSHI=128100000
export V373_EIPLOGMAX=200000
export V373_KEYLOG=1
export V373_KLLO=120400000
export V373_KLHI=128200000
export V373_IMGRING2=500000
export V373_IMGFILT2LO=0x10000000
export V373_IMGFILT2HI=0x10c03000
export V373_IMGRING=0
export V373_YAZRING=1500000
export V373_OKRING=1500000
export V373_RINGEIP=1
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — yol-duyarlılık (V370_PATH=mobware-w3) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "REGRING|EIPS:|KEYLOG|OLAY|crash|bitti:|GMFNW|GetModuleFileName" work/v378/log/$TAG.log | head -14
