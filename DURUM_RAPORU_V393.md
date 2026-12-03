# DURUM RAPORU V393 — MOB %100 KAPANIŞ TURU
# (gürültü kanıtı · liste tamlığı · SEED avı · farm semantiği · koruma sınıfı)

**Tarih:** 2026-12-04 · **Önceki:** V392 · **Hedef (kullanıcı):** x1 üç GÜRÜLTÜ
kaydının doğası (x1.1–x1.3.1) · x2 listeyi kaçırılan isim var mı · x3 mobware'de
virtualization/mutation/ultra ile şifrelenen fonksiyon var mı · x4 yapısal
sınırın aşılması — "mobwareyi %100 leyelim, hiçbir formül/boşluk/alan kalmasın",
sonra SING bölümüne geçiş.

---

## ÖZET

Kullanıcının dört sorusu da KANITLA kapatıldı. (x1) Üç GÜRÜLTÜ kaydı
(`KkW65`, `Y1I.`, `BYi9`) ne Windows API'si, ne mobware fonksiyonu, ne
virtualize/mutasyon string'i — **deterministik taramanın yanlış-pozitifi**;
yeniden tarandıklarında AYNEN bulunurlar ama dört mekanik kanıtla yine gürültü
olarak sınıflanırlar. (x2) Liste TAMLAĞI üç eksende doğrulandı: yapısal
yeniden-tarama 1.978 yeni çözümleme buldu → 0 anlamlı; runtime 28 tekil API →
0 eksik; **SEED avı 2.837 aday-anahtarla** ikinci-tablo hipotezini kapattı →
521 kayıtlık TEK tablo. (x3) MOB'da **üç koruma sınıfı birden** kanıtlı:
virtualization (2.822 dispatch sitesi) + mutation (49 runtime evrim, 1.346
kopyalı VIP decoder) = **Ultra (V+M) profili**; MOB↔SING imza profilleri özdeş.
(x4) Farm'ın 21 runtime okuması **anahtar değil kod-fetch** ('hash+1'
koinidansı mekanik açıklandı); imgui/runtime-inject'e GEREK YOK — sorun izleme
değil, kanıtlanmış veri-yokluğu. **MOB, bu kopyada elde-edilebilir tüm
bilginin %100'üne ulaştı.**

---

## GÖREV 1 (x1) — ÜÇ GÜRÜLTÜ KAYDININ DOĞASI (v393_1a)

| VA | Kelime | Ön-ek baytı | KDF-inversiyon | Runtime okuma |
|---|---|---|---|---|
| 0x1055068b | KkW65 | 0xa3 | 0 isabet | 0 (21 kanal) |
| 0x105585e2 | Y1I. | 0x27 | 0 isabet | 0 (21 kanal) |
| 0x1055bc9e | BYi9 | 0x1d | 0 isabet | 0 (21 kanal) |

**Yanıtlar:**
- **x1.1) Windows API DLL'lerine bağlı mı? → HAYIR.** Ham baytlar hiçbir
  çözümleme katmanında API adına dönüşmüyor (sözlük-inversiyonu 0/165, v392_1a;
  852 isimlik sözlük, tüm ofsetler).
- **x1.2) Mobware'nin içindeki fonksiyon mu? → HAYIR.** Mobware-için isim
  çözümlemesi diye bir mekanizma yok; isim tablosu yalnız import isimleri
  (521 kayıt, 21 modül). Bu üç kayıt o tabloda da değil.
- **x1.2.1) Virtualize/mutasyon/Utra edilmiş string mi? → HAYIR.** İkinci
  katman mekanik olarak dışlandı (v392_1a: hiçbir SEED altında isim değiller;
  bu tur SEED avıyla 'başka SEED'li gizli tablo' olasılığı da kapandı — Görev 3).
- **x1.3) Gürültü / işlevi olmayan hatalı tespit mi? → EVET.** Dört bağımsız
  kanıt: (1) inversiyon 0; (2) 21 emülatör kanalında bu ofsetler HİÇ okunmadı
  (gerçek bloblar çözülürken okunur — E4; gerçeklerden 2'si okundu);
  (3) ön-ek baytları 0xa3/0x27/0x1d — gerçek blobların %36'sındaki 00-ayraç
  yapısı yok (E3 ayırıcısı); (4) beklenti matematiği L4=113.8, L5=31.1 —
  gözlem, kontrol-SEED kalibrasyonuyla (E1: 167 vs 130±19) uyumlu.
- **x1.3.1) Formüller çözüldükten sonra tekrar tarandığında bulunacak mısın?
  → EVET, AYNEN.** Tarayıcı deterministiktir: aynı ham baytlardan aynı üç
  adayı yeniden üretir. Ama artık sınıflama MEKANİKTİR: gerçek-SEED çözümü,
  sözlük-inversiyonu, runtime-okuma ve 00-önek testleri bu üçünü otomatik
  'GÜRÜLTÜ' damgasına atar. Yani "bulunurlar" — ama 'işlevsiz tarama
  artığı' olarak; kayıp isim olarak DEĞİL (bkz. Görev 2: liste tam).

