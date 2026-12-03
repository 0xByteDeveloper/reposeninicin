#!/bin/bash
# V388-1a: MİNİ-HOST EL-SIKIŞMA SİMÜLASYONU — canlı senaryo süpürmesi.
# Konfig: v379a'nın b-kanal env'i (REGPATCH Δk → verdict doğal geçer → el-sıkışma
#         0x042bb869) + V388_HOST sürücüsü:
#   - el-sıkışma yakalanır → sözleşme + TAM anlık görüntü (bütün eşlenmiş bölgeler)
#   - 44 senaryo: 2 devam-adayı ([ESI-4]⊕EBX × boru kataloğu → imaj-içi VIP)
#                 + 2 referans (fail-kolu handler / verdict handler)
#                 + 40 handler-girişi (ring frekansı)
#   - her senaryo: anlık görüntüden geri yükle → VIP'e dispatch → 30k insn / 3.5 sn
#     butçe → isim-yuvası okuma + modül-okuma + API olayları senaryoya atfedilir
# Soru: el-sıkışmadan sonra zincir sürdürülebilir mi? kalan ~516 isimden herhangi
#       biri canlı çözülebilir mi? host protokolü ne bekliyor?
cd /home/z/my-project
TAG=v388a
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=140000000
export V373_KEYLOG=1
export V373_KLLO=128090000
export V373_KLHI=999999999
export V373_EIPS=0x042bb869
export V373_EIPSLO=128000000
export V373_EIPSHI=999999999
export V373_EIPLOGMAX=30000
export V373_YAZRING=100000
export V373_OKRING=100000
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_MINIHOST=0x042bb869
export V373_MODREAD=1
export V373_SHIMLOG=1
export V376_NAMELOG=1
export V373_RAWRING=1
export V388_HOST=1
export V388_HOSTBUTCE=30000
export V388_SURE=3.5
export V373_TAG=$TAG
echo "KOŞU: $TAG — mini-host sürücüsü (el-sıkışma yakala + 44 senaryo süpürmesi)"
date
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
date
echo "bitti ($RC):"
grep -E "EL-SIKIŞMA|V388|REGPATCH|bitti:|crash|KOŞU-SONU|MİNİ-HOST" work/v378/log/$TAG.log | head -40
