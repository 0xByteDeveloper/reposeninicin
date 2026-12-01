#!/bin/bash
# V378b: DOĞAL ANAHTAR-DÜZELTMESİ — verdict'i YAMASIZ formülle GEÇİR
# REGPATCH: @#128,066,700'de EBX ^= 0x8a231d78 (Δk) → k@verdict = 0x79d9bb98
#   → transform(w=0xe4af1223, 0x79d9bb98) = 0x5c454bb9 → VERDICT DOĞAL GEÇER
#   → OK dispatch: jmp EBP(0x10bca97f + 0xf36f0eea) = 0x042bb869
#   → FETCH-UNMAPPED çöküşü = OK-yolu el-sıkmış hedefinin KANITI (DLL dışı!)
# Güvenlik: hash2 penceresinde EBX'i sadece verdict xor'u okur (cmp bx sonucu çöp)
cd /home/z/my-project
TAG=v378b
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128250000
export V373_KEYLOG=1
export V373_KLLO=128050000
export V373_KLHI=128250000
export V373_EIPS=0x1060b356,0x1077055c,0x10bca98a,0x10615b63
export V373_EIPSLO=128000000
export V373_EIPSHI=128250000
export V373_EIPLOGMAX=30000
export V376_KLO=128066000
export V376_KHI=128100000
export V373_REGPATCH=EBX:0x8a231d78@128066700
export V373_TAG=$TAG
echo "KOŞU: $TAG — doğal anahtar düzeltmesi (Δk yaması, verdict yamasız geçmeli)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "REGPATCH|KEYLOG|OLAY ÖZETİ|bitti:|crash|MessageBox|KOŞU-SONU" work/v378/log/$TAG.log | head -10
