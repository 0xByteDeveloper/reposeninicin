# %100 Unpack Doğrulaması — VMProtect 3.9.4 Hedefleri

**Soru:** "Projede bir kez %100 unpack yaptım dedi… %30'larda dedi… %100'e kadar koşturmayı denedik." Gerçek nedir?

**Kısa cevap:** PACK/LZMA katmanında %100 **kanıtlıdır** (bilinen örneklerde). **Genel (uçtan uca) unpack %100 hiç yapılmadı** — asistanın kendi dürüst itirafları: Singularity statik ~%48, mobware ~%78 (29.11), bütünlük+VM katmanı toplam ~%20 (30.11). Sohbetin sonunda bile menü-inşa aşamasına geçilemedi.

---

## 1. Hedefler ve Koruma Profili

| Hedef | Mimari | Koruma (raporlardan) |
|---|---|---|
| `metin2-mobware-v3.dll` (MOB) | PE32 (32-bit) | VMProtect 3.9.4: PACK/LZMA + bütünlük (CRC) + VM (515 fonksiyon sanallaştırılmış) + anti-VM 5 bacak + anti-debug |
| `Singularity_final.dll` (SING) | PE32 | VMProtect 3.9.4: PACK/LZMA + bütünlük + VM (**769 fonksiyon / %52 sanallaştırılmış**) + 657 KB blok-şifreli blob + etiketler runtime'da VM tarafından yazılıyor |
| Referans grubu | PE32/64 | Test_64 (MovePlayer oracle), 3.5.1 ailesi, IMGUIM, test641.vmp.exe (40MB), 9.66MB SING varyantı |

VMProtect 3.5.1'in kaynak kodu sızdığı için motor iç yapı bilgisi (PACKER_INFO imzası, LZMA akış düzeni, rand32 anahtar, OKV/import anahtarları) bu sürümlerden türetilmiş; 3.9.4'te sürüm farkları (.pdata tam-şifreli, erken-thunk, farklı anahtarlar) tespit edilmiş.

## 2. 10 Metrikte Gerçek Durum (kullanıcının istediği ayrı ölçüt değerlendirmesi)

| # | Metrik | Durum | Kanıt |
|---|---|---|---|
| 1 | PE yapısı geri kazanımı | **PACK/LZMA: %100** (bilinen örneklerde bölümler bayt-bayt geri kuruldu; RSZ=0 kalıbı, 4-5 LZMA akışı, .UzA2/.retard1) | V332-V334, V365; UNPACKED.dll çıktıları mevcut |
| 2 | Bölüm/metadata bütünlüğü | **Yüksek (bilinen örnek)** — OEP 32/32 birebir; .pdata 3.9.4'te şifreli (bilgi var, çözüm yok) | OEP=0x13B0/0x13F0 32/32 teyitleri |
| 3 | Import/relocation doğruluğu | **ÇÖZÜLMEDİ** — IAT iskelet (20 DLL×1 fonksiyon), değerler paket bölümünde, .text'te FF15 IAT çağrısı yok; IAT rebuild "altyapı hazır"ta kaldı | MSG 11-12 itirafları; import anahtarları (0x8083A827, 0xE3AEAD25, 0x7114E936) kırıldı ama tablo dolarak rebuild edilmedi |
| 4 | Statik analiz kapsamı | **İyi araçlaşma** — teşhis/sürüm/LZMA/bölüm/import/OEP/tohum aşamaları TEK_PROJE'de 163 testle çalışıyor | `Project.py test` → 163 test yeşil (bu denetimde yeniden koşuldu) |
| 5 | VM talimat semantiği | **Kısmi** — verdict zinciri tam çözüldü (cmp aldatmaca; gerçek karar `add ebp,ecx`; mutasyon boru hattı `rol edx,1; add edx,0x24fe7638; ror edx,3`), handler kataloğu çıkarıldı; **devirtualization TAM YAPILMADI** (769/515 fonksiyon gövdesi bytecode olarak kaldı) | V377-V380 koşuları, Y73 deseni |
| 6 | Runtime analiz kapsamı | **Çok geniş ama tamamlanmamış** — Unicorn emülasyonu 123-141M talimat koşuları, Wine-WOW64 tezgah, qemu-user yamalı derleme, VMware canlı koşu (ZBX MQTT ajan) | sandbox scripts v373-v529 |
| 7 | Test edilen kontrol akışı | Verdict/bütünlük yolu **derinlemesine**; init→menü yolu **hiç aşılamadı** (oyun-bağlam bekleme döngüsü @10Hz, DLL+00C18C null-CALL) | V495 net engel beyanı |
| 8 | Çıktının çalıştırılabilirliği | **KISMİ** — UNPACKED.dll gerçek .text içerir (statik analiz için yeterli) ama import'lar dolmadığı için bağımsız çalışan eşdeğer DEĞİL; canlı koşular hep ORİJİNAL DLL ile yapıldı | V495: "canlı koşu ORİJİNAL DLL ile (bütünlük doğal geçiyor)" |
| 9 | Orijinal davranışla eşdeğerlik | **SAĞLANMADI** — menü hiç render edilmedi; oyun-bağlam koşulu hiç üretilmedi | V495-V529 |
| 10 | Farklı örneklerde tekrarlanabilirlik | Golden set için **kısmi** (MOB/SING/SING2/IMGUIM/test641 teşhis+LZMA yolu TEK_PROJE matrisinde çalışıyor); **evrensel değil** — 9.66MB SING varyantı ve ortam değişkenleri (VMware vs fiziksel) farklı davranış üretti | `Project.py matris` çıktısı (bu denetimde koşuldu): 5/5 teşhis tamam |

