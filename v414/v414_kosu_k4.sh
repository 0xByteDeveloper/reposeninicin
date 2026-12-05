#!/bin/bash
# V414k4: BYPASS — TUTARLI-DURUM ÜRETİMİ (Görev 2 — post-OEP kapısı).
# Y91 yöntemi + v414_1a kanıtı: EBX penceresi [128,066,654, 128,096,460) arasında
# DOKUNULMAMIŞ (yalnız verdict xor'u). REGPATCH: EBX ^= Δk=0x8a231d78 @#128,066,700
# → k@verdict = 0x79d9bb98 (tasarım) → w^k = 0x9d76a9bb → ecx@cmp = 0x5c454bb9
# (GEÇER) → delta = 0xf36e1eea → iniş = 0x10bca97f + 0xf36e1eea = 0x042bb869
# (el-sıkışma — minihost ret dolu). SONRASI: OK-yolunun minihost-ret ile devamı
# İLK KEZ tam izle (V378'de FETCH-UNMAPPED idi; V388 senaryo sürücüsü sözleşme
# yakaladı ama doğal devam izlenmedi).
cd /home/z/my-project
TAG=v414k4
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=128300000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_TRACE_FROM=128050000
export V373_TRACEREG=1
export V373_TRACE_MAX=250000
export V373_KEYLOG=1
export V373_KLLO=127900000
export V373_KLHI=128300000
export V373_EIPS=0x1060b37a,0x1077055c,0x1060b35b,0x042bb869
export V373_EIPSLO=127900000
export V373_EIPSHI=128300000
export V373_EIPLOGMAX=20000
export V373_YAZPLO=128050000
export V373_YAZPHI=128300000
export V373_YAZRING=400000
export V373_TAG=$TAG
echo "KOŞU: $TAG — Δk bypass (tutarlı-durum) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "OLAY|Bitti|REGPATCH|EIPS|KEYLOG|TAM İZ" work/v393/log/$TAG.log | tail -10
