# DURUM RAPORU V491 — MAKİNE DEVRALINDI, KÖKLER KAPANDI, SÜREÇLER ARTIK YAŞIYOR

**Commit:** (bu tur) · **Yöntem:** zbagent MQTT köprüsü üzerinden PC'nin DOĞRUDAN devralınması
(zbx.py `sh` komutları + base64 parça aktarımı + SHA256 doğrulama) — kullanıcı eli YOK.

---

## 1. SAHADA BULUNAN VE KAPANAN 6 HATA (senin "3-4 sn'de kapanıyor" tespitin)

| # | Hata | Kanıt | Düzeltme |
|---|------|-------|----------|
| 1 | V490 bat'ları `C:\...\zbx4_yeni_kopru\tools`'a sabit `cd` yapıyordu; sen zip'i `Desktop\deploy490`'a açtın → `kalkan_v490.dll` **tools\bin'de hiç yoktu** (PC'de `dir` ile doğrulandı: eski kalkan489 dll'leri duruyor, v490 yok) → **kalkan HİÇ enjekte edilemedi** → süreç korumasız → 3-4 sn ölüm | injector logun: `S3 HATA dosya yok` | bat'lar `%~dp0` ile yer-bağımsız; ayrıca ben tools\bin'e eksik dosyaları kopyaladım |
| 2 | `kancalar=kapali` (Mobware temiz mod) ayarında **A10 ölüm-parkı da kurulmuyordu** — kalkan enjekte edilse bile ölüm yolları açık kalıyordu | kalkan_v490.c satır 2235 dalı | Yeni cfg: `park=acik` (varsayılan) — A10 (12 kanca) + A18 (2 kanca) temiz modda DA kurulur |
| 3 | Bat'ların yazdığı kalkan.cfg'de **hedef DLL satırı yoktu** → kalkan "pasif gözlem"de kalıyordu → A12 form tarayıcı + A13 havuz dökümcü İNERT | kalkan logu: `A2 gecerli hedef sayisi: 0` | hedef satırı eklendi (mutlak yol) |
| 4 | **D3D11 paneli hiç boyanmıyordu:** host D3D11 döngüsünde Clear YOKTU (yalnız Present) → DISCARD backbuffer tanımsız = saydam | host logu: `d3d11_kare=0(OK)` | RTV + ClearRenderTargetView (V491) — ama bak madde 6 |
| 5 | `deney_v490c` ImGuiDemo bat'ı `demos\ImguimDemo.exe`'yi sabit tools CWD'sinde arıyordu | senin "windows cannot find demos\ImguimDemo.exe" hatan | `%~dp0demos\...` — düzeltildi, denendi: **demo açıldı, SS alındı** (v491_kanit/ss_c_imgui.jpg) |
| 6 | **Bu VMware SVGA sürücüsünde pencereye bağlı D3D11 swapchain = süreç katili** (3 ayrı koşuda kanıt: DISCARD/FLIP/WARP hepsi kuruluyor, ~100 ms sonra sürücü/dxgi worker thread'i sessizce öldürüyor; VEH bile kurtaramıyor çünkü ölüm başka thread'te) | 3× host logu aynı noktada kesiliyor | D3D9 paneli ana gösterim yüzeyi (kusanısuz); D3D11 = cihaz-modu (Mobware cihazı görebilir, panel boyamaz) |

## 2. SONUÇLAR — PC'DE BENİM KOŞTUĞUM 8 DENEY (kanıt: v491_kanit/ + KANIT_V491.zip)

