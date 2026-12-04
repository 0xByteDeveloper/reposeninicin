#!/bin/bash
# V402d: SING ÖNGÖRÜ-DOĞRULAMA — Δk aile testi + SING dispatch cebiri kanıtı.
# Model (v402b REGRING'den, doğal değerlerde birebir doğrulandı):
#   δ = rol24( (((w ⊕ EBX) + 0x3e3939ae) ⊕ 0x1c005f1f) + 0x69c66569 )
#   verdict dispatch: #141,307,692 xor edx,ebx (w=[0x1070ec39]=0x328c1d26,
#   EBX=0x8128c1fc=zehir-k_sing, EBP=0x105229b9) → δ=0x0057a4af → 0x10a9ce68 (fail)
# DENEY: REGPATCH EBX ⊕= Δk_MOB(0x8a231d78) @#141,307,690
#   (bayt-adım xor'u #141,307,683'ten SONRA, dword xor #141,307,692'den ÖNCE)
#   → EBX=0x0b0bdd84 → δ'=0xb8d58709 → hedef 0xc927b0c2 (EŞLENMEMİŞ)
# TAHMİN: FETCH-UNMAPPED 0xc927b0c2 @~#141,307,707 (jmp ebp'den sonra)
#   ve NtRaiseHardError HİÇ tetiklenmez (doğal koşuda #141,307,785).
# Yorum: hedef anlamlı bir OK-yolu değilse (imaj-dışı ama host-bölgesi de değil)
#   → Δk_sing ≠ Δk_MOB (aile testi) + SING dispatch cebiri uçtan-uca kanıtlanır.
cd /home/z/my-project
TAG=v402d
mkdir -p work/v379/log
export V372_DLL=/home/z/my-project/work/binaries/Singularity_final.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v379
export V372_BUDGET=141400000
export V373_REGPATCH=EBX:0x8a231d78@141307690
export V373_RRLO=141306000
export V373_RRHI=141310000
export V373_RRMAX=400000
export V373_KEYLOG=1
export V373_KLLO=141300000
export V373_KLHI=141310000
export V373_EIPS=0x1070ddb4
export V373_EIPSLO=141000000
export V373_EIPSHI=141400000
export V373_EIPLOGMAX=60000
export V373_RINGEIP=1
export V373_YAZRING=100000
export V373_OKRING=100000
export V373_IMGRING=0
export V373_IMGRING2=0
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — SING Δk aile testi (tahmin: FETCH-UNMAPPED 0xc927b0c2 @~#141,307,707) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v379/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "REGPATCH|REGRING|OLAY|crash|bitti:" work/v379/log/$TAG.log | head -10
