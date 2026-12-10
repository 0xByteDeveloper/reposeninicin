# DURUM RAPORU — V476 (H4-adım-2 keşif dilimi + kopyasız FULLUNPACK + x1/x3 yönetim yanıtları)

**Tarih:** 2026-12-10 · **Araç:** vmp394 v0.5.0 · **Zincir:** aa15c361 → bu sürüm
**Kapsam:** (1) **H4-adım-2'nin yapısal keşfi** (Ö65-Ö68) — .idata'daki
çalışma-zamanı tablosunun kimliği + anahtar-akışı aile testleri + kalıcı-18
+ stub erişim günlüğü · (2) **x1 — kopyasız FULLUNPACK**: ImguimDemo.vmp.exe
→ ImguimDemo.vmp_FULLUNPACK.exe üretimi + özgünle derin karşılaştırma +
**.rdata'nın 5 fark bölgesinin ilk kez kimliklendirilmesi** · (3) **x1.1-x1.6
yanıtları** (V463 karnesinin anlamı · katman sırası · koşul-sistemi · GOD
SSS TIER mesafesi) · (4) **x3 denetim turu** — yöntem kataloğu 445 → 449.
**Test:** 134/134 + test_yontem 7/7 (449/449 katalog).

---

## 0) YÖNETİM ÖZETİ (x1 + H4 dürüst karnesi)

| Soru | Sonuç |
|---|---|
| x1 — kopya çekmeden FULLUNPACK üretildi mi? | **EVET** — özgün dosya üretim yolunda ASLA okunmadı (Y458 kuralı); çıktı 30.186.496 bayt, EP doğrulanmış CRT (0xb1dcd) |
| x1 — karşılaştırma bir şey yakaladı mı? | **EVET** — .rdata'nın 809 'rastgele' baytının aslında VMP'ın **metadata-sıyırması** olduğu ilk kez kimliklendirildi (debug/PDB strip · TLS taşıma · safe-SEH) — 100+ raporda gözden kaçan nokta |
| H4-adım-2 — ≥%90 koçan↔API ad bağlaması | **BU TUR KARŞILANAMADI (dürüst)** — keşif dilimi tamamlandı: tablonun yerleri/yapısı/kanalı çözüldü; ANAHTAR-AKIŞI aileleri (Y17-rotl 16-bit, doğrusal K+i·C) EŞLEŞMEDİ → kırık .Okv çözümleyici tablosunda (H4-2b) |

## 1) H4-ADIM-2 KEŞİF DİLİMİ (Ö65-Ö68) — scripts/v476_0..3

**Ö65 — .idata yapı-haritası (Y455):** paketli-decode .idata, özgün yapının
AYNI konumlarında şifreli akış taşır: **IAT dizileri ve OFT dizileri özgün
yuva-RVA'larındadır**; her dizinin sonunda özgün NULL sonlandırıcının
sıfırları şifresiz kalır (akış sınırları dosyadan okunabilir). İsim/hint
tabloları bölgesi (0x4620+) sıyırlmıştır — düz metin isim YOK (özgünde 173
isim → paketlide 1 çöp dizgi). 168 yuvanın **5'i şifresizdir** (özgün
nameRVA'nın ta kendisi): USER32!slot27 · VCRUNTIME!slot5/15 ·
crt-runtime!slot22 · crt-stdio!slot11 — VMP'ın korumaya almadığı girişler.

**Ö66 — kalıcı-18 + paketli import dizini:** paketli DD[1] **.]9M içinde**
(0x15e25bc, 0x17c) düz metin: **18 DLL × 1 giriş** (D3DCompile,
ShellExecuteA, strncpy, malloc, qsort, atof…), IAT = `.x'` (0xace000).
Özgünün 163 girişinin kalan 150'si bu dizinde YOK — çözümleyici yükleyici
katmanında. Anahtar-akışı (akış ⊕ özgün — yalnız HİPOTEZ üretimi):
**Y17-rotl ailesi (16-bit uzay) EŞLEŞMEDİ · doğrusal (K+i·C) EŞLEŞMEDİ**
→ akış per-koçan kimlik aritmetiğiyle üretiliyor olasılığı güçlendirdi
(Ö59 ile tutarlı); kesin kırık **.Okv tablosunda**.

