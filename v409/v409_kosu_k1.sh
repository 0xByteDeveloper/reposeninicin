#!/bin/bash
# V409k1: MOB SVM AŞAMA-2+ ZİNCİRİ — OKP penceresi TÜM .retard1'e genişletildi
# (aşama-1 [0x106ea6aa+) → son DEĞER 0x10b8bfd6 = yeni anahtar+akış — takip!).
# IZP: insn 400k-8.5M (CRC süpürmesi 840k+ — 0x10721d6d EIP'i IZP'ten hariç).
# Hedefler: (1) aşama zinciri haritası; (2) 16 slot'ın tüketicileri;
# (3) EBP çerçevesinin CRC fazına bağlanışı; (4) determinizm (aşama-1 örtüşmesi).
cd /home/z/my-project
TAG=v409k1
mkdir -p work/v390/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v390
export V372_BUDGET=9000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_OKPLO=10550000
export V373_OKPHI=10c00320
export V373_OKPREG=0
export V373_CRCWRITE=0x106141e9
export V373_IZP=1
export V373_IZPN=48
export V373_IZPFROM=400000
export V373_IZPTO=8400000
export V373_IZPEXCL=0x10721d6d
export V373_TAG=$TAG
echo "KOŞU: $TAG — MOB SVM aşama-2+ (OKP=.retard1 tam) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v390/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "IZP|CRCWRITE|OEP|olay" work/v390/log/$TAG.log | tail -8
