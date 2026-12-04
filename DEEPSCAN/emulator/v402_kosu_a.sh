#!/bin/bash
# V402a: TEOREM DOĞRULAMA KOŞUSU — orta-zincir dword-slot yaması.
# Transfer cebiri öngörüsü (v402_soniter_tablo kayıt 55):
#   doğal: [0x10615b7e]=0x0c37fa7f → e=rol2(slot⊕EBX)+1=0xff9bd23c
#          EBX_once=0xf3d10ef1, EBP=0x10bc3f64 → dispatch hedefi 0x105811a0 (geçerli)
#   yama : [0x10615b7e]=0x33c6f10e @#128M → e'=0x00600000
#          → hedef = 0x10bc3f64 + 0x00600000 = 0x111c3f64 (EŞLENMEMİŞ)
#   TAHMİN: FETCH-UNMAPPED 0x111c3f64 @insn≈128,066,425-26 (doğum #128,066,654'ten
#          ~30 talimat ÖNCE — anahtar-imleç bağlaşımının orta-zincir kanıtı)
# KANALLAR: EIPS (doğum yazıcı + verdict siteleri) + keylog + img2 filtresiz + ring
cd /home/z/my-project
TAG=v402a
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128300000
export V373_PATCH=0x10615b7e:0x33c6f10e@128000000
export V373_EIPS=0x106abd42,0x1058d8f7,0x10bee879,0x1077055a
export V373_EIPSLO=120000000
export V373_EIPSHI=128300000
export V373_EIPLOGMAX=60000
export V373_KEYLOG=1
export V373_KLLO=128050000
export V373_KLHI=128200000
export V373_IMGRING2=400000
export V373_IMGFILT2LO=0x10000000
export V373_IMGFILT2HI=0x10c03000
export V373_IMGRING=0
export V373_YAZRING=100000
export V373_OKRING=100000
export V373_RINGEIP=1
export V373_SAYFAHARITA=0
export V373_TAG=$TAG
echo "KOŞU: $TAG — orta-zincir slot yaması doğrulaması (tahmin: crash 0x111c3f64 @~#128,066,425) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "PATCH|EIPS:|KEYLOG|OLAY|crash|bitti:" work/v378/log/$TAG.log | head -12
