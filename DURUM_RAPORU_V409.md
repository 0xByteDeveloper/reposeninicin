# DURUM RAPORU V409 — SVM = KALICI ÇEKİRDEK YORUMLAYICI (22+43 AKIŞ) · CRC MOTORU TAM ÇÖZÜM · SING AYNI VM DİLİ · TANIMLAYICI-AKIŞI KANUNU

**Tarih:** 5 Aralık 2026 · **Önceki:** V408 (17 formül ailesi + (bayt,dword)
dili + IZP kanalı + 161 CRC tüketimi, commit 86858ea)
**Hedef (kullanıcı talimatı — "full devam"):** (1) SVM programının üst-düzey
semantiği — opcode-anlamları + EBP-yığını soyu; (2) SING SVM akışı (MOB
aynası, aynı IZP yöntemi); (3) orijinal dosya (metin2resources kayıt-gizli);
(4) v408k2 iz-arşivinin derin madenciliği (dispatch/CMP noktaları).

---

## ÖZET

Dört koşu (v409k1 + v409k2 MOB · v409s1 + v409s2 SING) + statik dalgalar.
Turun beş başlığı:

**(A) SVM TEK AKIŞ DEĞİL — 22 SEGMENLİ AİLE + TANIMLAYICI-AKIŞI (Görev 1):**
MOB'un "SVM akışı [0x106ea6aa+)" yalnız buzdağının tepesiydi. OKP penceresi
tüm .retard1'e açılınca faz [400k, 556k] içinde **22 akış-segmenti** (1.369
(bayt,dword) çifti) + **şifreli tanımlayıcı-akışı** [0x106f10dc, 0x106f14cd)
ortaya çıktı. **V408'in "102 adımlık programı" DÜZELTİLDİ:** S1 akışının
(51 adım) İKİ geçişiydi (S1a #406k + S1b #421k) — adım 50==101 tekrarının
açıklaması. 13 farklı alt-program (22/29/49/50/51/56/61/64/71/88/94/184-adım);
S2==S4 (farklı adreste aynı program), S6/S12/S1 ikişer kez okunuyor.

**(B) SVM = KALICI ÇEKİRDEK YORUMLAYICI (Görev 1 — mimari hüküm):** Aynı
polimorfik zincir düğümleri (0x1074b147, 0x10b69a8a, 0x105f1b25, 0x1075038f…)
erken fazda (400k-556k) VE geç fazda (#10.8M-112.9M) çerçeveyi okuyor;
[0x2f7b58] geç fazda **10.163 kez** okunuyor. Bootloader değil — **DLL'in ana
yürütme motoru**. VM dili: bayt→slot(0-15) · dword→GECİŞ(ESI)/DEĞER([ebp]) ·
[ebp]-geri-oku→EDX→[esp+slot] · EBX kalıcı anahtar (MOB 3.702 / SING 18.333
güncelleme, izden kesin).

**(C) CRC MOTORU TALİMAT-TALİMAT + ORKESTRASYON (Görev 1/4 kesişimi):**
Motor 3 kod-bloklu polimorfik döngü: `movzx esi,byte[eax]` (0x10721d6d) →
`xor esi,ecx` → `and esi,0xff` → `mov esi,[esi*4+0x1075d7e0]` (0x10721d7f,
MASKED tablo) → `shr ecx,8` (0x105813c2) → `xor ecx,esi` → **`xor ecx,0x23824eda`**
(maske kaldırma = tablo[0] — V407 S[0]-yasası canlıda) → `dec edx` → `jne`.
Bölge-1 tablo-okuyucusu 0x105813c2, bölge-2+ 0x10721d7f (geçiş de polimorfik).
**Tanımlayıcı-akışı kanunu:** bölge listesi [0x106f10dc+) de (bayt,dword) VM
diliyle işleniyor — bölge geçişinde VM tanımlayıcı baytını çözüyor, anahtarı
güncelliyor, slot-a değer yazıp motoru çağırıyor (#880,012-56 talimat dökümü).
S13 ile 2.364-B CRC geçidi İÇ İÇE DEĞİL — sıralı (20 çift önce / 85 sonra).

**(D) SING AYNI VM YAZILIMI — 4 KAT BÜYÜK, FARKLI ORKESTRASYON (Görev 2):**
SING'in kendi SVM ailesi çıkarıldı: **6.509 adım / 5.684 çift / 43 alt-akış /
6 makro-segment** (insn 150k-1.47M). Slot-değer sözlüğü MOB'la örtüşüyor:
**23 ortak değer** (0x200800a/0x3008016 protokol ailesi, 0x1db0/0x1db1,
0x2f7fa4/0x2f7fc4 aynı yığın adresleri, 0x46/0x82/0x86/0x13/0x92/0x96) —
iki DLL **aynı VM yazılımını** farklı veriyle çalıştırıyor. EBP çerçevesi
her ikisinde 21-23 konum (MOB 0x2f7b24+ · SING 0x2f78c4+). Fark: SING'de
83.001-okumalı dev bütünlük geçidi (0x106ff6a6+0x10b44055, tablo 0x10563f3c)
akışlarla **döngüsel-iç içe**; MOB sıralı.

**(E) ORİJİNAL DOSYA — THREAD TAMAMEN OKUNDU (Görev 3):** metin2resources.com
thread 762 herkese açık (HTTP 200): "HACK METIN2 GAMEFORGE SERVERS", yazar
RESOURCES HUB, 30 Tem 2025, **çok-dilli** (EN/IT/ES/AR). Dağıtım:
maps_points.zip (C:\mobware_mt2) + **mobware-external/mobware-v3-loader.exe**
(YÖNETİCİ olarak; DLL adı değiştirilmez, loader'la aynı klasör). İNDİRME
kayıt-gizli ("Sign In or Register"). Kullanıcı raporundan yazar imzası:
**"Mobware by back"**. YENİ duvarlı kaynaklar: inforge.net 615742 (CF),
cheatglobal.com 47913 (CF, 151 sayfa, "v3 artık güncelleme almayacak"),
**v2.mobwa.re** (CF — yazarın v2 ürün alan adı), UC dosya id=40993 =
"mobware-metin2.dll". Özellik seti (inforge başlığı): **WaitHack, AutoPickup,
Radar, GM Detector, SpeedHack, Auto Login**.

---

## GÖREV 1 — SVM ÜST-DÜZEL SEMANTİĞİ

### Akış-segment tablosu (MOB, 22 segment — v409_akis_haritasi.json)
| Seg | Bölge | Çift | insn | Not |
|---|---|---|---|---|
| S0 | 0x105732af+ | 69 | #400,012 | ilk akış |
| S1a/S1b | 0x106ea6aa+ | 51+51 | #406k / #421k | **aynı akış 2 kez** |
| S2/S2b | 0x105a4fa8+ | 63+29 | #409,9k | ==S4/S4b (aynı program) |
| S3 | 0x105af504+ | 64 | #416,9k | slot-yazım YOK |
| S4/S4b | 0x10b8bfd6+ | 63+29 | #424,9k | V408'in "aşama-2" sandığı |
| S5 | 0x10b533a5+ | 76 | #431,9k | |
| S6a/S6b | 0x10bd2b8c+ | 50+50 | #437,6k / #451,5k | 2 geçiş |
| S7 | 0x10b87143+ | 94 | #441,4k | |
| S8 | 0x10608ca7+ | 40 | #448,6k | slot-yazım YOK |
| S9-S11 | 0x106f7bdc/0x106b0549/0x106de63c+ | 56/50/71 | #455k-469k | |
| S12a/S12b | 0x10741188+ | 49+49 | #469,5k / #537,9k | 2 geçiş |
| S13/S13b | 0x10bc3152+ | 88+29 | #473,3k | **CRC 2.364-B geçit arada** |
| S14 | 0x105d1319+ | 64 | #533,7k | |
| S15 | 0x106f0ae8+ | 184 | #541,8k | bitiş→CRC bölge-1 (0x105d9984) |

### Slot-rol tablosu (16 slot — v409_svm_semantigi.json)
Tüm slotlara yazılan değerler: küçük sabitler (0x0/0x1/0x2/0x3/0x6/0x7/0x13/
0x46/0x57/0x82/0x86/0x92/0x96) + protokol ailesi (0x200800a, 0x3008016,
0x6008030) + yığın adresleri (0x2f7fa4, 0x2f7fc4) + imaj adresleri + 0x1db0/
0x1db1. **SING ile 23 ortak değer** — aynı yazılımın sabitleri.

### EBP çerçevesi soyu (Görev 1'in "58 slot" hedefi — tam kapanış)
MOB çerçevesi [0x2f7b24, 0x2f7b58]: 23 konum (4-hizalı + kaymış);
[0x2f7b2c]=akış adresleri (0x105a4fa8, 0x105af504… her segment kendi
adresini yazar), [0x2f7b30-0x2f7b3c]=protokol/değer, [0x2f7b40]=0x200800a,
[0x2f7b44-0x2f7b54]=sayaç/küçük değerler (×57-72 yüksek trafik),
**[0x2f7b58]=CRC sonucu halkası** (32 erken yazım izlendi; geç fazda 10.163
okuma). SING aynısı 0x2f78c4+ (21 konum). V408'in "58 slot" sayısı = iz
penceresindeki slot-yazımı sayısıydı; tam fazda MOB 605, SING 3.725.

### Kanıt tablosu
| Test | Sonuç |
|---|---|
| Determinizm v408k2↔v409k1 (örtüşen pencere) | **7.597/7.597 %100** |
| Determinizm v409s1↔v409s2 (SING) | **322.444/322.444 %100** |
| CRC yazımı 32'lik pencere (3 koşu) | **32/32 birebir** |
| Akış baytları statik dosyada (S1/S4/S15) | **120/120 %100** |
| Yazmaç-etkisi çapraz doğrulama (7.650 kayıt) | **%98,9 tutarlı** (kalanlar değer-bağımlı değişmezlik) |

---

## GÖREV 2 — SING SVM AKIŞI

| Ölçüm | SING | MOB |
|---|---|---|
| Adım (rekonstrüksiyon) | **6.509** | 1.103 |
| (bayt,dword) çifti | **5.684** | 1.369 |
| Alt-akış / makro-segment | 43 / 6 | 22 / 1 (sürekli) |
| Faz insn aralığı | #150k-1.47M+ | #400k-556k |
| EBP çerçevesi | 0x2f78c4+ (21 konum) | 0x2f7b24+ (23 konum) |
| Slot-değer sözlüğü ortak | **23 değer** | — |
| Toplu-geçitler | 560 · 1048 · 2424 · **83.001** | 2.364 · 17.707 (CRC bölgeleri) |
| Orkestrasyon | **döngüsel-iç içe** | sıralı |

Makro-segmentler: M1 (#150k, 36 adım, başlatma) · M2 (#165k, 222) · M3
(#203k, **3.172** — ana aile) · M4 (#497k, 1.023, geçitlerle iç içe) · M5
(#875k, 514, 83K-geçit sırasında) · M6 (#1.35M+, 1.542, iz sonu).

---

## GÖREV 3 — ORİJİNAL DOSYA

| Kaynak | Durum |
|---|---|
| metin2resources.com/threads/…762 | **GÖVDE OKUNDU** (çok-dilli dağıtım talimatı; indirme kayıt-gizli) |
| inforge.net 615742 | CF duvarı — başlıktan özellik seti alındı |
| cheatglobal.com 47913 | CF duvarı (151 sayfa; v3-EOL) |
| **v2.mobwa.re** | CF duvarı — **yazarın v2 ürün alan adı (MOBWARE++)** |
| unknowncheats id=40993 | JS duvarı — dosya adı: **mobware-metin2.dll** |

**İnsan-oturumu hedef listesi (güncel):** metin2resources (kayıt →
mobware-external.zip) · inforge · cheatglobal · v2.mobwa.re · UC ·
elitepvpers 5149223 · metin2hub 3096 · singu.space (Discord).

---

## GÖREV 4 — İZ-ARŞİVİ DERİN MADENCİLİĞİ

### Yazmaç-etkisi çapraz doğrulaması (statik=canlı kanıtı)
7.650 v408k2 kaydının her talimatı statik bayttan çözüldü, etkisi iz
deltalarıyla karşılaştırıldı: **7.565/7.650 tutarlı** (%98,9); 85 "uyuşmaz"
tümü değer-bağımlı değişmezlik (or x,x · shl x,0 · lea aynı-değer) — model
artefaktı, çelişki yok.

### Geçiş sınıflandırması (tam akış kısmı, 156.925 kayıt)
| Tür | Adet |
|---|---|
| jmp-imm (zincir içi) | 19.603 |
| koşullu ALINDI | 3.289 |
| ret (adım-tamamlanış) | 1.587 |
| DISPATCH (jmp esi×608 / edi×146 / ebp×54) | 808 (145 benzersiz EIP) |
| koşullu düştü | 3 |

**Koşullu dal envanteri:** 0x105db732 jne ×2.363 (2.364-B CRC geçidi
döngüsü) · 0x1076d2d6 ja ×636 (VM ana döngü — `cmp ebp,edx`, EDX=0x2f7ac4
alt-sınır, EBP aşağı yürür) · 0x10be3dc9/0x106c34b5/0x10bc73ed/0x105a0377/
0x10be9676 ja ×91/83/37/37/24 (alt-döngüler) · 0x106141d9 jne ×18 (ana CRC
motoru) · 3 düşüş = döngü çıkışları. **VERİ-BAĞIMLI KARAR DALI YOK** — V402
"cmp-dışı" yasası tüm VM geneline genişledi: karar, hesaplanan değerdedir.

### Dispatch hedefleri (en sık)
0x1075038f ×45 · 0x1059f944 ×44 · 0x1074b147 ×43 · 0x105f1b25 ×39 (EBP
yürüyücü) · 0x10b69a8a ×38 — geç-faz çerçeve okuyucularıyla AYNI küme
(kalıcı-çekirdek kanıtı B3).

---

## DÜZELTMELER (bu tur)

1. **V408 "102 adımlık program"** → S1'in iki geçişi (51+51); "adım 50==101"
   tekrarı bu yüzden. Tam faz 1.103 adım / 22 segment.
2. **V408 "[0x2f7b58] = EBP-yığınının son halkası"** → doğru ama rol netleşti:
   CRC sonucu halkası; tanımlayıcı-akışından kurulan bölge işlenenlerinin
   sonucu buraya yazılır ve EBP-yürüyücüyle tüketilir.
3. **V407 "0x10721d6d döngüsü"** → motor 3-bloklu (0x10721d6d+0x10721d7f+
   0x105813c2+0x106141d9); tablo-okuyucu EIP bölgeye göre değişiyor
   (bölge-1: 0x105813c2 · bölge-2+: 0x10721d7f) — tek-EIP hariç tutma
   yetersizdi, iz 900k sınırında 1.7M'de durdu (izlem dersi Y254).
4. **"SVM bootstrap yükleyici" çerçevesi (V407/V408)** → KALICI ÇEKİRDEK
   YORUMLAYICI (B3 kanıtı).
5. **Ortam:** unicorn/capstone yine silinmişti — kuruldu (Y249 tekrarı);
   emülatöre **V373_IZPMAX** kanalı eklendi.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V408 | V409 |
|---|---|---|
| SVM programı | "102 adım (tek akış)" | **22 segment + tanımlayıcı-akışı; 1.103 adım; 13 alt-program; kalıcı çekirdek** |
| SING SVM | bilinmiyordu | **6.509 adım / 43 alt-akış; aynı dil; 23 ortak slot-değeri** |
| CRC motoru | "0x10721d6d döngüsü" | **talimat-talimat 3-blok çözüm; maske=tablo[0]; orkestrasyon VM'de** |
| Orijinal dosya | metin2resources keşfi | **thread tam döküm + yazar imzası (back) + 4 yeni kaynak + özellik seti** |

**Anlayış payı:** MOB **~%99,997+** (VM mimarisi+orkestrasyon kapandı; kalan:
alt-programların iş-anlamları (slot etkilerinin üst-düzey yorumu), bölge-161
sonrası tüketici, orijinal dosya) · SING **~%99,2+** (kendi SVM'i çıkarıldı;
kalan: SING akış-semantiği derinlemesine, k_design, Δk, orijinal dosya).

---

## TESLİMATLAR

- `DURUM_RAPORU_V409.md` (bu dosya) · `v409_kritik_bulgular.json` ·
  `v409_akis_haritasi.json` · `v409_svm_semantigi.json` ·
  `v409_mob_svm_programi.json` (1.103 adım) · `v409_sing_svm_programi.json`
  (6.509 adım) · `v409_iz_madencilik.json` · `v409_svm_dal_haritasi.json`
- Emülatör çıktıları: work/v390 (v409k1 + v409k2) · work/v391 (v409s1 + v409s2)
- Betikler: v409_0a/0b (arşiv/PE) · v409_1a-1g (iz-kuyruk, tetik-küme, akış
  haritası, üst-akışlar, SVM sınıflandırma, tam program, üç doğrulama) ·
  v409_2a-2c (CRC orkestrasyon, SING program, determinizm) · v409_4a-4c
  (madencilik, karar-noktası, dal haritası) · v409_5 (JSON) · koşular:
  v409_kosu_k1/k2/s1/s2.sh
- Emülatöre yeni kanal: **V373_IZPMAX** (iz sınırı yapılandırılabilir)
- `Yontemler.md` → **Y250-Y255** · `TotalGuided.md` → V409 bölümü

---

## SIRADAKİ ADIMLAR (V410 ÖNERİSİ)

1. **Alt-program iş-anlamları:** 13 MOB alt-programının (51/61/50/49/29… adım)
   slot+çerçeve ETKİ matrisi → her biri ne kuruyor (CRC çağrı hazırlığı?
   iş-listesi büyüsü? protokol paketi?). S2==S4 eşitliği sürerse "görev
   şablonu" kanunu çıkar.
2. **Bölge-161-sonrası tüketici:** budget ~45M koşu — CRC süpürmesi bitince
   (≈#42M) VM ne yapar? (geç-faz köprüsünün başlangıç anı).
3. **SING akış-semantiği derinlemesine:** 6.509 adımın segment-segment
   çözümlemesi (MOB S-haritası muadili) + SING tanımlayıcı-akışı arayışı.
4. **Orijinal dosya:** insan oturumu (metin2resources kaydı) → Δk tam bayt-atfı.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
