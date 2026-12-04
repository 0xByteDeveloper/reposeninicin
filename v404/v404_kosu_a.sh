#!/bin/bash
# V404a: TOHUM-KAYMASI ÖNGÖRÜ-KOŞUSU (Görev 1 — çatlak-yerelleştirme)
# HİPOTEZ (v404_1c offline cetvel): tohum-girdi [0x106d4d51] katıdır —
#   PATCH [0x106d4d51] = 0x49c181da (Δ=+1) → tohum 0x10615fe1
#   → ilk akış adımı: x = [0x10615fdd] ⊕ 0x10615fe1 → operand 0x3aa36ad3
#   → iniş = 0x10bb2287 + 0x3aa36ad3 = 0x4b5e8d5a (EŞLENMEMİŞ)
# ÖNGÖRÜ (Dal A — tohum-kullanımı arası yol tohumdan bağımsızsa):
#   FETCH-UNMAPPED 0x4b5e8d5a @~#128,056,268 (jmp ebp talimatında)
# Dal B: #128,055,312-#128,056,235 arasında daha erken sapma/crash.
# Her iki dal da "tohum-girdi zinciri katıdır" hükmünü destekler:
#   Δk tohum-girdi kanalından gireseydi dosya crash yapardı —
#   ama dosya verdict'e KADAR KOŞUYOR → çatlak tohum-girdisinde DEĞİL.
cd /home/z/my-project
TAG=v404a
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V373_PATCH=0x106d4d51:0x49c181da@128055271
export V373_KEYLOG=1
export V373_KLLO=128050000
export V373_KLHI=999999999
export V373_RRLO=128054000
export V373_RRHI=128060000
export V373_RRMAX=10000
export V373_EIPS=0x10bb2276,0x10bb22a0,0x10bf39d4
export V373_EIPSLO=128050000
export V373_EIPSHI=999999999
export V373_EIPLOGMAX=20000
export V373_YAZRING=100000
export V373_OKRING=100000
export V373_RAWRING=1
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — tohum-kayması Δ=+1 (tahmin: FETCH-UNMAPPED 0x4b5e8d5a @~#128,056,268) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "PATCH|KOŞU-SONU|crash|FETCH|KEYLOG|REGRING|son 20" work/v378/log/$TAG.log | head -12