## 3. "%100" İddialarının Sınıflandırması (171 bağlam tarandı)

| İddia türü | Örnek | Doğruluk |
|---|---|---|
| PACK katmanı %100 | ".text %100 (5766/5766) + OEP 32/32" (29.11) | **DOĞRU** (sınırlı kapsamla) |
| Bileşen %100'leri | "Ortam + kapılar %100", "CRC modeli %100 doğrulandı" | Tek bileşen için doğru; genel başarı değil |
| "ALL ÇÖZÜLDÜ — SERİ %100" | V334 (29.11) | **MÜBALAĞA** — aynı gün itiraf: SING %48 |
| "FULLUNPACK_v2/v3 bayt-özdeş" | V478-V479 (10.12) | Referans-üretimi örneklerde kanıtlı; gerçek hedeflerde uçtan uca değil |
| "MENÜ FORMU GÖRÜNÜR" | V495 (14.12) | Statik yeniden çizim; gerçek menü değil (kullanıcı reddetti) |

## 4. Neden "%30-%50" hissi doğru

- 29.11 itirafı: SING ~%48 / MOB ~%78 (statik).
- 30.11 faz tablosu: bütünlük geçişi %85 ama **toplam ~%20**.
- Aralık boyunca çözülen her katman (Δk, CPUID, disk-CRC, firmware, registry) **tek bacak** olduğundan toplam ilerleme her seferinde yeniden "son bir engel"e çarptı: sohbet **en az 6 kez "tek engel kaldı" aşamasına geldi** ve her seferinde yeni bir bacak/engel ortaya çıktı (IAT → verdict → oyun-bağlam → D3D11 çökmesi → DllMain kilitlenmesi → VM bacakları → debugger → backdoor).

## 5. Bugün Yeniden Çalıştırılabilir Mi?

- **TEK_PROJE (repo, commit 37e74b0):** EVET — `python3 Project.py test` 163 test yeşil (bu denetimde doğrulandı); `matris` 5 örneği teşhis ediyor; `unpack` boru hattı PACK/LZMA/OEP/tohum/OKV/idata aşamalarıyla ayakta.
- **Emülatör/livestep zinciri:** script'ler sandbox kopyasında mevcut (kurtarıldı) ama bağımlılıkları (unicorn paketi, fixtures) yeniden kurulmalı.
- **Kalkan/host/VMware zinciri (V493-V529):** kurtarılan `scripts/` + `download/` içinde; canlı doğrulama kullanıcının VMware ortamı gerektirir.

## 6. Hüküm

**%100 unpack YAPILMADI.** Yapılan: (1) PACK/LZMA katmanının bilinen örneklerde %100 statik çözümü, (2) bütünlük verdict mekanizmasının tam anatomisi + emülatörde geçiş, (3) 5 bacaktan 4'ünün tek-ortam yenilgisi. Yapılamayan: devirtualization, IAT rebuild, şifreli string bloğu, menü render'ı — yani "kilitli çekmeceler". VMP 3.5.1 kaynak sızması bu bilgileri kolaylaştırdı ama 3.9.4 hedeflerinde uçtan uca çözüm üretmedi.
