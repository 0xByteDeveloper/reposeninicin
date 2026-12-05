#!/bin/bash
# V414k1: HÜKÜM PENCERESİ TAM İZİ (Görev 1 — hüküm kaynağı + bypass noktası).
# Hedef pencere: motor_3 (#128,066,676-#128,096,412; bölge [0x10719ff1,+0x675),
# sonuç 0x28381adf → [0x2f7104], anahtar EBX=0xf3faa6e0) → hüküm zinciri
# (fetch @0x1060b37a, slot 0x10615b63, w=0xe4af1223; transform → 0x688735a8;
# cmp 0x5c454bb9; add ebp,ecx; jmp ebp) → motor_2 (#128,114,914-#128,120,714)
# → LoadLibraryA #128,097,875 → MessageBoxW #128,141,565 → FreeLibrary.
# TRACEREG 110k @#128.05M + KEYLOG [127.9M,128.18M] + EIPS çapaları + YAZP.
cd /home/z/my-project
TAG=v414k1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=128300000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACE_FROM=128050000
export V373_TRACEREG=1
export V373_TRACE_MAX=110000
export V373_KEYLOG=1
export V373_KLLO=127900000
export V373_KLHI=128180000
export V373_EIPS=0x1060b37a,0x1060b35b,0x10700585,0x106141e9,0x106db47f,0x105d6303,0x1074b1a1
export V373_EIPSLO=127900000
export V373_EIPSHI=128180000
export V373_EIPLOGMAX=20000
export V373_YAZPLO=128050000
export V373_YAZPHI=128180000
export V373_YAZRING=400000
export V373_TAG=$TAG
echo "KOŞU: $TAG — hüküm penceresi tam izi $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|Bitti|EIPS|KEYLOG|TAM İZ" work/v393/log/$TAG.log | tail -8