**Ö67 — stub erişim günlüğü (kanal tespiti):** Bellek'e okuma-kancı
takıldı; 12 koçan stub'ı tam izlendi. **Sonuç: stub'lar .idata ve .x'
OKUMAZ** — okudukları tek alan **.Okv içi tablodur** (çözümleyici tablo).
.idata'daki şifreli diziler = koruma-anı kopyası (statik başlangıç durumu),
çağrı-yolu kanalı DEĞİL. Bu, H4-2b'nin hedefini .Okv'ye kilitler.

**Ö68 — Ö62 tiyatrosuyla birleşme:** durum=ret ile biten stub'ların çoğu
dönüş-adresi yaması (Ö56: `add [esp+4],imm32`) nedeniyle KULLANILAMAZ
tek-yol koşuda; temiz koşan 3 stub 3 kimlik yazmacı üretti (edx/ebx/esi
≈0x489ea4fb/0x8c388c34/0x72026339) — kimlik kanalı canlı, ad eşlemesi
tablo kırığına bağlı.

## 2) x1 — KOPYASIZ FULLUNPACK + DERİN KARŞILAŞTIRMA (scripts/v476_4)

**Kural (Y458):** özgün dosya üretim yolunda ASLA okunmaz; yalnız kabul/
fark ölçümünde. Üretim: tespit→LZMA→**bölüm malzemeleştirme** (7 bölüm
akıştan) → **OEP imza taraması** (3 aday: 0x94eec/0xb1b7c/0xb1dcd) →
**Y456 yapısal ayırtıcı** (int3-dolgu +2 · 55 8b ec +2 · saçma rel32 −3)
→ 0xb1dcd kazandı → **EP alanı doğrulanmış OEP'ye yazıldı**.

**Çıktı:** `download/ImguimDemo.vmp_FULLUNPACK.exe` (30.186.496 bayt,
sha256 d60ece16736a7677…, EP=0xb1dcd, 7 bölüm malzemeleşmiş).

### 2a) FULLUNPACK vs özgün — bölüm karnesi

| Bölüm | Fark | Oran | Bölge | Yorum |
|---|---|---|---|---|
| .text | 2284/752128 | %0,304 | 195 | VM-giriş koçanları (162 işlev bölgesi) — L4 geri-yazımı bekler (H4-2b) |
| .rdata | 809/143360 | %0,564 | 5 | **İLK KEZ kimliklendirildi** (aşağıda) |
| .idata | 5147/8192 | %62,83 | 38 | Ö65: IAT+OFT şifreli diziler; 168 yuvanın 5'i özgünle aynı |
| .rsrc | 424/512 | %82,8 | 1 | Ö34 — VMP kaynakları yeniden kurar (bilinen) |
| EP alanı | — | — | — | özgün: 0x1a9b (thunk)→CRT; FULLUNPACK: doğrudan CRT — dolayımsızlık farkı dürüst not |

### 2b) .rdata'NIN 5 BÖLGESİ — 100+ RAPORDA GÖZDEN KAÇAN (Y457)

| Bölge | Konum | Uzunluk | Özgün içerik | Paketli |
|---|---|---|---|---|
| 0 | 0xb9928 | 4 B | 0 → tek dword | 0x3bafb6bb yaması |
| 1 | 0xd8690 | 244 B | **DEBUG dizini (DD[6], 0x38) + PDB RSDS** | çöp — VMP SİYİRDİ |
| 2 | 0xd9148 | 24 B | **TLS dizini (DD[9])** — .tls işaretçileri | çöp — VMP taşıdı (paketli DD[9]=0xc3ef80 .]9M'de) |
| 3 | 0xd95f0 | 436 B | **safe-SEH işleyici listesi** (~109 .text işaretçisi) | çöp — VMP çöpe çevirdi |
| 4 | 0xd98fc | 107 B | **RSDS/GUID** (PDB kaydı) | çöp — silindi |

