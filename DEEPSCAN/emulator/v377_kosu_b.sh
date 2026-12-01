#!/bin/bash
# V377b: MOB verdict fazı derin izleme — hash2 bayt akışı + cmp'ler + tam keylog
# Amaç: hash2'nin tam girdi akışı (kdf_reads), verdict cmp bağlamı (CMPLOG),
#       EBX anahtar zinciri (KEYLOG) → k zehirlenmesi vs w zehirlenmesi ayrımı
cd /home/z/my-project
TAG=v377b
mkdir -p work/v377/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v377
export V372_BUDGET=128250000
export V373_KEYLOG=1
export V373_KLLO=123200000
export V373_KLHI=128250000
export V373_EIPS=0x10be1192,0x105b8810,0x107352e4,0x10741c42,0x10b66d03,0x1055129c,0x10b8f6bb,0x1076243e,0x1056fc23,0x1077af2f,0x10bb70ac,0x10706702,0x105fddf4,0x1060b356,0x1077055c,0x1076bc3e,0x106df3c6,0x10bca98a,0x10b51143,0x106141e0
export V373_EIPSLO=123000000
export V373_EIPSHI=128250000
export V373_EIPLOGMAX=30000
export V376_KLO=128000000
export V376_KHI=128250000
export V373_CMPLO=128090000
export V373_CMPHI=128100000
export V373_VADDLOG=1
export V373_VLLO=123210000
export V373_VLHI=123230000
export V373_TAG=$TAG
echo "KOŞU: $TAG — verdict fazı derin iz (bütçe 128.25M)"
python3 scripts/v373_diff.py > work/v377/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "KEYLOG|EIPS:|KDF|OLAY ÖZETİ|cmp/test" work/v377/log/$TAG.log | head -8
