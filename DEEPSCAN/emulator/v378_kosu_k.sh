#!/bin/bash
# V378k: C-KANALI TAM KOŞU + KOŞU-SONU TAM YAZMA DÖKÜMÜ (V385 Görev 2)
# Amaç: MBW/FreeLibrary/MAGIC_RET bölgesi (#128,141,566-#128,178,817) yazmalarının
#   insn-düzeyi kanıtı — V384'ün 1,492 sınıfı (olay_yazma ring'inin OLAY ANINDA
#   dökülmesi yüzünden görülmeyen bölge) değer-düzeyinden insn-düzeyine taşınır.
# Değişiklikler (v373_diff.py V385 yaması):
#   1) V373_YAZRING=200000 — stack_wr deque boyutu 100k→200k (kapsam ~#124.9M'ye geri)
#   2) KOŞU-SONU dökümü: {TAG}_son_yazma.json — koşu bittiğinde (MAGIC_RET) tüm
#      deque dökülür ⟹ kanal-sonu bölgesi DAHİL
# Ek kanca: EIPS 0x1073c3f4 (bsr bx,di — V385 motor düzeltmesi #12'nin canlı
#   doğrulaması: DI=0x7218 beklenir) + 0x10b8af1a (MBW call eax).
cd /home/z/my-project
TAG=v378k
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
export V373_TAG=$TAG
echo "KOŞU: $TAG — c-kanalı (yamasız) + koşu-sonu tam yazma dökümü (ring 200k)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "KEYLOG|OLAY ÖZETİ|V385|bitti:|crash|MessageBox|KOŞU-SONU" work/v378/log/$TAG.log | head -12
