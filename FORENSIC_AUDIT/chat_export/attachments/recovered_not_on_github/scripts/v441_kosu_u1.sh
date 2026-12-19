#!/bin/bash
# V441-1: b173+ KOMİT ZİNCİRİ + b173 TABAN ÖNCÜL TESTİ (seans kapanış turu).
# Zincir bilgisi (V440-1): b162-b172 ON BİR blok üç-eksen TAM · b172 komiti
# @115.746.093 → b173 yürüyüşü = 115.785.587 (zincir +39.494; bütçe dışı
# 19.561 komut) — gövde HENÜZ bilinmiyor (Y405 yeni ufuk tipi).
# BÜTÇE 117,22M (Y385/Y395 — rekor gövde 86.512 ile kalibre):
#   b173 yürüyüşü = 115.785.587 · b173 komiti (en kötü) = + 16×86.512 + 5
#   → 117.169.784 + pay 50.000 = 117.219.784: b173 yürüyüş + b173 komiti
#   TEK KOŞUDA (bonus: b174+ bütçe izin verdiğince).
# ORTAM HİZALAMA: V372_UZA0=0 — v435u1..v440u1 ile birebir.
# TRACE_FROM=101.0M: ON BEŞİNCİ ikili-katman çapası — önceki izin (v440u1)
#   TAMAMI [101.0M, 115.766.026) = 14.766.026 satır birebir (onuncu kez).
# ÖNCÜL (Y398): v441_pre_ongoru.json zaman damgalı — b173 TABAN 0x106ba7dc
#   (A⊕B — ALTINCI koşu-öncesi taban öngörüsü) + w_b172 = 0x77accf30
#   (shld @115.740.908 = Y407 çözümü AYNI kök — çifte yol beşinci kez).
cd /home/z/my-project
TAG=v441u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=117219784
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=117219784
export V373_YAZPLO=0
export V373_YAZPHI=117219784
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b173+ komit zinciri + b173 taban öncülü (bütçe 117,22M, iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
