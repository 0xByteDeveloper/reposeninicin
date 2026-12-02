#!/bin/bash
# V386-2a: V378L — C-KANALI TAM KOŞU + KOŞU-SONU TAM OKUMA DÖKÜMÜ
# Amaç: yazmanın okuma-tamamı. olay_okuma.json OLAY ANINDA (MBW @#128,141,565)
#   döküldüğünden MBW/FreeLibrary/MAGIC_RET bölgesi (#128,141,565-#128,178,817)
#   OKUMALARI orada yoktu (v378c ring'i #128,096,430'da bitiyordu). Bu koşu:
#   1) V373_YAZRING=200000 (v378k ile aynı — yazma çapraz-kanıtı sürer)
#   2) V373_OKRING=200000 (stack_rd boyutu env'e taşındı — varsayılan aynı)
#   3) KOŞU-SONU {TAG}_son_okuma.json — kanal-sonu bölgesi okumaları DAHİL
# v378k ile birebir aynı env (determinizm çapraz-kontrolü): EIPS kontrol
#   noktaları (bsr bx,di @0x1073c3f4 + MBW call eax @0x10b8af1a) korunur.
cd /home/z/my-project
TAG=v378l
mkdir -p work/v378/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v378
export V372_BUDGET=128200000
export V373_KEYLOG=1
export V373_KLLO=128050000
export V373_KLHI=128200000
export V373_EIPS=0x10bca98a,0x105824ee,0x1073c3f4,0x10b8af1a
export V373_EIPSLO=128000000
export V373_EIPSHI=128200000
export V373_EIPLOGMAX=30000
export V376_KLO=128120000
export V376_KHI=128180000
export V373_YAZRING=200000
export V373_OKRING=200000
export V373_TAG=$TAG
echo "KOŞU: $TAG — c-kanalı (yamasız) + koşu-sonu tam okuma dökümü (ring 200k)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "KEYLOG|OLAY ÖZETİ|V385|V386|bitti:|crash|MessageBox|KOŞU-SONU" work/v378/log/$TAG.log | head -14
