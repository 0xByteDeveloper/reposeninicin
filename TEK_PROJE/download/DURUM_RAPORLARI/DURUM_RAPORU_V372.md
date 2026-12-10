# DURUM RAPORU — 1 Aralık 2026 (V372 başlangıcı)

## SORU: "DLL'LERİ TEK TEK % KAÇ ÇÖZDÜN?"

### Ham gerçek: payload'ın tamamı hâlâ şifreli — % ölçümü FAZ bazında yapılmalı

Her iki DLL'de de asıl kod (`.text/.rdata/.data` + VM bölümü) **dosyada hiç yok** (RSZ=0, hepsi
runtime'da deşifre edilip yazılıyor). Dosyada olan tek şey: 7 MB paket verisi + 2 KB loader stub.
Yani "çözme" = önce kabuğu aşmak (emülasyon sadakati), sonra deşifre fazını tetiklemek, sonra hasat.

### Faz-bazlı ilerleme

| Faz | Singularity_final.dll | metin2-mobware-v3.dll |
|---|---|---|
| 1. Ortam kontrolleri (WoW64, WinSta, OSBuild, export yürüyüşleri) | ✅ %100 | ✅ %100 |
| 2. Anti-emülasyon kapıları (6× Heaven's Gate, 2.4M 64-bit talimat) | ✅ %100 | ✅ %100 |
| 3. VMP dosya-bütünlük checksum'ı | ✅ GEÇİLDİ | ⏳ %50 — kontrol anlaşılır, **bypass sırada** (dosya gerçekten yamalı, mesaj meşru) |
| 4. İstisna-tabanlı kontrol akışı (NtRaiseException/SEH/VEH) | ⏳ %0 — SIRADA (sondurucu blok) | ⏳ %0 |
| 5. Bölüm deşifresi (runtime, ~5.25 MB / ~5.56 MB materialize olur) | ⏳ %0 | ⏳ %0 |
| 6. OEP + IAT rebuild + hasat | ⏳ %0 | ⏳ %0 |
| 7. VM devirtualizasyon (769 / 515 giriş) | giriş listeleri çıkarıldı (~%5) | giriş listeleri çıkarıldı (~%5) |

### Byte-ağırlıklı toplam (kabul: kabuk+altyapı ≈ dosyanın zahmetinin %40'ı)

| DLL | Kabuk aşma | VM altyapı anlayışı | Payload deşifre | **TOPLAM** |
|---|---|---|---|---|
| Singularity_final.dll | %90 | %45 | %0 | **~%14** |
| metin2-mobware-v3.dll | %85 | %45 | %0 | **~%13** |

**Kritik nokta:** %5→%60 sıçraması TEK adımda olur — istisna fazı geçilip deşifre tetiklendiği an
~5.5 MB okunabilir kod tek seferde materialize olacak. O ana kadar ilerleme "yavaş" görünür; o andan
sonra devirtualizasyon saf veri işine döner.

## SORU: "MOBWARE 'File corrupted!' MESAJI İYİ Mİ KÖTÜ MÜ?"

**İYİ — ve atlanması gerekiyor (atlanabilir).** Analiz detayı:

1. Mesaj VMP'in **dosya-bütünlük checksum'ı** — görevi dosyanın derleme-sonrası değiştirilip
   değiştirilmediğini kontrol etmek. Bizim kopya GERÇEKTEN yamalanmış (crack) → kontrol DOĞRU çalışıyor.
2. Yani mesaj "hata" değil, **korumanın doğru cevabı**. Tam analiz yapsak da kalkmaz — çünkü
   orijinal baytlara sahip değiliz; hesaplanan checksum her zaman beklenenden farklı olacak.
3. **Çözüm = bypass:** checksum karşılaştırmasının sonucunu üreten VM karar noktasında
   (a) beklenen-değer slotunu hesaplanan değerle değiştirmek, veya (b) karşılaştırma sonucunu
   zorlamak. İkisi de kalıcı: mesaj kalkar, akış deşifre fazına devam eder. Bu, crack'lenmiş dosyayı
   analiz edilebilir hale getirmenin standart yolu — Singularity'de buna gerek yok (temiz, geçti).

## SORU: "PUSH DURUMU?"

Bu dosyayla birlikte **orijinal VMP DLL'leri de ilk kez pushlanıyor** (önceden sadece UNPACKED
kopyalar + giriş listeleri + scriptler + artefaktlar vardı). Push geçmişi:

| Commit | Tur | İçerik |
|---|---|---|
| 7736768 | V367/V368 | K-zinciri emülatörü, VM protokolü, 6 ortam kontrolü |
| 1d8a82d/82842a5 | V369 | Gerçek bellek modeli, kapı anatomisi, PARTIAL_REVERSED |
| 8ca201d | V370 | Error-3 merdiveni, UOI_FLAGS/sıralı-export düzeltmeleri |
| 0ee80b2 | V370b | Heaven's Gate keşfi, OSBuild/TSC matrisi |
| ae778ae | V371 | Köprü üretimde, mobware=cracked hükmü, Singularity checksum geçti |
| (bu) | V372 | Orijinal DLL'ler + durum raporu + istisna fazı çalışması |

## V372 PLANI (bu tur)

1. ✅ Durum raporu + orijinal DLL push
2. Singularity istisna fazı: NtRaiseException çözümleme anı + SEH/VEH kurulum izi
3. İstisna sevkiyatı inşası (UC_HOOK_INTR + NtRaiseException/NtContinue + SEH zinciri)
4. mobware checksum bypass (beklenen-değer yakalama + yama)
5. Checksum-sonrası faz: bölüm deşifresi, OEP avı, VM tablo hasadı
6. Her kilometre taşında push
