#!/bin/bash
# V379a: ENJEKTÖR EL-SIKIŞMA SİMÜLASYONU — mini-host (ret) denemesi.
# Konfig: v378b ile aynı (REGPATCH Δk @#128,066,700 → verdict doğal geçer)
#         + V373_MINIHOST=0x042bb869 (sayfa eşle + ret doldur)
#         + MODREAD + SHIMLOG (el-sıkışma sonrası tembel çözümleme izi)
# Soru: DLL el-sıkışmadan SONRA ne yapar? ret'i kabul edip akışına devam mı eder,
#       yeni çözümleme tetikler mi, yoksa anında çöker mi (protokol beklentisi)?
cd /home/z/my-project
TAG=v379a
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=128300000
export V373_KEYLOG=1
export V373_KLLO=128090000
export V373_KLHI=129000000
export V373_EIPS=0x042bb869
export V373_EIPSLO=128000000
export V373_EIPSHI=129000000
export V373_EIPLOGMAX=30000
export V376_KLO=128066000
export V376_KHI=129000000
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_MINIHOST=0x042bb869
export V373_MODREAD=1
export V373_SHIMLOG=1
export V373_TAG=$TAG
echo "KOŞU: $TAG — mini-host el-sıkışma simülasyonu (ret dolu sayfa @0x042bb869)"
python3 scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "MINIHOST|REGPATCH|KEYLOG|OLAY ÖZETİ|bitti:|crash|MessageBox|KOŞU-SONU|MODREAD|SHIMLOG" work/v379/log/$TAG.log | head -14
