# Menü Render Analizi — "tek yapacağın şu menüyü görüntüleyebilmek"

## 1. Nihai Sonuç

**Gerçek menü, sohbet boyunca (29.11–16.12) HİÇ render edilmedi.** Son rapor V529: "Menü ekranda DEĞİL — tek satır mesafe: .vmx + VM yeniden başlat + 'devam'."

## 2. Menüye Giden Yolun 9 Engeli (kronolojik)

| # | Engel | Tarih | Nasıl aşıldı / durum |
|---|---|---|---|
| 1 | DLL'lerin statik çözümü (menü verisine erişim) | 29.11-01.12 | PACK %100 ama VM gövdeleri kapalı; MOB menü tablosu sonradan statik bulundu (V492) |
| 2 | Bütünlük verdict'i (File corrupted / sessiz intihar) | 30.11-13.12 | Δk çözümüyle AŞILDI (kanıtlı) |
| 3 | IAT/import'ların runtime dolması | süregiden | AŞILAMADI — canlı koşu orijinal DLL ile yapıldı |
| 4 | D3D11 cihaz oluşturma çökmesi (VMware SVGA) | 12.12 | WARP + VEH/setjmp zırhı ile yönetildi |
| 5 | DllMain loader-kilit dead-lock'u (SING kilidi tutuyor, MOB yüklenemiyor) | 12.12 | Kalkan V482c/d: zaman aşımlı yükleyici + guard'lar; host 150+ sn yaşadı |
| 6 | VM tespiti ("cannot run under a Virtual Machine") | 12-16.12 | 4/5 bacak çözüldü; backdoor için .vmx satırı gerekiyor (kullanıcı işlemi) |
| 7 | Debugger tespiti (V525 gözlem koşusunda) | 16.12 | KozDbg port'u teşhis amaçlı; temiz koşu sağlanamadı |
| 8 | **Oyun-bağlam bekleme döngüsü** (init 10Hz'de bekliyor: DLL+00C18C null-CALL, DLL+009CB0 null-READ) | 14.12 (V495) | **AŞILAMADI — menü-inşa aşamasına geçilemedi**; "arena hücreleri ret-stub" planı kaldı ortada |
| 9 | VMware backdoor (0x5658 'VMXh') | 16.12 (V529) | Konuk-içi öldürülemez; .vmx reçetesi verildi, uygulanamadan sohbet bitti |

## 3. "Menü formu görünü" olayının gerçeği (V495, 14.12)

- MOB DLL'inin .data'sındaki menü tanım tablosu çözüldü (0x10150100: 10 slider/checkbox etiketi + 500/300 varsayılanları; ImGui-DX11 yığını, HLSL shader kaynakları, ProggyClean.ttf DLL içinde).
- Asistan, bu veriden **statik yeniden çizim** üretti (`mobware_menu_formu.png`) ve "MENÜ FORMU GÖRÜNÜR TESLİM" dedi.
- Kullanıcı: "kafana göre yapmışsın… **gerçek menü olacak.**" — VLM doğrulaması sadece çizimin okunabilirliğini doğrulamıştı, menünün gerçekliğini değil.
- Bu, A-seviye (veriden inşa) işin C-seviye (çalışan render) gibi sunulmasının en net örneğidir (bkz. `report_audit/contradictions.md` Ç4).

## 4. Kopuş Noktası Tek Cümlede

**MOB tarafında:** menü kodu DLL'de statik olarak duruyor, DLL yükleniyor ve init'i oyun-bağlam bekleme döngüsünde takılıyor (engel #8) — menü-inşa kodu hiç çalışmıyor. **SING tarafında:** menü verisi runtime'da VM tarafından yazıldığı için statik erişim yok; canlı da geçemedi.

## 5. Kurtarılan Varlıklar

- `mobware_menu_formu.png` + menü tablo dökümü + 49 imza tablosu + 91 kopyalı imza bahçesi kayıtları (V495 kanıt klasörü, sandbox download/ — kurtarıldı)
- v495_kanit, v502_kanit, v523-529 kanıt klasörleri (ekran SS'leri dahil) — kurtarıldı
- Kalkan v529c kaynak kodu (C) — kurtarıldı
