#!/bin/bash
# V408s: SING DOĞAL FAZ — CRC-BÖLGE HARİTASI (Görev 3).
# MOB'un 161-bölge bütünlük süpürmesinin SING karşılığı.
# CRCFETCH: 70 hash-döngüsü fetch EIP'si (MOB 0x1075d7e0 tablosuyla XOR-delta
# ilişkili tüm SING siteleri) — hangisi milyonlarca fetch üretirse SÜRÜCÜ o'dur.
# El-sıkışma: REGPATCH Δk_sing @#141,307,690 (doğal faz, senaryo YOK).
# ÖNGÖRÜLER:
#   Ö16: 70 siteden ≥1'i milyonlarca fetch üretir (bölge-süpürme) — SING sürücüsü.
#   Ö17: SING bölge sayısı MOB'un 161'ine yakın (aynı üretici mimarisi).
#   Ö18: SING bölgeleri PE-başlığı + .UzA kod bölgelerini kapsar (MOB örüntüsü).
cd /home/z/my-project
TAG=v408s2
mkdir -p work/v388/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v389
export V372_BUDGET=156000000
export V373_REGPATCH=EBX:0x862a063d@141307690
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_CRCFETCH=0x10509870,0x105178d5,0x10525e4c,0x1053f568,0x1054a9ba,0x1054d881,0x10550ea4,0x10562212,0x10567048,0x105819ff,0x10589dcf,0x105aa952,0x105b60b0,0x105d3c9a,0x105f676c,0x105fee83,0x1064240a,0x10702f4f,0x107131d4,0x1076e177,0x10775d56,0x1078a76d,0x10ab8249,0x10ac397c,0x10ac678a,0x10ad8ca4,0x10b4559b,0x10b55bbe,0x10b57f20,0x10b7420b,0x10b93b88,0x10b99f96,0x10bbcb5f,0x10bc49cf,0x10bdd48e,0x101c560b,0x101c829f,0x102106ce,0x10256d3b,0x102823ec,0x10286b13,0x10287180,0x102afe80,0x102e781a,0x102fa931,0x1030d8d3,0x1033fa38,0x10344f99,0x10347ef5,0x10349bab,0x1034bd68,0x1035654f,0x10360c5e,0x103704b8,0x103a2577,0x103ac386,0x103e1de4,0x103e373b,0x103f8e83,0x103fb107,0x103fe719,0x10401450,0x10405ba3,0x104101d3,0x10415b31,0x10437dbf,0x10444981,0x1049fb86,0x104ab6c0,0x104be08c
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING doğal faz CRC haritası (70 fetch-EIP) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v388/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "CRCFETCH|EL-SIKIŞMA" work/v388/log/$TAG.log | tail -4
