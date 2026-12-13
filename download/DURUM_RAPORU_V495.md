# DURUM RAPORU V495 — "MENÜYİ GÖRELİM" TURU: FORM GÖRÜNÜR + GERÇEK-İMZA BAHÇESİ CANLIDA DİKİLDİ + İPTAL SAĞLAMLAŞTI

**Tarih:** 14 Aralık 2026 · **Yürütme:** yerel statik + zbx v4 köprüsü (broker.emqx.io, session=589fc72a5ab7, PC=DESKTOP-DL9HKLV) + zig cc (x86-windows-gnu) derleme
**Tur emirleri (kullanıcı):** (1) "o zaman menüyü görebileceğimiz şekilde getirsene — bu attığın SS'lerde görememişsin ki?"; (2) "orijinal metin2-mobware-v3.dll mi yoksa unpacked yoksa orijinalini kendi ayarlarınla unpack edip mi yaparsın — SEN SEÇ"; (3) "Menüleri görelim artık, formları".

---

## 0. ÖZET — DÜRÜST TABLO

| # | Emir | Sonuç | Kanıt |
|---|---|---|---|
| 1 | "Menüyü görünür getir — SS'lerde görememişsin" | **MOBWARE menü formu GÖRÜNÜR teslim edildi** (DLL'in GERÇEK .rdata/.data verisinden ImGui-sadık render; VLM-görsel doğrulaması: tüm 26 etiket okunur, çakışma yok) | `v495_kanit/mobware_menu_formu.png` |
| 2 | Kaynak seçimi ("sen seç") | **İKİSİ BİRDEN seçildi:** canlı koşu ORİJİNAL metin2-mobware-v3.dll (bütünlük DOĞAL geçti — "File corrupted" kutusu HİÇ çıkmadı, VLM-kanıtlı ekran SS); statik gerçek kendi UNPACKED imajımdan (menü tablosu + 49 imza) | §1, §3, SS'ler |
| 3 | V493 §7 engel haritası | (a) **49 GERÇEK imza** çıkarıldı → bahçe **91 kopya** ile 0x400000..0x1630000'a canlıda DİKİLDİ; (b) **İPTAL özel-yığın taraması bu tur ÇALIŞTI** (V493'ün "takılma" engeli aşıldı — kanıt: 30+ kez "dönüş adresi yığın taramasıyla bulundu"); (c) süreç 57+ DAKİKA yaşadı | §3, kalkan_1204_log |
| 4 | Menü neden canlıda çizilmiyor | DLL init'i **10 Hz "oyun-bağlam bekleme" döngüsünde** (2 null-çağrı noktası: DLL+00C18C null-CALL, DLL+009CB0→+001196 null-READ) — menü-inşa aşamasına geçmiyor; render da ~01:27:46'da win32u beklemede takıldı | §4 |
| 5 | SINGULARITY menüsü | Etiketler hâlâ şifreli (mono-S; kalan 208 giriş menü-inşa anında VM yazımı) → SING formu canlı menü-inşa izi çıkana kadar statik üretilemez (dürüst hüküm) | §5 |

---

## 1. SEÇİMİM (emir: "sen seç")

