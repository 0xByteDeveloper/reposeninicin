#!/bin/bash
# V440-1: b162 KOMİT TESTİ + b163 TABAN ÖNCÜL TESTİ.
# Zincir bilgisi (V439-1): b162 yürüyüşü GÖRÜLDÜ @#112.908.138 (zincir +0,
# taban 0x10bbba75, gövde 86.512 = İKİNCİ REKOR) — komit denklemle #114.292.335.
# BÜTÇE 115,77M (Y385/Y395 — rekor gövde 86.512 ile kalibre):
#   b162 komiti = 114.292.335 (denklem) · b163 yürüyüşü = +39.494 → 114.331.829
#   b163 komiti (en kötü) = 114.331.829 + 16×86.512 + 5 = 115.719.521
#   → 115.766.026: b162 komiti + b163 yürüyüşü + b163 komiti TEK KOŞUDA
#   (bonus: b164+ komitleri bütçe izin verdiğince).
# ORTAM HİZALAMA: V372_UZA0=0 — v435u1..v439u1 ile birebir.
# TRACE_FROM=101.0M: ON DÖRDÜNCÜ ikili-katman çapası — önceki izin (v439u1)
#   TAMAMI [101.0M, 113.42M) = 12.420.000 satır birebir (dokuzuncu kez).
# ÖNCÜL (Y398): v440_pre_ongoru.json zaman damgalı — b162 crc 0x83fd827e +
#   b163 TABAN 0x10bdf3a0 (A⊕B — BEŞİNCİ koşu-öncesi taban öngörüsü) +
#   w_b162 = 0x0d25a3ed (shld @112.904.606 = Y407 çözüm tümleyeni — çifte yol).
cd /home/z/my-project
TAG=v440u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=115766026
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=115766026
export V373_YAZPLO=0
export V373_YAZPHI=115766026
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b162 komit + b163 taban öncülü (bütçe 115,77M, iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
