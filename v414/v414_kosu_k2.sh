#!/bin/bash
# V414k2: PARAM TABLOSU KAYIT-ÇÖZÜMÜ (Görev 3 — 197 bölgenin statik üretimi).
# Tablo [0x10741180, 0x10741310) 400B şifreli (bölge-28 içinde); v413k2 IMGSZ=1:
# 6.125 bir-bayt okuma #26M-#120.5M, blok başına 125-500 okuma (125'in katları).
# dword-fetch'ler IMGSZ=1 dışında kalmıştı → OKP+OKPREG+IZP hepsini yakalar:
#   OKP: (insn, addr, boyut, değer, EIP) + OKPREG: yazmaç anlık görüntüsü
#   IZP: her fetch'te 32-talimat iz → decode zinciri (xor-EBX boru hattı)
# Bütçe 120.6M (süpürme sonu + faz başı) — determinizm v413k2 ile aynı.
cd /home/z/my-project
TAG=v414k2
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=120600000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_OKPLO=0x10741000
export V373_OKPHI=0x10741400
export V373_OKPREG=1
export V373_IZP=1
export V373_IZPN=32
export V373_IZPFROM=0
export V373_IZPMAX=400000
export V373_IZPEXCL=0x0
export V373_TAG=$TAG
echo "KOŞU: $TAG — param tablosu fetch izi $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OKU-PENCERE|OKPREG|IZP|Bitti" work/v393/log/$TAG.log | tail -6
