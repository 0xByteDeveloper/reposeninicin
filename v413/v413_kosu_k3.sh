#!/bin/bash
# V413k3: TSC HIZLI ÇARPAN DİFERANSİYELİ (Görev 2 — bypass denemesi 1).
# Hipotez: 0x10BE1949 rdtsc üçlüsü (faz-başı #123.216M + kalibrasyon #123.219M
# + faz-sonu #127.466M) zamanlama öz-denklemi = hüküm kaynağı.
# Varsayılan çarpan 4 (talimat-başına 4 tick = 0.25 IPC — gerçek CPU'dan ~8 kat
# yavaş). V375 yalnız 4.5/5 (daha yavaş) denedi — HIZLI hiç denenmedi!
# Bu koşu: V370_TSC=fast (0.75 çarpan ≈ 1.33 IPC — gerçekçi).
# Kanallar: TRACEREG #127,465,600+6000 (rdtsc#3 işleme + karşılaştırma),
#   YAZP [127.4M, 128.2M], api_insn, ozet (mesaj metni!).
# BEKLENTİ: mesaj kaybolursa → hüküm = mutlak zamanlama eşiği KANITLANIR.
cd /home/z/my-project
TAG=v413k3
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=128300000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V370_TSC=fast
export V373_TRACE_FROM=127465600
export V373_TRACEREG=1
export V373_TRACE_MAX=6000
export V373_YAZPLO=127400000
export V373_YAZPHI=128300000
export V373_YAZRING=100000
export V373_TAG=$TAG
echo "KOŞU: $TAG — TSC=fast diferensiyeli $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|Bitti|TAM İZ" work/v393/log/$TAG.log | tail -4
