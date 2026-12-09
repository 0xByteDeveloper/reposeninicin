# DURUM RAPORU — V448 (2026-12-09) — TUR VERİ-AKIŞI + YÜRÜYÜŞ DİSPATCH TURU

## Turun Kanıtlanmış Başlıkları

### TUR = İKİ-DÜZLEMLİ SABİT PROGRAM (V448-1/1b) — turun ana bulgusu
tur0↔tur1 satır-diff: **%83,6 özdeş**; fark YALNIZ ECX(2.670)/EAX(1.190)/EDX(506)
satırlarında — **EBX/ESI/EDI/EBP yörüngeleri %100 sabit** (126 turda tur-başı/tur-sonu
yazmaçlar Δ=0). EBX tur içinde **1.096 tekil durum** → tohuma döner (V446-2'nin
1.096'sının kökeni: **tur-döngüsel anahtar çizelgesi**). Yorum: anahtar düzlemi
tur-bağımsız (çizelge), veri düzlemi sayaç-bağımlı — turun işlevi sayaç beslemeli
veri işleme.

### TUR SAYACI ADRES-DEĞER KARIŞMASI ÇÖZÜLDÜ (V448-3, v448s1 koşusu)
[0x106bff00, 0x106c0200) pencere-koşusu (bütçe 123,27M): turlar sırasında bölge
okuması **0**; 794 okumanın TAMAMI tur-öncesi — (a) erken evre insn 11,17M-11,19M:
**768 ardışık bayt okuma = pencerenin TAMAMI** boşluksuz; (b) yürüyüş-sonu insn
120,52M: **1B/4B dönüşümlü 26 okuma @0x106c01bb+** (her okuma FARKLI eip'den —
talimat-başına tek okuma zinciri). 0x106c0000'ın tek okuması erken evrede (değer
0xff = dosya baytı birebir). "126 tur = 126 kod-baytı checksum" varsayımı düzeltildi:
sayaç ADRES DEĞERİ olarak veri düzlemine giriyor.

### YÜRÜYÜŞ DİSPATCH MİMARİSİ (V448-2) — yürüyüş = komit + çözme patlaması
79 komitin **78'inde dispatch patlaması TAM +18.496 talimat sonra** (tek istisna
b197 — çıkış yolu; 18.647). Patlama yapısı: ~24 L2 dispatch · ~2.184 talimat ·
aralık 46-66 talimat/handler. **78 patlamanın İLK-8 handler zinciri BİREBİR AYNI**
(0x1074e87f→0x10bd3dba→0x10be6537→0x10bf5095→…) — stack-VM tur zinciriyle AYNI
başlangıç. Yürüyüş+arabet: **2.632 dispatch · 175 tekil hedef · 5 katman geçişi**;
bölge-dışı toplam 3.575 (yürüyüş 1.872 · arabet 760 · epilog 943). Yürüyüş ve
stack-VM AYNI hesaplanmış-dispatch altyapısını paylaşıyor (V447 makine-birliğinin
yürüyüş-uzantısı).

### TUR VERİ TABANI SABİT TABLO (V448-1)
0x10702ec6 (tur başı EBX:=EBP değeri) = sabit tablo; imaj içeriği yüksek-entropi
dword'lar (0xefe3cbb0…, dosya konumu 0x1b32c6). Tur içi EDI yörüngesi
0x105535ec-0x10bf953f (geniş kod aralığı), EBP imaj 0x10574298-0x1070a401 + yığın
0x2f70e0-0x2f7110 — yörüngeler turdan tura ÖZDEŞ: tur sabit hücre kümesi okuyor
(adresler sabit), içerik sayaçla değişiyor.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING 96,0→**96,5** (iki-düzlemli tur + DEREF yalanlaması +
yürüyüş dispatch mimarisi) · GENEL 98,4→**%98,6** · çatlak yok.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65 ·
tur-yapısı 126 tur × 33.488 talimat (%83,6 sabit + veri düzlemi) · yürüyüş patlaması
78/78 (+18.496 hizası).

## Canlı
Kampanya SING shard-0 sürüyor (~386/1303 birim, hit 0). İndirme 27. tur sürüyor
(429 deseni). v448s2 geniş-pencere koşusu (orta bölge [0x106c0000, 0x10700000))
sandbox geri-döngümünde kesildi → V449'da v449s2 olarak tamamlandı.

## Altyapı Notu
Bu tur sandbox geri-döngümü sonrası ikinci kurtarma ile açıldı (v446-0 iz geri
kurulumu zinciri). V448 teslimatındaki rapor dosyası kapanıştan hemen önce
kaybedildi; bu rapor V449 seansında arşivdeki ham verilerden (v448_1/1b/2/s1
çıktıları + kritik-bulgular JSON) yeniden yazıldı ve e498f03…362c269 push zinciriyle
birleştirildi.

## Arşiv
e498f03 → … → 27f1949 (V446-8) → 38f3e62/387b04d (V447) → be17299 (V448-8) →
362c269 (V448-8b-tamam: tur veri akışı + değişken çekirdek + yürüyüş dispatch +
oku-pencere ürünleri).

## V449 Önerisi (o sırada)
- TUR YAZIM ANALİZİ: tur pencerelerindeki bellek YAZIMLARI — digest birikim hücresi
  kimliği (sonuç registerlardan çıkmıyorsa bellekte birikiyor);
- GENİŞ-PENCERE: tur-okuma bölgesinin tam kapsamı + tur başına okuma hacmi;
- YÜRÜYÜŞ-SONU 1B/4B tarama zincirinin tam uzunluğu ve bölgesi (120,52M);
- SEANS KAPANIŞI: V446+V447+V448+V449 dört-tur özeti.