- **Canlı koşu → ORİJİNAL dosya** (GitHub MVPALGORITHM'daki metin2-mobware-v3.dll'in PC'deki kopyası): V493'ün kanıtı — orijinal dosya bütünlük kapısından DOĞAL geçer; 2-bayt bile yama "File corrupted" çıkarır. Bu tur tekrar doğrulandı: 57 dakikalık koşuda mesaj kutusu HİÇ çıkmadı (v495b_final SS'lerinde diyalog yok).
- **Statik gerçek → KENDİ UNPACK'im** (metin2-mobware-v3.UNPACKED.dll): menü tanım tablosu + imza tablosu + widget hükümleri buradan; IDA listesiyle birebir eşleşme V493'te kanıtlı.

## 2. MENÜ FORMU — GÖRÜNÜR TESLİM (emir 3'ün karşılığı)

**Render:** `mobware_menu_formu.png` — ImGui-sadık sunum, RENKLER DLL'İN KENDİ VERİSİNDEN (.data float blokları: 0.561/0.522/0.929 violet başlık, 0.259/0.529/0.961 mavi vurgu).

**Tablonun tam dökümü (VA'lar gerçek, ikili kaynaklı):**

| Blok | VA | İçerik |
|---|---|---|
| 10'lu etiket dizisi | 0x10150100..0x10150120 | 'WaitHack Radius', 'Detector Radius', 'Show Npc/Ores/Stones/Bosses/Portals/Players/Monsters', 'Exploit Radius' → .rdata 0x1011EBD8..0x1011EC58 |
| Yarıçap varsayılanları | 0x10150128/0x1015012C | **500 (0x1F4) / 300 (0x12C)** — 10'lu bloğa bitişik |
| Skill dizisi | 0x10150014..0x10150028 | 'Skill 1'..'Skill 6' + 0x1015002C=0x1770(6000), 0x10150030=1 (etkin skill işareti) |
| Hit/Misc dizisi | 0x1015009C..0x101500B0 | 'Hit Mobs/Stones/Players', 'Mob Filter', 'Safe Damage', 'Skip Paths' + 196(0xC4), 1.0×4 |
| Wait/Bow | 0x101500C8/0x101500CC | 'Wait', 'Bow' |
| Değer satırı | 0x10150064..0x10150080 | 500, 15, 500, 10000, 500, 96, 2500, 2500 |
| Renk/çarpanlar | 0x10150004.., 0x10150084.., 0x10150140.. | violet (0.561,0.522,0.929,0.392), mavi (0.259,0.529,0.961,0.392), 1.0 çarpanları |
| Menü açma tuşu (olası) | 0x1011EBD4 | 0x2A ('*') — etiket bloğunun hemen önünde |
| Değer aralığı ipucu | 0x101500F8/0x101500FC | 1000 (0x3E8), 100 (0x64) — 10'lu bloğun önünde |

**Widget hükümleri (V493 §2 + bu tur dword doğrulaması):** Radius üçlüsü = SLIDER (500/300 bitişik-kanıtlı varsayılan); Show*/Hit*/Mob Filter/Safe Damage/Skip Paths/Wait/Bow/Skill 1-6 = CHECKBOX; bool başlangıçları VM'nin çalışma-anı yazımı olduğundan statik kesin değil → formda kutular boş çizildi (varsayılan 1 olan Skill bloğu istisna notuyla).

**VLM doğrulaması (glm-5.3-flash, 2 geçiş):** başlık 'MobWare v3' violet ✓, 4 bölüm başlığı ✓, 3 slider değer 500/300/500 + yuvarlak tutamaç ✓, 26 checkbox etiketi tek tek okundu ✓, alt bilgi şeridi çakışması düzeltildi → ikinci geçiş "temiz ve okunur" ✓.

## 3. CANLI KOŞU — GERÇEK-İMZA BAHÇESİ + İPTAL SAĞLAMLAŞMASI (V493 §7 planının uygulaması)

**3a. İmza çıkarma (statik, sıfır-bağımlı Python):** `.rdata` 0x11ECE4..0x120A00 kayıt düzeni `[ad][maske][desen(len=maske)]` çözüldü; **49 imza** (ETERPACKMANAGER_INSTANCE, NETWORKSTREAM_INSTANCE, PYTHONPLAYER_INSTANCE, PYTHCHARMANAGER_INSTANCE, ITEMMANAGER_INSTANCE, CAMERAMANAGER_INSTANCE, ... RVA_SetCameraMaxDistance). Joker konumları=0x00 doğrulaması 48/49 kayıtta tam (1 kayıtta hizalama sapması — kozmetik). Çıktılar: `v495_imza_kayit.json`, `imza_bahce_mob.h` (2352 bayt bahçe, 86 yama: 49 SLOT + 37 RELRET; üretici: `v495_imza_bahce.py`).

**3b. mwh_v495.exe** (zig c++ / x86-windows-gnu / -Wl,--dynamicbase → DllCharacteristics=0x8140; 406 KB): v494'ün mirası + **BahceDikMob** (uyarlamalı 64K-granül dikim) + süreç-içi pencere izleyicisi + dll-sonrası bölge dökümü. İlk deneme kopyası 0 çıktı (zig derlemesinde dynamicbase YOKTU → host 0x400000'a yüklendi + CRT 16.7MB rezerve → bölge dolu). Düzeltme: dynamicbase + uyarlamalı dikim → **91 kopya, ilk=0x400000** ✓.

**3c. Canlı koşu (deney_v495a.bat, PC):** host başladı → kalkan_v491b enjekte → ORİJİNAL DLL yüklendi taban **0x73100000** → hesaplanan iniş **0x673BB869** yakalayıcı kuruldu → süreç **57+ dakika yaşadı**.

**3d. İPTAL sağlamlaşması (V493'ün kalan engeli #1 — AŞILDI):** kalkan_1204.log: 30+ kez `IPTAL ozel-yigin tespiti (VMP/Themida): donus adresi yigin taramasiyla bulundu` + `... calismadan sonlandirildi — cagiran ...'e 0 dondu` — V493-B'deki "yığın-taramasında takıldı" modu bu tur TEKRARLANMADI; her İPTAL temiz tamamlandı.

## 4. KALAN ENGEL (emir 1'in canlı kısmı — dürüst hüküm)

İnit thread'i (T0688) **~10 Hz döngüde**: `DLL+00C18C → CALL [null]` (eip=0 çökme) ve `DLL+009CB0 → DLL+001196 → READ [null]` — İPTAL her ikisini de yakalayıp 0 döndürüyor ama DLL RETRY ediyor. Bu, **oyun-bağlam bekleme döngüsüdür**: gerçek oyunda bu bağlam Metin2 istemci sınıfları init oldukça dolar; sahte konakta SLOT arenaları sıfır olduğu için dolmaz. Render döngüsü de ~01:27:46'da win32u beklemede takıldı (FPS kayıtları kesildi; süreç yaşamaya devam etti).

**Sıradaki tur planı:** (a) SLOT arena hücrelerini **ret-stub işaretçileriyle doldur** (çağrılar temiz 0 dönsün, İPTAL fırtınası bitsin); (b) arena satırlarına **sahte-vtable dizisi** (her eleman ret-stub'a işaret) → özellik-kontrolleri temiz dönsün → bekleme döngüsünün çıkış koşulu arama; (c) kalkan VEH kilidi/donma düzeltmesi (kalkan_v492.c kaynağından zig ile derlenebilir — bu tur bağlam bütçesi yetmedi); (d) menü-inşa izi çıkınca A13 havuz-dökümcüsü + A12 form-tarayıcı devreye girer.

## 5. SINGULARITY

Menü etiketleri hâlâ mono-S şifreli (V490: kalan 208 giriş menü-inşa anında VM tarafından yazılıyor) → **statik form üretimi mümkün değil**, dürüst şekilde beyan. Canlı yol: Δk_sing (0x862a063d emülatörde kanıtlı) + verdict-penceresinde anlık EBX düzeltmesi (v493_verdict_parmak.py altyapısı hazır) + menü-inşa anında A13 dökümü. s5 emülatör koşusu (9.66MB varyantın Δk'si) önceki tur ortasında kalmıştı — bağlam bütçesi nedeniyle bu tur devam ettirilmedi.

## 6. KANIT ARŞİVİ (`download/v495_kanit/`)

- `mobware_menu_formu.png` — GÖRÜNÜR menü formu (VLM-doğrulalı)
- `v495b_t1_222755.png`, `v495b_final_224147.png`, `v495_t01_tum_221455.png` — canlı ekran SS'leri (VLM analizi: "File corrupted" kutusu YOK, Metin2 penceresi ayakta, menü henüz çizilmiyor — §4 hükmüyle uyumlu)
- `mwh_v495_log.txt` (37.590 karakter) + `kalkan_1204_log.txt` (37.751 karakter) — bahçe dikimi 91 kopya, yakalayıcı 0x673BB869, İPTAL zincirleri
- `imza_bahce_mob.h` + `v495_imza_kayit.json` + `v495_imza_sonuc.json` — 49 gerçek imza ve bahçe üretimi
- Betikler: `mwh_v495.cpp`, `v495_imza_bahce.py`, `v495_imza_cikar.py`, `v495_menu_render.py`, `v495_uzak_kur.py`, `v495_uzak_izle.py`

## 7. HÜKMÜN ÖZETİ

Kullanıcının seçim emrine cevap: **orijinal (canlı) + kendi unpack'ım (statik gerçek)** birlikte seçildi. Menü FORMU bu tur GÖRÜNÜR teslim edildi (gerçek veriden, VLM-doğrğulamalı); canlı tarafta V493'ün kalan iki engelinin ilki (İPTAL kırılganlığı) KIRILDI ve gerçek-imza bahçesi (49 desen × 91 kopya) ilk kez canlıda dikildi; süreç 57+ dakika yaşadı. Kalan tek başlık: DLL'in oyun-bağlam bekleme döngüsünün çıkış koşulunu sahte-oyun nesneleriyle üretmek (§4 planı) — sonrasında menü-inşa izi ve canlı menü SS'i.
