#!/bin/bash
# V432-1: b123 ÖNGÖRÜ TESTİ — zincir 8/8 + (Y385 bütçe-payı üst-seviyesi).
# Zincir 8. boşluk öngörüsü (V431-1D3): b122 commit 102.235.335 + 39.494
#   = yürüyüş-başı @#102.274.829 (b123).
# BÜTÇE 103.70M (V431 planındaki ≥102,32M'nin üstünde) — gerekçe (Y385):
#   bütçe yalnız hedef komiti değil, SONRAKİ zincir öngörüsünü ve onun
#   gövdesini de kapsamalı. Görülen en büyük gövde 42.737 bayt (b120):
#   commit_123 ≤ 102.274.829 + 16×42.737 + 5 = 102.958.7M;
#   b124 yürüyüş-başı ≤ 102.998.2M; b124 komiti (en kötü durum) ≤ 103.68M.
#   → 103.70M ile b123 komiti + b124 yürüyüş-başı + b124 komiti TEK KOŞUDA.
#   Gövde küçük çıkarsa (b122: 67 bayt) aynı iz onlarca döngü daha ileriyi
#   görür — her döngü üç-eksen (yasa+denklem+zincir) doğrulaması malzemesi.
# ORTAM HİZALAMA: V372_UZA0=0 — v431u1'in EFFECTIVE ortamıyla birebir
#   (v431u1'de pefile kaybı nedeniyle .UzA0 enjeksiyonu yapılamamıştı;
#   v430u1 ↔ v431u1 çapaları, enjeksiyon açık↔kapalı farkının izlenen bandı
#   etkilemediğini zaten kanıtladı). pefile yeniden kuruldu; .UzA0 bölgesi
#   (RVA 0x154000+) okunmadan enjeksiyon davranışı önemsiz — kapalı tutuldu.
# TRACE_FROM=101.0M: v431u1 iziyle [101.0M, 102.26M] TAM-BAND çakışması
#   (1.26M satır — ALTINCI ham-iz determinizm çapası, tarihin en genişi:
#   önceki izin TAMAMI) + 4 olay çapası (önek birebir).
# İçerdiği bantlar: GAP-5 kuyruğu + b123 yürüyüşü + komiti + GAP-6
#   (üretici kapalı-form doğrulaması için 3. bağımsız örnek) + b124
#   keşfi + V433 öngörüsü → iz ~2.7M satır.
cd /home/z/my-project
TAG=v432u1
mkdir -p work/v393/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v393
export V372_BUDGET=103700000
export V372_UZA0=0
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=1
export V373_TRACEREG=1
export V373_TRACE_FROM=101000000
export V373_TRACE_MAX=0
export V373_KEYLOG=1
export V373_KLLO=0
export V373_KLHI=103700000
export V373_YAZPLO=0
export V373_YAZPHI=103700000
export V373_YAZRING=2000000
export V373_OKRING=2000000
export V373_TAG=$TAG
echo "KOSU: $TAG — b123 testi (bütçe 103,70M, iz #101,0M'den, UZA0=0) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v393/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
gzip -c work/v393/${TAG}_tamiz.txt > work/v393/${TAG}_tamiz.txt.gz &
grep -E "TAM İZ|KEYLOG|OLAY|bitti" work/v393/log/$TAG.log | tail -6
