#!/bin/bash
# V402c: REGPATCH OK-YOLU İZLEME — host el-sıkışma tavanının haritası (Görev 4).
# V378-b'nin kanıtlı konfigi: REGPATCH EBX⊕=Δk(0x8a231d78) @#128,066,700
#   (doğum #128,066,654'ten sonra, verdict dispatch #128,096,440-463'ten önce)
#   → verdict doğal geçer → OK-yolu → dispatch VIP=0x042bb869 (HOST, imaj dışı)
#   → FETCH-UNMAPPED (yapısal tavan — DLL-tek-başına emülasyon).
# KANALLAR (OK-yolu #128,066,700 → #128,096,46x ≈ 30K talimat):
#   EIPS 0x106abd42 (doğum — doğal değerlerle) + 0x1058d8f7 (verdict dispatch çekirdeği)
#        + 0x10bca97f (doğum-sonrası iş-listesi handler girişi)
#   keylog [128,06M,128,2M] + ring (crash dökümü = OK-yolunun son 120K talimatı!)
#   MODREAD + SHIMLOG + NAMELOG (OK-yolunda API/modül etkinliği var mı?)
#   img2 filtresiz (OK-yolu okumaları) + YAZRING/OKRING (yığın)
cd /home/z/my-project
TAG=v402c
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=135000000
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_EIPS=0x106abd42,0x1058d8f7,0x10bca97f
export V373_EIPSLO=128050000
export V373_EIPSHI=135000000
export V373_EIPLOGMAX=60000
export V373_KEYLOG=1
export V373_KLLO=128050000
export V373_KLHI=128200000
export V373_CMPLO=128090000
export V373_CMPHI=128100000
export V373_IMGRING2=400000
export V373_IMGFILT2LO=0x10000000
export V373_IMGFILT2HI=0x10c03000
export V373_IMGRING=0
export V373_YAZRING=200000
export V373_OKRING=200000
export V373_RINGEIP=1
export V373_MODREAD=1
export V373_SHIMLOG=1
export V376_NAMELOG=1
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — REGPATCH OK-yolu haritası (verdict→el-sıkışma) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "REGPATCH|EIPS:|KEYLOG|OLAY|crash|bitti:|MODREAD|SHIMLOG" work/v378/log/$TAG.log | head -14