**Ders (yöntem):** bölge-diff'i sayıyla değil **DataDirectory KİMLİĞİYLE**
okunur — 'fark bölgesi' listeden geçer, dizin girdisi ona SAHİP çıkar.
FULLUNPACK'ın çalıştırılabilirliği için bu tabloların yeniden-kurulumu
gerekir (H4-2b sonrası halka). Mobware analojisi: o zamanki takılma
noktası özgün-dll oracle'ının VARLIĞIYLA çözülmüştü; buradaki eşdeğer
ders: 'rastgele görünen' fark, meta-veri sıyırmasıdır — kimlik dizinden
çıkacak şekilde sorgulanmalıdır.

## 3) x1.1 — "V463'te MOB 100,0 · SING 100,0" NEYDİ? (dürüst ayrım)

V463 karnesi **İ6 kampanyasının analiz serilerinin kapanışıydı** —
yani: yasa 197/197 · denklem 117/117 · DFG L1 75/75 + L2 41/41 tam
sözlük · karakter 126/126 · ızgara 126/126 · kanal 17/17 · determinizm
8 kanıt. Kapsam: **MOB/SING'in VM bölümlerinin analitik karakterlendirilmesi**
(handler davranış yasaları + değer-düzlemi sözlükleri). Bu, "DLL'nin
tamamı çözüldü" DEĞİLDİ — aynı turun kendi metni: kalan %0,7 operasyoneldi
(tam-uzay taraması + özgün dosya). Bileşen düzeyinde (V467 yanıtı):
IAT/LZMA/bölüm/OEP/virtualization/mutation/ULTRA/mesaj-126/bütünlük-6/
isim-KDF/kapalı-döngü — **12/12 EVET**; buna karşılık koçan↔API **ad**
bağlaması referanssız hâlâ açık (H4-2b) ve universalAllver 2/12. Yani
"tamamen çözdük" cümlesi her zaman **tanımlı kapsam** ile okunmalıdır —
V475 §4'teki NSA-seviyesi tanım (a-dörtlüsü) asıl ölçüttür.

## 4) x1.2 — O DÖNEMDE HANGİ METRİK/KATMAN VARDI?