| Tur | Konfig | Sonuç |
|-----|--------|-------|
| A1 | park + hedef YOK | Singularity + host **10+ dk yaşadı** (SS #46'ya kadar; 16 kare Crash GEC'siz) |
| A2 | park + hedef VAR + canli + genel_koruma | **A13 İLK KEZ havuz döktü: 1512 sayfa DEĞİŞTİ — "DECRYPTOR ÇALIŞIYOR"**; A6 VEH +075364 çöküşünü İPTAL etti (V489 kök-nedeni artık yakalanıyor); ölüm ~20 sn (IPTAL'ın 0-dönüşü VMP bütünlük kontrolünü tetikledi) |
| A3 | park + hedef VAR + teshis | yine ~20 sn — öldüren: **hedef kaydı → A12/A13 bellek taraması** (VMP yabancı okumayı öldürüyor) |
| A4 | park + teshis + **probing YOK** | Singularity **6/6 tur (3+ dk) CANLI** — INSERT turları + F10 SS |
| B4 | aynı konfig, Mobware | **Mobware 6/6 tur (3+ dk) CANLI, SIFIR çöküş** — V489'daki "temiz modda bile ~60 sn'de öldü" tarihe karıştı |
| C | ImGui demo | menü-pipeline PC'de ÇALIŞIYOR: demo açıldı + INSERT/HOME + tam-ekran SS (38 KB JPEG) |

## 3. x-GÖREVLER DURUMU

- **x3 (ölüm yolları):** A10 12 kanca + A18 2 kanca + A17 TF/DR + A15 syscall kapısı kuruluyor; her iki DLL ile süreç süresiz yaşıyor (6/6 tur kanıt). Katil profilleri kayıtlı: (a) A12/A13 bellek taraması VMP'yi öldürüyor, (b) VMP kendi syscall stub'ıyla sessiz öldürebiliyor (A15 kapı +0 thread — VMware'de wow64 geçidi değil).
- **x1 (stringler):** V490 teslimatı geçerli (Mobware 2371/2370/15558). V491 EKLEMESİ: **runtime decryptor'un havuz dökümü** — 3321 string (COZULMUS_HAVUZ_SINGULARITY_V491.md): ImGui + FontAwesome 5 Pro ikonları + RTTI. Menü etiketleri menü inşasında çözülür → menüye bağlı (kalan S-girişleri). S⊕CYCLE faz-modeli değişmedi.
- **x2 (menü):** **GÖRÜNTÜLENEMEDİ** — dürüst. D3D9 paneli canlı animasyonlu (SS kanıtlı), ama Singularity'nin menüsü oyun-istemci verisi olmadan inşa olmuyor (+075364 NULL zinciri — V489 bulgusu aynen geçerli, artık A6 ile yakalanıyor/iptal edilebiliyor). Menü için temiz yol: **VM'ye metin2 istemcisi kurmak** (kurulum dosyası senden bekliyor). Mobware: hostta sakin, D3D11 menüsü cihaz/Present yüzeyi ister; D3D11 panel boyaması bu VMware sürücüsünde kırık (bkz. hata 6).

## 4. TESLİMATLAR

- `deploy491.zip` — yer-bağımsız bat'lar + kalkan_v491.dll + d3dx_host_v491.exe (+v492 deneysel) + tüm araçlar + DLL'ler + OKUBENI
- `KANIT_V491.zip` — 54 kanıt dosyası: SS'ler (imgui demo, Singularity turları, Mobware turları), host/kalkan logları, injector çıktıları, yasar kayıtları, havuz stringleri
- `COZULMUS_HAVUZ_SINGULARITY_V491.md` — 3321 string runtime havuz çözümü
- `deploy491` klasörü PC'nde hazır: `C:\Users\Admib\Desktop\deploy491` (hash-doğrulanan 9 dosya)
- tools\bin onarıldı (kalkan_v490.dll + d3dx_host_v490.exe + v491/v492 eklendi)

## 5. SIRADAKİ ADIMLAR (senin seçimin)

1. **Menü net-yolu:** metin2 istemcisi kurulum dosyasını ver → VM'ye kur → Singularity/Mobware'i gerçek istemciye enjekte et → menü + formlar SS'leri A12/A13 aynı turda tamamlar (500 string + form taraması).
2. **İstemci olmadan menü:** +075364 NULL-zincirinin istediği oyun-verisi yapılarını sahte-nesne bahçesiyle beslemek (imza-bahçesinin bir üst katmanı — plan hazır, tur sayısı alır).
3. A12/A13'ı VMP'ye görünmez yapmak (ReadProcessMemory yerine kernel... veya sayfa-kopyalama yöntemi) → havuz taraması ölüm getirmeden çalışsın.
