# DURUM RAPORU V406 — ÜÇ ÇÖZÜCÜ CANLI: GMHA 521/521 + GPA 53/53 · SING FN1-EŞ 1.172/1.172 (%100) · KAYIT = SVM BAYT-KODU (ÖZ-DEĞİŞTİREN) · 101 TABLOLU MİMARİ

**Tarih:** 5 Aralık 2026 · **Önceki:** V405 (fn2=SVM yorumlayıcı + import üçlüsü +
fn1×521 %100, commit 28f8630)
**Hedef (kullanıcı talimatı — "full devam"):** (1) GPA/GMHA çözücülerinin canlı
süpürmesi (işlev-adı yuvaları GPA ile, modül-adı yuvaları GMHA ile mi?); (2) SING
fn1-eşdeğerinin (0x10b45994) SING envanteriyle canlı çağrısı; (3) fn2 görev kaydının
tüketici avı ([0x106e4c6e]'yi OK-yolda kim okuyor?); (4) orijinal dosya temini.

---

## ÖZET

Dört koşu (v406s + v406a×3 — iki iç-düzeltme koşusu dahil; ~50 dk saf x86) + statik
dalgalar. Turun dört başlığı:

**(A) ÜÇ ÇÖZÜCÜ DE CANLI — TABLO PAYLAŞIMLI (Görev 1):** GMHA çözücüsü
(gerçek giriş **0x10b7fe01** — V405'in tahmini düzeltildi) 521/521 yuvayı, GPA
çözücüsü (0x107180bc, sahte-çerçeve ile) 53/53 tabakalı-örneklem yuvayı statik isim+NUL
olarak **TAM** çözdü. LLA (v405a: 521/521) + GMHA (521/521) + GPA (53/53) → **üç
çözücü de AYNI tabloyu paylaşıyor**; semantik bölünme (18 modül-adı + 503 işlev-adı)
tabloda değil **çağıranda**. Üç null-kaynak kontrolünün keystream'i özdeş
(d6baa514…) — aynı KDF çekirdeği. GPA senaryolarında çağrı-sonrası null-gezinti
artefaktı var (thunk girişi doğal prologu atlar → dengesiz epilogue) — yakalama
çağrı anında olduğundan ispat sağlam.

**(B) SING FN1-EŞ 1.172/1.172 — YAPISAL ERİŞİLMEZLİK AŞILDI (Görev 2):** SING isim
envanteri sıfırdan üretildi (SEED 0x343c3dc2; ölçüt sağlaması: aynı tarayıcı MOB
521'in tamamını isimleriyle birebir üretti) → 2.586 aday, uz≥5 ile 1.172 yuva.
0x10b45994 × 1.172 yuva → **1.172/1.172 TAM** (LoadLibraryA arg0 = statik isim+NUL);
22 benzersiz modül adı canlı çözüldü (KERNEL32.dll, USER32.dll, api-ms-win-crt-*.dll…).
v392c'nin "SING tembel-isim fazı yapısal olarak erişilemez" sınırı **senaryo yöntemiyle
aşıldı** — ilk canlı kanıt. Süpürme: 119-1.139 insn (ort 207), EIP 55, 1.172/1.172
temiz dönüş.

**(C) KAYIT = SVM BAYT-KODU — TÜKETİCİ YORUMLAYICININ KENDİSİ (Görev 3):** Üç kanal
birleşti: (i) **statik**: [0x106e4c6e..0x106e4c9a] ve fn1/fn2 giriş adresleri packed
+ unpacked tüm bölümlerde **sıfır imm32 başvuru** — tamamen dinamik erişim; (ii)
**doğal faz** (OKP penceresi): TEK okuyucu **0x10721d6d** — kayıt bölgesini
bayt-bayt yürüttü (#110.926.442+, 64 okuma, 16-talimat adım) = **SVM yorumlayıcı
dispatch'i** (movzx [eax]; xor ecx; **mov esi,[esi*4+0x1075d7e0]** — ÜÇÜNCÜ anahtar
tablosu); (iii) **senaryo fazı**: 45 OK-yol adayı (42 handler + katalog-x2 devam + 2
fn2 referans) içinden kaydı yalnız **fn2'nin kendisi** geri-okuyor (yaz-sonra-oku,
dalga araları). **HÜKÜM:** kayıt bir veri bloğu değil — **fn2 giriş bölgesi SVM
program bayt-kodunun kendisi**; fn2'nin 12-dword yazımı = VM'in kendi program akışına
bağlam gömmesi (**öz-değiştiren kod**); ayrı bir okuyucu-fonksiyon YOK — baytlar
ECX-anahtarlı opcode olarak yorumlayıcı tarafından tüketiliyor.
**BONUS — mimari ölçek:** `mov esi,[esi*4+imm32]` deseni dosyada **101 dispatch
sitesi × 101 farklı 256-girişli anahtar tablosu** (üç bilinen tablo listede ✓; her
tablo 256-tekil rastgele dword) — desen tek kodlamayı yakaladığından ≥101 alt sınır;
V393'ün 1.346-çözücü ailesiyle tutarlı.

**(D) ORİJİNAL DOSYA — SINIR DEĞİŞMEDİ (Görev 4):** singu.space/downloads yok
("Cannot GET" — Discord-kapılı); elitepvpers/metin2hub CF duvarları sürüyor; yeni
ayna yok. metin2hub önbelleğinden MOB özellik listesi çıktı (Auto Login, Auto Revive,
WaitHit kontrolleri — komut yüzeyiyle tutarlı). İnsan oturumu gerekli.

---

## GÖREV 1 (V406-1) — GMHA/GPA CANLI SÜPÜRME

### 1a. GMHA gerçek girişi (V405 düzeltmesi)

Bayt-düzeyi çözümleme: `55` @0x10b7fe01 (push ebp) → `81 ed 9e 4d b8 64` (6-bayt
junk: sub ebp,imm32) → `8b ec` @0x10b7fe08 (mov ebp,esp) → `81 ec 04 01 00 00`
(sub esp,0x104) → push esi/edi → mov edi,eax… Yanlış giriş (0x10b7fdf3) 819-insn'lik
anlamsız yürüyüş üretmişti — **isim-oku 0** kanıtla ifşa etti (doğru girişte 2-40).

### 1b. Sonuç tablosu

| Çözücü | Giriş | Sözleşme | Süpürme | Sonuç |
|---|---|---|---|---|
| LLA (fn1) | 0x106c4817 | EAX | 521/521 (v405a) | TAM 521 |
| **GMHA** | **0x10b7fe01** | EAX | **521/521 (v406a-3)** | **TAM 521** |
| **GPA** | 0x107180bc | yığın: EDI=handle, [ebp+0xc]=yuva | **53/53 (tabakalı)** | **TAM 53** |

GMHA: 141-876 insn/senaryo (ort 299), EIP 60, 521/521 temiz dönüş. GPA: 6.259-6.788
insn (ort 6.401; çağrı-sonrası ~6.144-adımlık null-gezinti artefaktı — thunk
prologu atlandığından epilogue dengesiz; NAMELOG çağrı anında yakalar), EIP 6.172,
53/53 dönüş. Kontroller: fn1-ctrl LLA + gmha-ctrl GMHA + gpa-ctrl GPA — üçünün
null-kaynak keystream'i birebir aynı; gpa-ctrl arg0 = MZ başlığı (handle=0x10000000
imaj-tabanı) ✓.

---

## GÖREV 2 (V406-2) — SING FN1-EŞ SÜPÜRMESİ

Envanter üretimi: `dec(i)=((rol32(SEED,i%32)&0xFF)+i)^enc[a+i]`; yuva =
yazdırılabilir-dizi+NUL (örtüşmeyen tarama). **Sağlama:** MOB'da aynı tarayıcı eski
521 yuvanın TAMAMINI, isimleri 521/521 birebir üretti (2.565 aday ⊇ 521; eski
sayımın ölçütü daha sıkıydı — dürüst not). SING: 2.586 aday → uz≥5: **1.172 yuva**
(22 benzersiz modül adı dahil) → `download/sing_isim_envanteri.json`.

Süpürme (v406s): her yuva EAX ile 0x10b45994'e yapay çağrı → **1.172/1.172 TAM**
(isim+NUL birebir; 0 farklı/0 boş); kontrol EAX=0 → SING keystream'i (c2850a14…).
SING fn1-eş gövdesi: EIP 55 (MOB'un 53'üne karşı — 2 ek yardımcı chunk). Bu sonuç
V405'in SING-LLA statik zincir çözümünü canlı mühürledi.

---

## GÖREV 3 (V406-3) — fn2 KAYDININ TÜKETİCİSİ: YORUMLAYICI

**Kanal 1 (statik xref):** kayıt dword'ları + fn1/fn2 giriş adresleri — packed
.retard1 ve unpacked .text/.rdata/.data/.retard0: **0 başvuru**. Adresleme yalnız
iş-listesi + yazmaç zincirleriyle.

**Kanal 2 (doğal faz, OKP):** [0x106e4c60,0x106e4ca0) penceresinde 64 okuma —
hepsi EIP **0x10721d6d**: `movzx esi,[eax]; xor esi,ecx; and esi,0xff; mov esi,
[esi*4+0x1075d7e0]` — ECX-anahtarlı yorumlayıcı fetch'i; imleç EAX bölgeyi bayt-bayt
(16-talimat başına 1 bayt) yürüttü. Okunan değerler orijinal dosya baytları
(cb e9 e7 61 49 …) = **fn2 giriş bölgesi bir VM programı olarak yürütülüyor**.

**Kanal 3 (senaryo fazı):** 45 OK-yol adayından kayıt-okuyan YALNIZ fn2'nin kendisi:
dalga-aralarında [0x106e4c96]=0xce46ee68, [0x106e4c9a]=0x441ae86c,
[0x106e4c6e]=0x441ae86c geri-okumaları (mov edx,[ebp] chunk'ları 0x1059f944/
0x1075038f/0x105e8167). 42 handler + katalog-x2 devam: **0 okuma**.

**Sentez:** "Görev kaydı" [0x106e4c6e..0x106e4c9a] = **SVM program bayt-kodu**;
fn2'nin 12-dword yazımı bağlamı programın kendisine gömer (öz-değiştiren kod);
tüketici ayrı fonksiyon değil — **yorumlayıcı** (baytları ECX-anahtar + tablo
0x1075d7e0 ile opcode olarak çözer). V404'ün "bağlam-kaydı" okuması bu yapıyla
rafine edildi. Pencere 64 baytla sınırlı — yürüyüşün tam kapsamı ≥64 bayt (üst sınır
bilinmiyor; V407'de genişletilebilir).

**Mimari ölçek (bonus):** `8b 34 b5` (mov esi,[esi*4+imm32]) deseni: **101 site ×
101 farklı tablo**; bilinen üç tablo (0x10780a9c/EDX, 0x10b46d28/ECX, 0x1075d7e0/ECX)
listede; örneklenen tabloların her biri 256-tekil rastgele dword. Tek-kodlama
deseni → **≥101 alt sınır**.

---

## GÖREV 4 (V406-4) — ORİJİNAL DOSYA

| Deneme | Sonuç |
|---|---|
| singu.space/downloads | "Cannot GET /downloads" — yol yok; ürünler Discord-oturumu arkasında |
| elitepvpers 5149223 / 5248669 (+sayfalar) | CF "Verify You're Human" sürüyor |
| metin2hub 3096 | CF Ray-ID duvarı |
| Ayna araması (mediafire/mega/drive) | Yeni ayna yok (bulunan 2025 video bağlantısı mobware değil) |
| metin2hub arama-önbelleği | MOB özellik listesi: Auto Login, Auto Revive, Hit Players/Stones→WaitHack — komut yüzeyiyle tutarlı |

**Hüküm:** değişmedi — insan oturumu (singu.space Discord + elitepvpers kayıtı);
Δk'in tam bayt-atfı orijinal kopyaya bağlı.

---

## DÜZELTMELER (bu tur)

1. **V405 "MOB-GMHA girişi ~0x10b7fdf3"** → **0x10b7fe01** (gerçek; yanlış giriş
   yuvayı hiç okumadan 819-insn anlamsız yürüyüş üretti — isim-oku 0 ifşa etti).
2. **v406a-1 kaybı:** senaryo dict'inde açık `tip` anahtarı yükleyicinin
   `dict(tip=…, **s)` çağrısıyla çakıştı → 622 senaryonun tamamı yüklenemedi →
   mini-host kapandı, koşu el-sıkışmayı kaçırdı. Tip ataması yükleyicide bırakılmalı.
3. **v406a-2 GPA namelog kaybı:** args[0]=0x75000000 (eşlenmemiş) → `_str_oku`
   UC_ERR_READ_UNMAPPED → istisna → kayıt düşürüldü (çağrılar api_insn'da duruyordu);
   handle=0x10000000 (imaj-tabanı, eşlenmiş) ile çözüldü.
4. **Analiz:** OKP JSON alanları hex-string — ayrıştırıcı int'e çevrilmeli.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V405 | V406 |
|---|---|---|
| GMHA/GPA çözücüler | statik zincirler | **canlı: GMHA 521/521 + GPA 53/53; tablo üç çözücüde ortak; semantik bölünme çağıranda** |
| SING tembel-isim | statik zincir (fn1-eş 0x10b45994) | **canlı: 1.172/1.172 TAM — yapısal erişilmezlik senaryoyla aşıldı; envanter dosyalandı** |
| fn2 görev kaydı | "12-dword bağlam-kaydı" | **kayıt = SVM bayt-kodu (öz-değiştiren); tüketici = yorumlayıcı (0x10721d6d, tablo 0x1075d7e0); statik xref 0** |
| anahtar-çizelgesi mimarisi | 2 tablo (izlerden) | **101 site × 101 tablo (desen-taraması; ≥101 alt sınır)** |

**Anlayış payı:** MOB **~%99,99+** (üç çözücü canlı 521+53; kayıt-bayt-kodu çözüldü;
kalan: çoklu-slot tasarım evreni — orijinal dosya) · SING **~%99** (fn1-eş 1.172/1.172
canlı; kalan: k_design hedef kanıtı + OK-yol doldurma — host kodu; Δk — orijinal
dosya).

---

## TESLİMATLAR

- `DURUM_RAPORU_V406.md` (bu dosya) · `v406_kritik_bulgular.json` ·
  `sing_isim_envanteri.json` (1.172 yuva — YENİ)
- Betikler: v406_0a_senaryolar · v406_0b_sing_envanter · v406_3b_kayit_xref ·
  v406_5_analiz · v406_json_yaz; koşular: v406_kosu_a.sh / v406_kosu_s.sh; emülatöre
  yeni kanallar: **V406 yaz** (senaryo-başı adres←dword; sahte çağrı-çerçevesi) +
  **ebp override** + **hex260b** (NAMELOG args[1] — GPA isim tamponu)
- Koşu çıktıları: work/v383 (v406a — namelog 579, host_rapor 622 senaryo,
  oku_pencere 70) · work/v384 (v406s — namelog 1.176, host_rapor 1.173)
- `Yontemler.md` → **Y231-Y235** · `TotalGuided.md` → V406 bölümü

---

## SIRADAKİ ADIMLAR (V407 ÖNERİSİ)

1. **101-tablolu mimarinin haritası:** her dispatch sitesinin anahtar varyantını
   (EDX/ECX/EBX?) sınıflandır; tablo sabitlerinin rolü (anahtar-mutasyon hipotezinin
   kanıtı).
2. **SING GMHA/GPA eşdeğerlerinin canlı süpürmesi** (0x10b920ba / 0x1058ed5a —
   MOB'un 521+53 başarısının SING genişletmesi).
3. **Kayıt-bayt-kodunun deşifresi:** doğal-faz yürüyüşünü (0x10721d6d, tablo
   0x1075d7e0, ECX-anahtar) izleyerek [0x106e4c60+] programının opcode dizisini
   çözme — fn2'nin gömdüğü bağlamın VM düzeyinde anlamı.
4. **Orijinal dosya temini** (insan oturumu: singu.space Discord + elitepvpers) →
   Δk'in tam bayt-atfı.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
