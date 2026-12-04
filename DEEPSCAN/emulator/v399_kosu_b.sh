#!/bin/bash
# V399b: MOB TAM KOŞU — SAYFA-HARİTA (zaman-eksenli okuma coğrafyası) + eip'li ring2
# Amaç: v399a'nın bulgusunun izinde — .retard1'in TAMAMI tam koşuda bir kez
#   süpürülüyor (1.668 sayfa × tam-4096 okuma). Süpürmenin ZAMAN ÇİZELGESİ
#   (sayfa → ilk/son insn/sayaç/eip) + rezerv-kuyruğu süpürücüsünün EIP kimliği.
#   ring2: [0x10ac24a4, 0x10c01000) — süpürme kuyruğunun eip'li kaydı (1,6M halka).
#   ring1: .retard0 (tek okumanın eip'si).
cd /home/z/my-project
TAG=v399b
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V373_KEYLOG=1
export V373_KLLO=128050000
export V373_KLHI=128200000
export V373_EIPS=0x10bca98a,0x105824ee,0x1073c3f4,0x10b8af1a
export V373_EIPSLO=128000000
export V373_EIPSHI=128200000
export V373_EIPLOGMAX=30000
export V376_KLO=128120000
export V376_KHI=128180000
export V373_YAZRING=200000
export V373_OKRING=200000
export V373_IMGRING=400000
export V373_IMGFILTLO=0x10154000
export V373_IMGFILTHI=0x1054fe0d
export V373_IMGRING2=1600000
export V373_IMGFILT2LO=0x10ac24a4
export V373_IMGFILT2HI=0x10c01000
export V373_SAYFAHARITA=1
export V373_TAG=$TAG
echo "KOŞU: $TAG — sayfa-harita + eip'li ring2 (süpürme kuyruğu)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "OLAY: MessageBoxW|V399|SAYFA-HARİTA|KOŞU-SONU|img-ring|crash" work/v378/log/$TAG.log | head -14
