#!/bin/bash
# V392-a: SING CANLI KOŞUSU — UZUN SÜRER (arka planda çalıştırılır)
# Hedefler:
#   1) SING app-check GEÇİŞİ: V392 PATCH mekanizmasıyla cmp edx,0x6a8864dd
#      @0x1042f14b'nin imm32'si (0x1042f14d) hesaplanan 0x621019f2'ye yazılır
#      (hash bölgesi 0x1036b5e0-0x1036c590 DIŞINDA — hash değişmez)
#   2) Geçiş SONRASI fazın ilk canlı gözlemi: isim-çözümleme (tembel isimler),
#      el-sıkışma sözleşmesi, terminal-tablo okumaları
#   3) Kanallar: KEYLOG (EBX) + KDF-imaj-okuma + EIPS + ring'ler + img-okuma
cd /home/z/my-project
TAG=v392a
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=145000000
# LAZYIAT SING'i bozuyor (215K FETCH-UNMAPPED) — v377c yörüngesinde yok
export V376_NAMELOG=1
# V392 PATCH: app-check cmp imm32 → hesaplanan final hash
# PIVOT: v377c yörüngesi — app fonksiyonuna yapay çağrı @140.6M
export V376_PIVOT_EIP=0x1022c354
export V376_PIVOT_AT=140600000
export V373_PATCH=0x1042f14d:0x621019f2@140615000
# KEYLOG: EBX zinciri — app-check + sonrası
export V373_KEYLOG=1
export V373_KLLO=140550000
export V373_KLHI=141500000
# EIPS: SING siteleri (v377c) + uzak-zincir çapası
export V373_EIPS=0x1022c354,0x1042f146,0x1042f160,0x1038b798,0x1026e5ae,0x1026e5ee,0x10232fe6,0x101b646b
export V373_EIPSLO=140400000
export V373_EIPSHI=145000000
export V373_EIPSLOGMAX=40000
# KDF penceresi: app-check SONRASI imaj okumaları (isim blob avı)
export V376_KLO=140700000
export V376_KHI=145000000
# ring'ler
export V373_YAZRING=150000
export V373_OKRING=150000
export V373_IMGRING=300000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING app-check PATCH + geçiş-sonrası faz (bütçe 145M)"
date
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
date
echo "bitti ($RC)"
grep -E "PATCH|KEYLOG|OLAY ÖZETİ|KOŞU-SONU|MAGIC_RET|crash|MessageBox|HardError|OEP" work/v379/log/$TAG.log | head -20
