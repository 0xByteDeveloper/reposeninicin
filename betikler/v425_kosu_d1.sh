#!/bin/bash
# V425-0: SATIR/h.insn BOŞLUĞU TANI KOŞUSU (Y352 mekanizma sorusu)
# v424u1: h.insn=97,100,000 ama iz 61,547,846 satır — 35,552,154 talimat
# kancasız koştu. Boşluk TAMAMI b84 yürüyüşü içi (#32M-#91.94M; aritmetik:
# 32M(1:1 cmp-kanıtlı) + 24.38M + 5.16M(1:1 son) = 61,547,846 ✓).
# Y352 bunu "HG/kopru 64-bit" yorumladı — AMA geçiş=0 (köprü hiç çağrılmadı)
# ve Unicorn 2.1.4'te jmp far 0x33 UC_ERR_EXCEPTION veriyor (test v425_0a).
# Bu koşu: TRACE_FROM=31.9M (b83 commit @#29.32M + b84 yürüyüş-başı
# @#29,361,760'tan SONRA), bütçe 40M — boşluğun ilk açıldığı nokta +
# atlama deseni (delta dağılımı) + sorumlu EIP'ler satır-düzeyinde.
# Çapalar: yazma günlüğü ≤#40M kesiti v424u1 son_yazma ile birebir beklenir.
cd /home/z/my-project
TAG=v425d1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=40000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=31900000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=40000000
export V373_YAZPLO=0
export V373_YAZPHI=40000000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — satır/h.insn boşluk tanısı (b84 içi, #31.9M-#40M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "Bitti|bitti|geçiş|TAM İZ" work/v393/log/$TAG.log | tail -6
