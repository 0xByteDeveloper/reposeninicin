#!/bin/bash
# V417A: SING ERKEN-YAMA ZEMİN GERÇEKLİĞİ-1 — adım-0 fetch baytı 0x1070e200: 0x30→0x95
# (direktif 0xa5) @141198249 (yürüyüş başı — reset insn öncesi).
# Motor öngörüsü: k = 0x9581b41c (Δ=0x14a975e0) — ETKİ: 819 adımın TAMAMI +
# 29 iz-geçişi adımı + 95k gap talimatı (bölge-faz süpürmesi dahil).
# Amaç: erken yama altında motor-unicorn uyumunun deneysel ölçümü.
cd /home/z/my-project
TAG=v417A
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=141400000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_MEMPATCH=0x1070e200:0xa5@141198249
export V373_KEYLOG=1
export V373_KLLO=141198000
export V373_KLHI=141400000
export V373_EIPS=0x10ba124a,0x10ba1264
export V373_EIPSLO=141198000
export V373_EIPSHI=141400000
export V373_EIPLOGMAX=5000
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING erken-yama-1 (adım-0 baytı) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "MEMPATCH|OLAY|bitti" work/v393/log/$TAG.log | tail -5
