#!/bin/bash
# V378a: ANAHTAR-SAPTIRMA DENEYİ + kör pencere girdi haritası
# MEMPATCH: walk'ın ilk girdisi [0x10615f1e] ^= 0x01 @#128,057,000
#   → verdict anahtarı DEĞİŞİR (deterministik) → EBP@verdict gözle:
#     - EBP sabit + T değişti → hedef EBP+g(T_yeni) (H-B: EBP anahtar-bağımsız)
#     - hedef yine 0x106da258 → EBP anahtarla birlikte-eviriyor (H-A: pre-load var)
# KDF penceresi #123,230,000-#128,070,000: kontroller-sonrası → walk-öncesi
#   anahtar beslemelerinin TAM haritası (zehir-girdi avı, Görev 1)
cd /home/z/my-project
TAG=v378a
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128250000
export V373_KEYLOG=1
export V373_KLLO=123200000
export V373_KLHI=128250000
export V373_EIPS=0x1060b356,0x1077055c,0x10bca98a,0x10615b63
export V373_EIPSLO=123000000
export V373_EIPSHI=128250000
export V373_EIPLOGMAX=30000
export V376_KLO=123230000
export V376_KHI=128070000
export V373_MEMPATCH=0x10615f1e:0x01@128057000
export V373_TAG=$TAG
echo "KOŞU: $TAG — MEMPATCH anahtar-saptırma + kör pencere KDF (bütçe 128.25M)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "MEMPATCH|KEYLOG|EIPS:|KDF|OLAY ÖZETİ|VFORCE|bitti:|crash|KOŞU-SONU" work/v378/log/$TAG.log | head -12
