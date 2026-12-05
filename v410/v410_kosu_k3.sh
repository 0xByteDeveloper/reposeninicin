#!/bin/bash
# V410k3: MOB SÜPÜRME-SONU AVCISI — v410k1 bulgusu: yazım 162-193 = YENİ
# bölgeler (v408k2'nin "161 bölge"si bütçe artefaktıydı!). Tanımlayıcı-akışı
# [0x106f10dc+) 1.009 B ≈ 201 çift → tahmin: ~202 bölge toplam, süre ~#121.5M.
# Bu koşu: bütçe 126M — süpürme-sonunu + sonrası ~4.5M talimatı yakala.
# IZP [119.9M-122M]: bölge geçişleri (tetik oranı düşük — kayıt küçük kalır).
# RINGEIP: son 400k EIP = #125.6M-126M (süpürme-sonrası durum). SNAP 120M+.
cd /home/z/my-project
TAG=v410k3
mkdir -p work/v392/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v392
export V372_BUDGET=126000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_SNAPFROM=119900000
export V373_SNAPSTEP=200000
export V373_OKPLO=10550000
export V373_OKPHI=10c00320
export V373_OKPREG=0
export V373_CRCWRITE=0x106141e9
export V373_IZP=1
export V373_IZPN=48
export V373_IZPFROM=119900000
export V373_IZPTO=122000000
export V373_IZPMAX=600000
export V373_IZPEXCL=0x10721d6d,0x105813c2,0x10721d7f
export V373_TAG=$TAG
echo "KOŞU: $TAG — süpürme-sonu avcısı (bütçe 126M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v392/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "IZP|CRCWRITE|Bitti" work/v392/log/$TAG.log | tail -6