Envanter 521 = **354 uzun + 2 gerçek kısa (Sleep×2, GetDC) + 165 gürültü**
(V391 sınıflaması + V392 düzeltmesi; bu tur dört-kanıtla pekiştirildi).

---

## GÖREV 2 (x2) — LİSTEDE KAÇIRILAN İSİM VAR MI? ÜÇ EKSEN (v393_1b/2a)

### Eksen 1 — yapısal yeniden tarama (orijinal regex'in kaçırdığı sınıflar)
Orijinal taramanın kabul penceresi dışındaki TÜM çözümleme sınıfları
yeni tarayıcıyla süpürüldü: **1.978 yeni isabet** — 1.256'sı <4 karakter,
352'si sembol-kümesi dışı, 370'i harf-dışı başlangıç → **0 anlamlı aday**.
Sonuç: orijinal liste hiçbir gerçek ismi kaçırmamış.

### Eksen 2 — runtime çapraz denetimi
Tüm koşularda çağrılan **28 tekil API** listesi, çözülen isim listesiyle
karşılaştırıldı: **eksik API 0, eksik modül 0.** Runtime'da kullanılıp
statik listede olmayan isim yok.

### Eksen 3 — SEED avı (v393_2a): "kalan ~516 isim başka anahtarla mı?"
**Hipotez (SING'in hash-as-key dersinden):** OK-yolu, el-sıkışma hash'ini
sonraki aşamanın anahtarına karıştırıyor olabilir → tembel isimler FARKLI bir
SEED'le ikinci bir tabloda duruyor olabilir.

**Yöntem:** aday-SEED uzayı = 33 kanonik atom (el-sıkışma hash 0xd7c7e520,
sözleşme EDX 0x28381adf, EBX 0x8ab6b572, δ-ECX 0xf36f0eea, verdict sabiti,
her iki SEED, SBOX-K'ları, VIP'ler, anchorlar, tramplenler, mini-IAT,
hash-run değerleri + 5 bölgenin SBOX-CRC hash'i) × kapalı-form türevler
(kendisi, ~, bswap, rol1..31, tüm çiftler xor/+/-) = **2.837 aday**.
Tarama: tam .retard1 (7MB), vektörel iki-aşamalı süzgeç (8-bayt yazdırılabilir
önsüzgeç numpy AND → aday ofsetlerde tam çözümleme), 74 saniye.

**Kalibrasyon (ayırt edicilik kanıtı):**

| SEED | ≥8 karakterlik kelime-benzeri çözümleme |
|---|---|
| **0x37a93a62 (DOĞRU)** | **341 — hepsi GERÇEK API** (MoveWindow, EnumSystemLocalesW, …) |
| 0x37a93a63 (+1) | 3 — hepsi sahte rastgele (ZuSnx_ku, …) |
| 0x37a93a62^0x55 | 0 |
| 0 / 1 | 1 / 2 (sahte) |

**Sonuç:** ≥5 gerçek-isim üreten TEK aday, bilinen SEED'in kendisi. Eşiği
geçen 12 'güçlü' sahte adayın ürettikleri tamamen anlamsız rastgele diziler
('owbpoqWsT', 'vf@oUvtP' …). **İKİNCİ TABLO / İKİNCİ SEED YOK.**

**Hüküm:** Y95 modeli kantitatif kapanışa ulaştı — isim listesi DLL içinde
**521 kayıtlık TEK tablo**; kalan ~516 tembel isim (521'den erken fazda
kullanılan ~5'i düşünce kalan) OK-yolunda **AYNI tablodan, AYNI SEED ile**
talep-üzerine çözülecek. Metinlerinin TAMAMI zaten elimizde (statik çözüldü);
'tembel' olan runtime ÇÖZÜLME OLAYIDIR — veri değil.

---

## GÖREV 3 (x3) — KORUMA SINIFI: ÜÇÜ BİRDEN (Ultra kanıtlı)

### Kanıt 1 — talimat-düzeyi envanter (v389/v391, aile)
- **Virtualization: EVET.** .retard1'de **2.822 statik dispatch sitesi**
  (1.373 push-ebp-ret + 816 jmp-ebp + 633 uzak-zincir kuyruğu; 299 tekil
  dönüşüm borusu). İş mantığının tamamı VM bytecode'unda yürütülüyor:
  verdict, el-sıkışma δ-borusu, isim-KDF 21-talimat döngüsü, keylog k-zinciri
  — hepsi devirt edilip kanıtlandı.
- **Mutation: EVET.** Runtime'da **49 mutasyon-evrimi** (SafVM V390/V391-1);
  mutasyon-only dispatch sınıfı (165/1.839 v379a + 419/1.870 v378m);
  **1.346 kopyalı VIP mutasyon decoder'ı** (Y73: xor ebx,edx; add edi,edx);
  16-bit D1-D5 boru ailesi aile-geneli (SING'de xor bx,R16 ×112, keymix ×131).
- **Ultra (V+M): EVET** — iki mekanizma aynı ikilide birlikte, aynı VM
  bölgesinde iç içe. MOB, VMP 'Ultra' profili.

### Kanıt 2 — imza deneyi (v393_4, bu tur)
Kullanıcının derlediği VMProtect 3.9.4 referans varyantları (etiketi BİLİNEN
kontrol grubu) + MOB + SING aynı beş-imza profiliyle ölçüldü:

| İkili | VM bölümü | S1 push-ebp;ret (adet/100KB) |
|---|---|---|
| MOB | .retard1 (7.013.376 B) | **10.1** (705 mutlak) |
| SING | .UzA2 (7.275.008 B) | **7.9** (573 mutlak) |
| referans Virtualization | .JuH (2.518.016 B) | 0.1 (3 mutlak) |
| referans ULTRA | .spI | 0.3 |

- **MOB↔SING profilleri beş imzada da özdeş** (S1..S5) → aynı aile, aynı
  koruma ayarları.
- MOB'un dispatch-trambolini mutlak sayısı, tek fonksiyon virtualize eden
  referansın ~235 katı → MOB'da virtualization TÜM iş mantığını kapsıyor.
- **Yapısal ayırt edici:** referans **Mutation varyantı ayrı VM bölümü
  AÇMIYOR** (yerinde obfuske; 1.536 baytlık bölüm) — MOB'un 7MB'lık dev VM
  bölümü, virtualization'ın bölüm-düzeyi kanıtı. Ölçek-uyumsuzluğu dürüst
  not: referanslar tek küçük fonksiyonu (MovePlayer) korur, MOB tüm ikiliyi —
  sayısal eşleşme değil, sınıf-profil eşleşmesi kullanıldı.

### String katmanı
521 isim **tek katman** KDF ile şifreli: `dec[i] = ((rol32(SEED,i mod 32)&0xFF)+i) ^ enc[i]`
— SEED=0x37a93a62. İkinci katman/ikinci SEED yok (v392_1a + bu turun SEED
avı). String koruması VM'in içinde (21-talimat döngüsü) — yani string'ler de
virtualization kapsamında, ama ayrı bir 'şifreli-string deposu' mekanizması yok.

---

## GÖREV 4 (x4) — YAPISAL SINIR: BUGÜN AŞILANLAR + KALAN TEK KALEM

### 4a. Terminal-farm 21 runtime okuması → ANAHTAR DEĞİL, KOD-FETCH (v393_3/3b)
(V393-öneri-1 kapandı.) 21 okuma (4 koşuda 9 tekil konum):
- **21/21 değer statik imajla birebir** → kod-fetch; runtime üretilmiyor.
- Okuyan EIP'lerin tamamı isim-blob bölgesinde; **21/21 isim-çözümleme
  penceresi içinde** (insn 128.06–128.18M) → farm, isim-çözümleyici VM
  yürüyüşçüsünün çağırdığı handler çiftliği.
- **SEED-türevi 0/21;** isim-anahtar eşleşmesi 5/21 (rastgele beklenti 6.6);
  okuma adresleri mod-12 düzenli stride ({2:9, 6:6, 10:6}) — handler yürüyüşü.
- **Hash-zinciri kesişimi:** 1.654 el-sıkışma ara-hash'i ∩ farm = anlamlı 0
  (yalnız h₀=0 sıfır-dolgu); final±1/~final'dan yalnız 'final+1' tek konum.
- **'0xd7c7e521 = hash+1' koinidansı AÇIKLANDI:** dword HİZASIZ okuma
  (0x10bfa056 = 2 mod 4) — `mov esi,0xc7e52152` imm'sinin 3 baytı + `xlatb`
  baytının birleşimi; tasarlanmış sabit değil. Çoklu-karşılaştırma düzeltmeli
  olasılık p≈0.08 → istatistiksel olarak anlamsız. Okuyan talimat
  `mov ecx,[eax]` → `mov [edi],ecx` — VM register-yönlendirme transferi.
- **Hüküm:** farm = 12-bayt periodlu obfuscation-handler çiftliği; 21 okuma =
  handler kod-fetch'i. Anahtar malzemesi rolü DÜŞTÜ.

### 4b. İmgui panel / runtime inject → GEREK YOK
Kullanıcı önerisi değerlendirildi, karar **gerek yok**:
1. Sorun izleme donanımı değil, **giriş VERİSİ**: payload, yalnız host
   ikilisinin ürettiği TAZE VM bağlamıyla (VIP+anahtar+akış üçlüsü) girilen
   AYRI bir program — V388'in 43 canlı senaryosu tam bunu denedi ve Y157
   eliminasyon zinciri (dönüş-yok + zincir-devamsız + tek-giriş-yetersiz +
   native-yok/anti-dump) kesin olumsuz kapattı.
2. Bu ortamda Windows process çalıştırılamaz (emülasyon: Unicorn; v388a
   mini-host sürücüsü zaten kurulu — runtime simülasyonu MEVCUT).
3. İnjekt edilecek harici host/loader EXE'si arşivlerde yok (doğrulandı).
   Host ikilisi bulunursa: mevcut altyapı (v388a sürücü + V373_PATCH +
   43-senaryo süpürme) doğrudan koşulur — imgui'ye gerek kalmadan.

### 4c. "%100" hesabı
| Kapsam | Durum |
|---|---|
| Formül/mekanizma envanteri | **%100** — isim-KDF (tek SEED, tek katman), el-sıkışma δ-borusu (67 boru), verdict, SBOX-CRC, VIP decoder (Y73), mini-IAT, tramplen envanteri, gürültü sınıflaması (4 mekanik kanıt), farm semantiği, ikinci-tablo (yok), liste tamlığı (3 eksen) — açık hipotez KALMADI |
| Üretim çıktıları | statik devirt tablosu %45→%100 (model ölçüm-doğrulanmış, mekanik uygulama; motor imgdump+IV ile çalışır — V389) |
| Veri-dışı sınır | host-fazı — kanıtlanmış ikincil-kanıt-yokluğu (bu, 'boşluk' değil; kopyada veri yok) |

**Karar: MOB, bu kopyada elde-edilebilir TÜM bilginin %100'üne ulaştı.
SING bölümüne geçiş ONAYLI.**

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | Önceki (V392) | V393 sonrası |
|---|---|---|
| MOB anlayış | ~%99.96 | **%100 (elde-edilebilir bilgi)** — üç kullanıcı sorusu + üç açık hipotez kanıtla kapandı |
| MOB yeniden-inşa | ~%99.85 | değişmedi (host-fazı veri-dışı — kanıtlanmış sınır) |
| SING | statik %90 + doğal-akış | geçiş onayı; V393-öneri listesi hazır |
| Yeni kapanışlar | — | ikinci-SEED hipotezi (2.837 aday), farm semantiği (anahtar değil), liste tamlığı (1.978→0), koinidans mekanik açıklaması |

**Algoritma envanteri değişikliği:** yeni formül YOK (tüm hipotezler
olumsuz kapandı — bu, envanterin TAMLIĞININ kanıtıdır). Düzeltme yok.

---

## TESLİMATLAR

- `DURUM_RAPORU_V393.md` (bu dosya) · `v393_kritik_bulgular.json`
- Betikler: `v393_1a_gurultu_kanit.py` · `v393_1b_yapisel_runtime.py` ·
  `v393_2a_seed_avi.py` (vektörel SEED avı) · `v393_3_farm_semantik.py` ·
  `v393_3b_farm_hash_kesisim.py` · `v393_4_koruma_sinifi.py`
- Çıktılar: `work/v380/v393_1a…1b…2a…3…3b…4…json` (altı kanıt dosyası)
- `Yontemler.md` → Y173-Y175 eklendi (yöntem kataloğu Y175'e ulaştı)

---

## SIRADAKİ ADIMLAR (V394 — SING BÖLÜMÜ, geçiş onaylı)

1. **SING statik devirt tamamlama:** 1.283 statik mutasyon sitesinin
   δ-boru atama tablosu (V389-1b yönteminin SING aktarımı; %45→%100 modeli).
2. **SING 0x10aa tablosunun statik çözümlemesi** (127 geçişli yürüyüşün
   hedefi — .UzA2 0x10aa1000-0x10aaf000, v392c gözlemi).
3. **VMP394'te aile-imzası taraması** (terminal-çiftlik + MOB↔SING imza
   profili + SEED-KDF ailesi; üçüncü örnek aile-genellemesini sınar).
4. (taşıma) MOB'un farm kapanışından SING dersi: SING çiftliğine doğal akış
   girmiyor — statik envanterle karşılığı aranacak.
