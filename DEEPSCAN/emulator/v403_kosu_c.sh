#!/bin/bash
# V403c: YOL-UZUNLUK DUYARLILIK KOŞUSU (Görev 3 — çevre-hipotezinin ÖLÜMCÜL testi)
# Bulgu zinciri (v403a analizi):
#   - GMFNW yol TAMPU içeriği HİÇ okunmuyor (563K okuma kaydında 0) → içerik ölü
#   - GMFNW-2 DÖNÜŞ DEĞERİ (29 = yol uzunluğu) #127,477,386'da VM akışına giriyor
#     (yuvadan okunup [ESP+0x34]'e yazılıyor) → UZUNLUK CANLI kanal!
# Deney: V370_GMFN1=30 + V370_GMFN2=30 (yalnız dönüş değeri 29→30; tampon aynı)
# BEKLENTİ (uzunluk anahtar-soyuna giriyorsa): zincir tohumu/verdict anahtarı kayar
#   → v403a ile fark GMFNW-2 sonrası ilk tüketimde başlar
# BEKLENTİ (girmiyorsa): tüm kanallar v403a ile birebir (deterministik null-sonuç)
cd /home/z/my-project
TAG=v403c
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V370_GMFN1=30
export V370_GMFN2=30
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
echo "KOŞU: $TAG — yol-UZUNLUK duyarlılık (GMFNW dönüş 29→30) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|KEYLOG|REGRING|crash|bitti:" work/v378/log/$TAG.log | head -10