Katman merdiveni (bugünkü hâliyle): L0 tespit → L0.5 profil → L1 LZMA →
L2 bölüm+import+OEP (statik unpack) → L3 tohum → L4 devirt (referanslı/
referanssız) → L5 karşı-üretim kapsülü. V463 döneminde: L0-L3 + L5 %100 ·
L4-referanslı %100 · sürüm ekseni iskelet %100/kanıt 2/12. İ6 serileri
(liste x1.1'de). Ağırlıklı genel ~%90 → V475 ~%91 → **bu tur ~%92**.

## 5) x1.3 — HANGİ ADIM ÖNCE? + MOB/SING'DE AÇILANLAR (gerçek parçalarla)

**Sıra (boru hattı kendisi — 'akıllı katmanlı')**: tespit (yapısal imza
S1-S5+skor) → LZMA (5-adım reçete, FORMAT_RAW) → profil (MOB/SING/SING2/
IMGUIM otomatik) → bölüm malzemeleştirme → import → OEP → tohum → devirt.
V/M/ULTRA teşhisi **matematik formüllerden SONRA, LZMA'dan da sonra** değil
— tespit+profil aşamasında **yapısal parmak iziyle** başlar (EP bölümü ·
LZMA konumu · RSZ desenleri · SING2 %99,6-NOP aile izi), tohum/devirt'te
derinleşir (Y73 serimi). Yani: hangi adımın atılacağı DOSYADAN okunur —
bu x1.4'ün cevabıdır (aşağıda).

**MOB/SING'de V463+ ile açılanlar (gerçek parçalar):**
- **MOB**: menü ağacı (WaitHack · Radius · Detector · Show Npc/Show
  Ores · imgui_impl_dx11) + aktivasyon katmanı (.?AVActivationRequest@@
  · ConnectLoginServer · HandShake) + LZMA reçete + ULTRA teşhis
  (üçü birden) + statik devirt 42/42 · 941/941.
- **SING**: token/HWID lisans formu + **72 HEADER_CG_*** (HEADER_CG_ATTACK
  dahil) + 17 hook adı (unknown_send_hook · IsAttacking_hook ·
  speed_hook…) + 18 joker pattern (E8 ? ? ? ? 8B 4D EC 89 48 30) +
  anti-analiz (cheat engine · scylla tespiti) + **MovePlayer ORJ ile TAM
  AYNI** (ULTRA ~49× süperoperatör) + mesaj makinesi 126/126 +
  isim-KDF tek tablo.
- **IMGUIM (bu tur)**: FULLUNPACK + .rdata metadata-haritası + .idata
  yapı-haritası (yukarıda).

## 6) x1.4 + x1.5 — KOŞUL-SİSTEMİ VAR MI? ŞU AN SAHİP MİYİZ?

**EVET, ikisi de.** 'Hangi koşulda hangi dım atılır' sistemi = tek-komut
boru hattının kendisi: (1) tespitçi yapısal imzayla teşhis + **parmak
izi** üretir (SING: EP .UzA2 · LZMA@0x202ed9 · RSZ=0 deseni · IAT .UzA1;
MOB: EP .retard1 · çağrı-başına IAT); (2) profil matrisi 5 örnek ×
(aşama) uyumunu ölçer (asama_surum); (3) aşama bağımlılıkları otomatik
genişler (devirt→tespit+lzma+bolum); (4) her aşama **kanıt alanlı**dır
(K8) ve kabul zinciri L5 kapsülde 5×7 testlidir; (5) zaman cetveli:
saniyeler tespit+parmak izi · dakikalar statik unpack · saatler devirt.
Yani sistem mevcut ve çalışıyor; eksik olan sistemin KAPSAMI (M8+M10),
karar mantığı değil.

## 7) x1.6 — NSA SEVİYESİNDE KALAN MESAFE (GOD SSS TIER MVP)

Mevcut güç: tek-komut araç (aile teşhisi + parmak izi + statik unpack +
çift-doğrulama + tohum + emülatör) + 449 yöntem kataloğu + 134 test.
Kalan kütle — 'herhangi bir VMP dosyasını çözen MVP' için:

| Halka | Durum | Engel |
|---|---|---|
| L4-referanssız API-ad bağlama | ◐ keşif bitti | **.Okv çözümleyici tablosunun kırığı (H4-2b)** |
| Referanssız .text geri-yazımı | ⬜ | H4-2b'ye bağlı (bağlama kapanınca) |
| FULLUNPACK çalıştırılabilirlik (meta-veri yeniden-kurulum) | ⬜ | .rdata 5 bölge + .idata isim seti |
| universalAllver | 2/12 | dış örnek girdisi (kullanıcı) |
| MOB/SING handler-düzeyi tam devirt (İ6 serileri ötesi) | ◐ | tohum %100, kalan VM bölümleri |

Ağırlıklı genel ~%92 → MVP eşiği için kalan ~8 puan. MVP_GOD_SSS_TIER_
SIMULATOR_UI projesi: PDB'li/hedef-işlem-açmadan analiz gerektiğinde
tamamlayıcıdır (bizim hedeflerde PDB yok — statik kırık yolu zorunludur).

## 8) x3 — DENETİM TURU (tüm V-raporlar + yöntemler + rehber)

| Denetim | Sonuç |
|---|---|
| Yöntem kataloğu | **449/449** (445 → +Y455-Y458) — test_yontem 7/7 |
| Durum dağılımı | araçta 14 · belge 13 (BL_03'e §5 eklendi) · arşiv 422 |
| 'Akıllı katmanlı algılama' | boru hattı tespit ayağı (imza+skor+parmak izi+profil) — araçta, testli |
| 'Akıllı katmanlı çözme' | boru hattı çözüm ayağı (LZMA→bölüm→import→OEP→tohum→devirt+emülatör) — araçta, testli |
| Tüm V-raporlar | 40 rapor katalogdamıtımıyla endekse bağlı; V466+ rehberde |
| DEV_PROJECT_GUIDE.md | v1.6 — H4-2a satırı + Y455-Y458 |
| BL_03 §5 | .idata yapı-haritası (Y455) |

## 9) METRİKLER (M1-M12) — güncel değerler

| # | Metrik | Şimdiki değer | Δ |
|---|---|---|---|
| M1 | Yöntem kataloğu | **449/449 %100** | +4 |
| M2-M7 | tespit 7/7 · profil 5/5 · altın 2/2 · çift-doğrulama · tohum 4/4 · L4-referanslı bayt-özdeş | ✅ hepsi | — |
| M8 | L4-referanssız 6 halka | **4,5/6 (~%56)** — envanter+anatomi+isim+emülatör+kimlik ✅ · **API-ad: keşif tamam, kırık H4-2b** ◐ | +0,5 |
| M9-M12 | kapsül 5×7 · test 134/134 · çapraz-tutarlılık · sürüm 2/12 | ✅/◐ | — |
| Ağırlıklı genel | **~%92** | +1 |

## 10) NSA-SEVİYESİ HEDEF TABLOSU (güncel)

| Hedef | L2 | L4 | İçerik | Genel |
|---|---|---|---|---|
| metin2-mobware-v3.dll | %100 | tohum %100 · ad-bağlama ◐ | menü/lisans/aktivasyon ✅ | ~%80 |
| Singularity_final.dll | %100 | tohum %100 · ad-bağlama ◐ | token/HWID/CG-72/hook-17/pattern-18 ✅ | ~%80 |
| Singularity.vmp.dll | %100 | tohum 2.719 ✅ | ImGui 1.90.6 + 13 pattern ✅ | ~%75 |
| ImguimDemo.vmp.exe | %100 | referanslı ✅ %99+ · **referanssız: FULLUNPACK kap + .rdata haritası (bu tur)** | — | referanssız ~%55 |

## 11) KOD/BELGE DEĞİŞİKLİKLERİ + TESLİMATLAR

| Dosya | Değişiklik |
|---|---|
| scripts/v476_0..4 | keşif · .idata haritası · akış kırma denemesi · stub erişim · FULLUNPACK |
| download/Yontemler.md | +Y455 (yapı-haritası) · Y456 (OEP ayırtıcı) · Y457 (metadata-sıyırma) · Y458 (kopyasız kural) |
| knowledge/yontem_endeksi.yaml | 445 → 449 (yeniden üretildi) |
| doc/BL_03_Import_IAT.md | §5 — V476 .idata yapı-haritası |
| DEV_PROJECT_GUIDE.md | v1.6 — H4-2a/H4-2b satırları |
| CHANGELOG.md | V476 bölümü |
| download/ImguimDemo.vmp_FULLUNPACK.exe | **YENİ TESLİMAT** (30,2 MB, EP=CRT) |
| out/v476/*.json | kanıt çıktıları (5 dosya — yeniden üretilebilir) |

## 12) SONRAKİ HALKALAR

1. **H4-2b:** .Okv çözümleyici tablosunun statik kırığı (stub'ların
   okuduğu VM-içi tablo) → kimlik↔giriş eşleşmesi → koçan↔API **ad**
   bağlaması ≥%90 (Ö64 kabulü yeniden ölçülür) → FULLUNPACK'a .text
   geri-yazımı + meta-veri yeniden-kurulumu.
2. **universalAllver:** 10 dış örnek (kullanıcı girdisi).
3. **İ6:** kampanya notları sürüyor.

**Yönetim kararı bekleyen:** yok — planlı akış (H4-2b) devam eder.
