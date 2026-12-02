#!/bin/bash
# V387-1b: V378M — C-KANALI TAM KOŞU + İMAJ-BÖLGESİ KAYIT-DÜZEYİ OKUMA DÖKÜMÜ
# Amaç: motor img_read modelinin (v387_1_c_imgread.py — 175,452 kayıt) CANLI
#   karşıtı. Sayfa-düzeyi sayaçlar her koşuda vardı; KAYIT-düzeyi ilk kez.
#   1) V373_IMGRING=400000 — imaj bölgesi [0x10000000, 0x1C100000) veri-okuma
#      ring'i (insn, addr, size, value, eip); fetch kancaya düşmez (veri only)
#   2) V373_YAZRING/OKRING=200000 (v378k/l ile aynı — determinizm 5/5 hedefi)
#   3) KOŞU-SONU {TAG}_img_okuma.json + son_yazma + son_okuma dökümleri
# v378l ile birebir aynı env (determinizm çapraz-kontrolü).
cd /home/z/my-project
TAG=v378m
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V373_KEYLOG=1
export V373_KLLO=128050000
export V373_KLHI=128200000
export V373_EIPS=0x10bca98a,0x105824ee,0x1073c3f4,0x10b8af1a
export V373_EIPSLO=128000000
export V373_EIPSHI=128200000
export V373_EIPLOGMAX=30000
export V376_KLO=128120000
export V376_KHI=128180000
export V373_YAZRING=200000
export V373_OKRING=200000
export V373_IMGRING=400000
export V373_TAG=$TAG
echo "KOŞU: $TAG — c-kanalı (yamasız) + imaj-bölge kayıt-düzeyi okuma dökümü (IMGRING 400k)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "KEYLOG|OLAY ÖZETİ|V385|V386|V387|bitti:|crash|MessageBox|KOŞU-SONU" work/v378/log/$TAG.log | head -14
