#!/bin/bash
# V429-0c: v414k1 TAM İZ YENİDEN ÜRETİMİ — kampanya motoru (v415_1a_boru_motoru)
# v414k1_tamiz.txt dosyasını geri-dönüşüm sonrası yeniden üretir.
# Determinizm: aynı tohumlar → aynı iz (V427/V428'de 200.000/200.000 satır
# birebir kanıtlandı) → boru motorunun okuduğu [128.056.200, 128.066.700]
# penceresi orijinalle satır-satır özdeş olacak.
# Parametreler (v414k1_ozet.json + canli.json'dan): olay MessageBoxW
# @#128.141.565, koşu sonunda insn 128.178.817. İz pencere ihtiyacı yalnız
# [128.050.000, 128.070.000] → TRACE_FROM=128.05M · BUDGET=128.07M yeter.
# Not: keylog/arşiv dosyaları repodan indirildi (v414k1_keylog.json 8.378
# kayıt — orijinal; birleştirme doğrulaması koşu sonrası yapılır).
cd /home/z/my-project
TAG=v414k1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=128070000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=128050000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=128070000
export V373_YAZPLO=0
export V373_YAZPHI=128070000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG yeniden-üretim (bütçe 128,07M, iz #128,05M'den) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/${TAG}_regen.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/${TAG}_regen.log | tail -6
