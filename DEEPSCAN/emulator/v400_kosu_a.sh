#!/bin/bash
# V400a: SING TAM KOŞU — SAYFA-HARİTA + .UzA0 ikiz-uyku ring1 + soğuk-bant eip'li ring2
# Görev 1 (SING özet-paraleli): SING koşusunda da S-box zincirli özet-süpürme geçişi
#   var mı? v396a sayfa-sayaçları 1.449 tam-4096 sayfa (hepsi .UzA2, hepsi 1×) gösterdi
#   — şimdi ZAMAN eksenı (sayfa-harita: ilk/son insn + eip) ve süpürücü KİMLİĞİ
#   (ring2 eip'li, soğuk bant 0x10960000-0x109a0000: v396a'da 64/64 sayfa tam-1×)
#   alınır. ring1 = .UzA0 [0x101b6000,0x10504883) — ikiz-uyku katmanı tam-koşu kanıtı
#   (v396a: 2 sayfa 3 okuma; V377'nin app-check hash bölgesi .UzA0 0x1035f07a-0x1036c590
#   DOĞAL akışta okunmuyor mu — yapay çağrıydı).
cd /home/z/my-project
TAG=v400a
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=145500000
export V373_KEYLOG=0
export V373_YAZRING=0
export V373_OKRING=0
export V373_RINGEIP=0
export V373_HEAPRING=0
export V373_IMGRING=100000
export V373_IMGFILTLO=0x101b6000
export V373_IMGFILTHI=0x10504883
export V373_IMGRING2=400000
export V373_IMGFILT2LO=0x10960000
export V373_IMGFILT2HI=0x109a0000
export V373_SAYFAHARITA=1
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING sayfa-harita + .UzA0 ring1 + soğuk-bant eip ring2 $(date +%H:%M:%S)"
python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "SAYFA-HARİTA|img-ring|İKİNCİ|KOŞU-SONU|crash|OLAY" work/v379/log/$TAG.log | head -12
