#!/bin/bash
# V412k2: TANIMLAYICI AKIŞI ÇÖZÜCÜ YAKALAMASI (Görev 4 — çalışma zamanı kanıtı).
# Akış okuyucu 0x106db49a (mov ecx,[edi]) — her okuma TÜM yazmaçlarla yakalanır
# (CRCFETCH kanalı). Süpürme #840k'da başlar; 3M bütçe ~15+ bölge kapsar.
# YAZP [0,3M] erken-yazım değerleri (E1/E2/E3 çözülmüş çıktılar).
# IZP: akış-okuma tetikli 140-talimat tam-yazmaç izi → şifre zincirinin
# CALIŞMA ZAMANI op dizisi (jmp-reg kırılmaları çözülür).
cd /home/z/my-project
TAG=v412k2
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=3000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_CRCFETCH=0x106db49a,0x1070008f
export V373_CRCFETCHLO=700000
export V373_CRCFETCHHI=3000000
export V373_OKPLO=0x106f10dc
export V373_OKPHI=0x106f1500
export V373_IZP=1
export V373_IZPN=140
export V373_IZPFROM=700000
export V373_IZPEXCL=0x1
export V373_IZPMAX=900000
export V373_YAZPLO=0
export V373_YAZPHI=3000000
export V373_YAZRING=1500000
export V373_TAG=$TAG
echo "KOŞU: $TAG — akış çözücü yakalama (bütçe 3M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "CRCFETCH|YAZ-PENCERE|OKU-PENCERE|Bitti|IZP" work/v393/log/$TAG.log | tail -6
