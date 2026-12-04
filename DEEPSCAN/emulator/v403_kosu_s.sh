#!/bin/bash
# V403s: SING k_design — HOST-VİP HİPOTEZİ ÖNGÖRÜ-DOĞRULAMA (Görev 2)
# Hipotez: SING'in OK devri de aynı istemcide → MOB'un host-VIP'i 0x042bb869.
# Hesap (v403_2 script'i): T=0x042bb869 → δ=0xf3d98eb0 → EBX_req=0x0702c7c1
#   → Δk_sing = 0x0702c7c1 ⊕ 0x8128c1fc = 0x862a063d
# REGPATCH: EBX ⊕= 0x862a063d @#141,307,690 (verdict xor'undan 2 talimat önce)
# ÖNGÖRÜ: verdict dispatch (#141,307,692-706) → iniş 0x105229b9+0xf3d98eb0
#   = 0x042bb869 → FETCH-UNMAPPED 0x042bb869 @~#141,307,707;
#   NtRaiseHardError HİÇ tetiklenmez (fail-başlatıcıya düşmez).
cd /home/z/my-project
TAG=v403s
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=141400000
export V373_RRLO=141306500
export V373_RRHI=141308500
export V373_RRMAX=40000
export V373_EIPS=0x10ba125d,0x10a9ce68,0x042bb869
export V373_EIPSLO=141200000
export V373_EIPSHI=999999999
export V373_EIPLOGMAX=20000
export V373_KEYLOG=1
export V373_KLLO=141200000
export V373_KLHI=999999999
export V373_REGPATCH=EBX:0x862a063d@141307690
export V373_YAZRING=200000
export V373_OKRING=200000
export V373_RINGEIP=1
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING host-VIP hipotezi (tahmin: FETCH-UNMAPPED 0x042bb869 @~#141,307,707) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "REGPATCH|REGRING|EIPS:|crash|bitti:|NtRaise|FETCH" work/v379/log/$TAG.log | head -14
