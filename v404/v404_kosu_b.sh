#!/bin/bash
# V404b: İŞ-LİSTESİ İŞARETÇİSİ fn1 (0x106c4817) — NAMELOG + EIPDUMP
# (Görev 2 — 6.175-EIP yürüyüşünün haritası)
# V403d düzeltmesi: rapor 'API çağrısı 0' demişti — YANLIŞ: api_insn kanalı
# 4 fn1 senaryosunun HER birinde LoadLibraryA(arg0=0x2f6f54) çağrısı gösteriyor
# (#128,101,687 / #128,110,817 / #128,119,827 / #128,131,182) + fn2-eax-edi'de
# FreeLibrary(#128,185,616). Bu koşu: NAMELOG ile isim string'ini + arg0 ham
# baytlarını döker; EIPDUMP ile 6.175 tekil EIP kümesini dosyaya yazar.
cd /home/z/my-project
TAG=v404b
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128250000
export V373_KEYLOG=1
export V373_KLLO=128090000
export V373_KLHI=999999999
export V373_EIPS=0x042bb869,0x106c4817,0x106e4c96
export V373_EIPSLO=128000000
export V373_EIPSHI=999999999
export V373_EIPLOGMAX=30000
export V373_YAZRING=200000
export V373_OKRING=100000
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_MINIHOST=0x042bb869
export V373_MODREAD=1
export V373_SHIMLOG=1
export V373_RAWRING=1
export V376_NAMELOG=1
export V404_EIPDUMP=1
export V404_WLDUMP=1
export V388_HOST=1
export V388_HOSTBUTCE=60000
export V388_SURE=6
export V388_SENARYOLAR=/home/z/my-project/scripts/v403_host_senaryolar.json
export V373_TAG=$TAG
echo "KOŞU: $TAG — fn1 NAMELOG+EIPDUMP (8 senaryo; isim string + EIP kümesi) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "V376-NAME|WLDUMP|EIPDUMP|EL-SIKIŞMA|senaryo|crash" work/v378/log/$TAG.log | head -25
