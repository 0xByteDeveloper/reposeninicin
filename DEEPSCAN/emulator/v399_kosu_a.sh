#!/bin/bash
# V399a: MOB TAM KOŞU — ÇİFT BÖLGE-FİLTRELİ İMG-RİNG (Görev 2+3 ortak kanıtı)
# Amaç: (1) ring1 = .retard0 [0x10154000,0x1054fe0d) — tam koşu boyunca kayıt-
#   düzeyi okuma (sayfa sayacı: tek sayfa/tek okuma 0x1017c000 — insn/eip/değer
#   düzeyine inilir; V398'in pencere-relatif "0 okuma" iddiası tam-koşu kanıtına
#   taşınır); (2) ring2 = ana rezerv [0x10782736,0x10b43a18) — 3.824 KB gerçek
#   akış-rezervinin TÜM fazlarda (pencere öncesi dahil) 0-okuma kanıtı.
# Emülatör: v373_diff.py V399 yaması (ikinci img-ring, pasif kayıt).
# Determinizm çapraz-kanıtı: v378m env birebir + sayfa_okuma kanal karşılaştırması
#   (beklenen: MBW @#128,141,565 · son #128,178,817 · sayfa sayaçları birebir).
cd /home/z/my-project
TAG=v399a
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
# V399: ring1 = .retard0 · ring2 = ana rezerv
export V373_IMGRING=400000
export V373_IMGFILTLO=0x10154000
export V373_IMGFILTHI=0x1054fe0d
export V373_IMGRING2=400000
export V373_IMGFILT2LO=0x10782736
export V373_IMGFILT2HI=0x10b43a18
export V373_TAG=$TAG
echo "KOŞU: $TAG — MOB c-kanalı + ÇİFT bölge-filtreli img-ring (retard0 + ana-rezerv)"
python3 scripts/v373_diff.py > work/v378/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC):"
grep -E "OLAY: MessageBoxW|V399|KOŞU-SONU|img-ring|crash|MAGIC" work/v378/log/$TAG.log | head -14
