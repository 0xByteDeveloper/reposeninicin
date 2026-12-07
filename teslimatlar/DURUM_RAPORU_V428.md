# DURUM RAPORU — V428 (2026-12-07)

## Turun Kanıtlanmış Başlıkları

### b118 ÇİFT EKSEN KESİN #2 + ZİNCİR DENKLEMİ (V428-1 / Y372)
v428u1 (bütçe 100,6M, iz #100,2M'den — 400.000 satır Δ≠1=0):
- commit @#100.506.091 — denklem farkı **+0 TAM** (baş + 16×boyut + 5)
- crc 0x66daaff7 — **sıfır fark** → **YASA 118/118 · DENKLEM 38/38**
- yürüyüş gövdesi: 218.016 talimat / 13.626 bayt = **16.0000 talimat/bayt**
- **YENİ ZİNCİR DENKLEMİ**: yürüyüş-başı[n+1] = yürüyüş-başı[n] +
  16×boyut[n] + 5 + **39.494** — üç ardışık boşluk tam (b116→b117→
  b118→b119); bölge konumları artık KAPALI ZİNCİR
- **İKİLİ-KATMAN DETERMİNİZM ÇAPASI** (ilk kez): 4 olay-günlüğü çapası
  (yazma/okuma/rdtsc/keylog önek birebir) + **ham iz örtüşmesi
  200.000/200.000 satır birebir** (v427u1.gz [100,2M-100,4M] ⊂ v428u1)

### ÜRETİCİ PROGRAMIN TAM TÜRETİMİ (V428-2 / Y373)
İz iki TAM üretici boşluğu içeriyordu; satır-satır karşılaştırma:
- **Program tamamen sabit**: talimat sayısı 39.494 = 39.494 · EIP
  dizisi %100 · EDI dizisi %100 · EBX/ESI/EDI/ESP/EBP %0,00 fark
- **Tek dinamik girdi**: adım 0 ECX = önceki bölgenin commit crc'si
  (0xc47251fc=b117 ↔ 0x66daaff7=b118)
- **Veri yolu dar**: EAX %6,2 · ECX %7,1 · EDX %16,2 fark — 126 kısa
  hesap penceresi
- **VM-yığını makinesi**: [EBP]=EDX · [EBP+4]=ECX · EDX=[ESP+EAX]
  (EAX-indeksli slot) · EAX=[EDI]+4 (1.418 sabit akış konumu)
- **Son materializasyon 7 olay**: crc → [ESP+0x1c] → crc →
  taban[EBP+4] → boyut → **[ESP+0x3c] yükleyici** → taban
- **Zincirleme kanıt**: b118 crc'si ve boyutu GAP-2 aritmetiğinde
  görünür → tanımlayıcı[n+1] = F(tanımlayıcı[n], sabit program)
- Y369 netleştirmesi: üretici SING dispatch'inden bağımsız düz-çizgi
  örtülü aritmetik (GAP içinde dispatch 0)

### SING HESAPLANMIŞ DISPATCH + KUYRUK SEMANTİĞİ (V428-4 / Y374)
- **Dispatch ÇÖZÜLDÜ**: `add edi,ecx → push edi; ret` — sonraki
  handler = EDI + şifre-çözülmüş dword; **statik tablo yok**
- **%100 talimat-seviyesi kanıt**: ΔEDI==ECX sitelerinde 82/82 ·
  83/83 · 77/77 · 76/76 · 76/76 · 67/67 · 61/61 (+4 site)
- **Kuyruk semantiği tam**: fetch → xor al,bl → baharatlama (dec?/
  ^0x48/neg/not) → **BL^=AL** → **[ESP+AL]=ECX (malzemeleştirici)**
  → dword fetch → ^EBX → not → +0x4fea55aa → neg → **EBX^=ECX** →
  add edi,ecx → push edi;ret
- **Çift yuvarlanan anahtar**: BL (bayt) + EBX (dword)
- **EDI ikili rol**: dış-gövde imleç (add edi,1/4) ↔ kuyruk dispatch
- **Y366 yorum düzeltmesi**: kuyruk kaydırması statik yapı değil —
  hesaplanmış atlamaların emergent deseni

### b119 KEŞFİ (V429 öngörüsü — üçlü örtüşme)
@#100.545.585 · taban 0x105bf081 · **31.040 bayt** · crc **0x1de9e7e4**
· commit @#101.042.230 (denklem) — yasa + denklem + zincir denklemi
üçlüsü örtüşüyor.

## Ölçüm Ekseni Ayrımı (Y375 — x1 sorusunun cevabı)
- V411'in %99,9+ sayıları **Katman 1** (akış anlaşılırlığı — tavan,
  V412'de de aynı); V412'nin %69,7'si **Katman 2** (TAM-RE, payload
  dahil ağırlıklı — o tur İLK ölçüldü). Düşüş değil, kapsam genişlemesi.
- Tek gerçek geri çekme V412 SING Katman 1 (99,5→99,3) — model
  düzeltmesi (dürüst ölçüm).

## Tamamlanma
MOB 92,0→**93,0** · SING 79,0→**80,5** · GENEL 86,8→**%88,0** · çatlak yok.

## Canlı Süreçler
- Kampanya shard-0: kontrol-noktası 165 birim tamam (son birim 87 dk —
  pahalı bölge), hit 0, beklenti ~3
- Orijinal dosya 14. tur: 9 deneme arka planda (~9,5 dk aralık)

## V429 Önerisi
1. b119 testi — bütçe ≥101,1M; commit @#101.042.230 · crc 0x1de9e7e4
2. Üretici F'nin 126 penceresinin kapalı-form çözümü (Y373 derinleştirme)
3. SING dış-gövde handler semantiği (Y374 modelinin dışsallaştırılması)
4. Kampanya sürdürme · 5. Orijinal dosya 15. tur

Teslim edilen dosyalar: DURUM_RAPORU_V428.md · v428_kritik_bulgular.json ·
v428_tamamlanma_analizi.json · Yontemler.md (Y372-Y375) · TotalGuided.md
