# DURUM RAPORU — V486 (2026-12-13) · F TABLOSU: 18 KANITLI ÇİFT + D3D PANEL DENEYLERİ

**Tur emri:** (1) "metin2 olmadan d3d panelde koş — milyonlarca pvp var, offsetler farklı";
(2) "İş-1'de stringleri çözdün mü? algoritmasını çözdün mü? çözmediysen full çöz"; (3) devam.

## 0) ÖZET
| İş | Durum |
|---|---|
| İş-1 F tablosu | 18 kanıtlı çift (V485: 8) — 'Name: %s' + 'DriveName' + 'generic' + '3.11.3' imzaları; kalan ~20 dürüst |
| D3D panel koşusu | 3 zincir (kal8/9/10); kalkan-önce sırası + cikis_guard kanıtlandı; +0x75361 VEH'i aşıyor — havuzlar oyun dışı çözülmüyor |
| Senkron + push | bu commit |

## 1) YÖNTEM ZİNCİRİ (bu tur)
1. Tohum-A ('Name: %s') → 18× birebir konum (joker arama)
2. 'DriveName' imza eşleşmesi → D,r,i,v (+ 'generic' çapraz-doğrulaması: r=32, i=16 iki çapada da aynı)
3. '3.11.3' → 3, ., 1
4. Tekrar-kalıp madenciliği (26-bayt periyot) + bağlam dökümü
5. Trigram-LM tırmanışı ×2 — kalan bilinmezlerde BAŞARISIZ (dürüst; tahminler çözüme dahil edilmedi)

## 2) KALAN YOL (sıradaki tur önerisi)
1. **VEH +0x75361 nedeni** — kalkan logu sessiz kalıyor; çifte-hata (VEH içinde AV) şüphesi.
   Kalkan'a VEH-içi güvenli-okuma yaması → süreç yaşarsa menü inşası belki tetiklenir.
2. **Çok-dil tablosu** — .rdata'da 'en fr de it pt ru nl ar' kodları var; `?sName`/`??e :?ea?s`
   satırları fr/de/it satırları olabilir (fr two-nokta öncesi boşluk deseni!).
3. Oyun-içi döküm (gerçek istemci) — F'yi tek geçişte verir.

## 3) DOSYALAR
- SIFRELI_STRINGLER_SINGULARITY_V486.md · COZULMUS_STRINGLER_SINGULARITY_V486.md
- METRIK_DENETIMI_V486.md · kanıt: scripts/v486_sdumps/, scripts/v486_*.py
- kalkan.c (cikis_guard=acik modu) · dump_host2.c (uzun izleyici)
