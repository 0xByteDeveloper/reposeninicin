# CHANGELOG — vmp394 aracı

## V0.8.0 — Y474 SEMANTİK İSİM TÜRETME + SINGULARITY STRING ANALİZİ (2026-12-11, V480)

- **Y474 — ÇAĞRI-BAĞLAM SEMANTİĞİ (katalog 464→465)**: referanssız isim
  türetmede 4. kanal. 5 boşluk isminden 3'ü kriptografik-derecede
  kanıtlandı: _wassert (UTF-16 assert stringleri + 3-push kalıbı; ImGui
  SDK derleme yolu ifşası: imgui_sdk) · _purecall (.rdata vftable'da
  thunk işaretçisi — soyut-sınıf deseni) · fclose (aynı FILE*'ın ardıl
  fflush→fclose crt-stdio ikilisi + cdecl 1-arg imza).
  TranslateMessage/__std_terminate sözlük-kanıtlı. OFT şifresi VM-kilitli
  (per-koçan kimlik aritmetiği — V480'de LCG/afin/ikame/yerleşim
  hipotezleri elendi); Y474 bu kilidi aşar.
- **Singularity .data string şifresi (İş-1)**: 70 menü tablosu yapısı
  çözüldü; 0x01=ayraç; 8-bayt anahtar döngüsü faz-kanıtlı; Metin2
  cheat'inin tam düzmetin menü sözlüğü .rdata'dan çıkarıldı; VM anahtar
  türetmesi dürüstçe açık bırakıldı (2 MD teslimi + 15 analiz aracı).
- **Denetim**: V-Raporu örneklemesi 25/45 rapor 48 Y-kod — eksik YOK;
  katmanlı ilerleme algılama kanıtlandı (9 aşamalı boru hattı +
  manifest.json).
- **Metrik**: ağırlıklı genel ~%95 → ~%95,5 (M1: 465/465).


## v0.4.1 — V473 (2026-12-10)

Aşama H adım-1/2: import-koçan envanteri + referanslı IAT geri-yazım (asama_devirt)
+ SING2 profili (Singularity.vmp.dll — 5. matris örneği).

### Eklenenler
- **Aşama H adım-1/2 — asama_devirt.py:** koçan envanteri (ff25/ff15 →
  VA-operand düzeltmesi) + IAT dizini kurtarma (DataDirectory sıfırlı olsa
  bile .idata NameRVA işaretlerinden — Ö53) + referanslı geri-yazım:
  408/408 koçan + ikinci tur 13 bölge → IMGUIM .text 752128/752128
  BAYT-ÖZDEŞ (Ö54). CLI: `--stage devirt --referans <özgün>`.
- **SING2 profili (4. gerçek örnek):** Singularity.vmp.dll (.fyb ailesi) —
  tespit 5/5 (KB ad-ailelerine .fyb eklendi) · 4 LZMA akışı · kalıcı-IAT
  .fyb1 (32 hedef→.fyb2, .UzA1 rol paraleli) · reloc KORUNMUŞ (185 HIGHLOW,
  eski SING ile özdeş) · aynı yazılım soyu (xinput+sbiedll+metin2_map_c1)
  FARKLI bina (.text örtüşme 0/204 — Ö50) · OEP 0xc81a0 DllMain tek aday.
- **KB:** imzalar_v2.yaml v2 — SING2 profili + sing2_olcumler bloğu +
  motor sabiti dördüncü örnek (SING2 0x72c68e) · imzalar.yaml .fyb ailesi.
- **Ölçüm düzeltmeleri (Ö52):** IMGUIM gerçek değişim 421 nokta (V471'in
  162 kümeleşmiş bölge sayımı düzeltildi); VMP seçici koruma — 1179 ff'nin
  689'u bayt-aynı kalmış.
- **Testler:** test_devirt.py (8) + test_surum +8 → 25 — toplam **88/88**.

### Kanıtlar
- IMGUIM .text geri-yazım: tam_fark_bayt=0, 752128/752128 bayt-özdeş.
- Matris: 5 örnek · 4 tamam · 0 uyumsuz; universalAllver 2/12.
- VM girişleri (411 benzersiz) mutasyon-şifreli, gömülü API adı YOK —
  referanssız mod (handler hash çözümü) sonraki halka.

## v0.4.0 — V471+V472 (2026-12-10)

Sürüm matrisi (Aşama D) + EXE-OEP yolu + ilk aile-dışı canlı doğrulama (IMGUIM çifti)
+ BL_07/BL_08 yöntem-kataloğu belgeleri (Aşama E).

### Eklenenler
- **Aşama S — sürüm matrisi (V471):** asama_surum.py — profil parmak izi
  (11 yapısal alan) + sınıflama (MOB/SING/IMGUIM) + motor değişmezleri;
  `python3 -m vmp394 matris` tek komut; `--stage surum` unpack hattına gömülü.
- **IMGUIM profili (ilk aile-dışı canlı örnek):** kullanıcı teslimi çift
  (ImguimDemo.vmp.exe + ImguimDemo.exe) — tespit 3/5 doğru davranış;
  7 LZMA akışı decode; .data/.tls/.00cfg özgünle BAYT-ÖZDEŞ; .text %99,5
  özdeş (162 bölge: 153 import-koçanı); .idata %62,8 yok-edilmiş;
  CRT 0xb1dcd bayt-özdeş sağlam.
- **EXE-OEP yolu (Ö31/Ö40-41):** CRT kuyruk-zincir imzası
  (e8????????e9????????cccc) — 3 aday/0 yanlış-pozitif; sha-anahtarlı
  bilinen-dosya doğrulaması + thunk raporu (VM yönlendirmesi dürüst raporlanır).
- **KB:** imzalar_v2.yaml (profiller + parmak izi + motor değişmezleri +
  universalAllver 12 bekleyen slot) · oep.yaml EXE bölümü · altin.yaml
  IMGUIM çifti + bölüm-düzeyi kabul kuralı.
- **Belgeler (V472):** BL_07_Mutasyon.md (Y13/Y14/Y73 üçlüleri + Aşama H
  planı) · BL_08_ULTRA.md (Y15/Y31/Y32 + sürüm taşınmazlığı uyarısı).
- **Testler:** test_surum.py (17): matris 4 örnek · IMGUIM çift-doğrulama
  (dif sabitleri + CRT 32/32 + profil ayrıştırma + CLI duman) — toplam 72/72.

### Kanıtlar
- Matris: 3 gerçek örnek tamam / 0 uyumsuz; IMGUIM_orijinal TEMIZ.
- Çift: .data/.tls/.00cfg bayt-özdeş; .text dif 2.284 B / 162 bölge /
  4×ff25+149×ff15 (ölçülmüş sabitler, kalıcı regresyon).
- OEP: CRT 32/32 birebir; adaylar [0x94eec, 0xb1b7c, 0xb1dcd] gerçek dahil.
- Motor değişmezleri: props tekil × 3 örnek · tablo Src=RVA × 3 · decode ≠ ∅ × 3.

## v0.1.0 — V468 (2026-12-10)

İlk sürüm: tek-komut "dosya → teşhis → aç" hattı (KAPASITE_ENVANTERİ D-2 çekirdeği).

### Eklenenler
- **Aşama 1 — tespit:** S1-S5 yapısal imzalar + teşhis + parmak izi
  (V467 tespitçi davranış birebir; 7/7 test devamlılığı).
- **Aşama 2 — LZMA:** props → PACKER_INFO (Src=RVA yorumu önce, ham yedek) →
  FORMAT_RAW decode (LZMA1, dict 1<<24, lc3 lp0 pb2); sessiz-sıfır tuzağına
  karşı katı boş-çıktı denetimi (V335 dersi).
- **Aşama 3 — malzemeleştirme:** altın-düzen PE yeniden-inşası (RSZ=akış
  uzunluğu, sıralı append, EP dokunulmaz) — MOB+SING **sha256 altınla bayt-özdeş**.
- **Aşama 4 — import (çift-mod):** Mod A akış-içi düzmetin DLL taraması;
  Mod B Y17 known-plaintext (4-dilim + 3-dilim/zincir-filtre fallback).
- **Aşama 5 — OEP:** maskeli DllMain prolog taraması (6D/7D) + aile-bilinen
  değer + 32/32 doğrulama; EP yazımı yalnız --oep-duzurt ile, doğrulanmış
  adayla (insan-onay protokolü).
- **Bilgi tabanı:** knowledge/*.yaml (imzalar, lzma, bolumler, import, oep,
  altin) — mini-YAML ayrıştırıcı, sıfır bağımlılık; MD↔YAML↔kod çapraz testi.
- **Belgeler:** doc/BL_01..BL_05 + DEV_PROJECT_GUIDE.md (15 kilitli karar +
  yol haritası + 15 canlı ölçüm).
- **Güvenlik:** salt-okur girdi; out/<sha256>/ kum havuzu; 512MB decode üst
  sınırı; katı hata raporu (aranan/bakılan/bulunan/neden).

### Kanıtlar
- Altın: 2/2 sha256 bayt-özdeşlik (MOB 4bbc8e5c…, SING a5f7a7bf…).
- Tespit: 7/7 (V467 devamlılığı).
- Fikstür: sentetik packed-PE roundtrip; LZMA format roundtrip; Y17 4-dilim;
  3-dilim + zincir-filtre; kısa-kayıt belirsizliği olgusu; yanlış-metin
  yanlış-pozitif yokluğu.
- Toplam: 27/27 test yeşil.

### Bilimsel bulgular (bu sürümde)
- PACKER_INFO Src alanı RVA uzayındadır (Y16 netleştirmesi).
- Malzemeleştirme kuralı (Ö8) altın dosyalardan türetildi ve kanıtlandı.
- DllMain prologu iki varyanttır: 83 6D (sub) / 83 7D (cmp) — maskeli desen.
- Y17 çapa hatası: şifreli metin düz-metin baytıyla aranamaz.
- Y17 kısa-kayıt belirsizliği: <24 B kayıtlarda key[1] altı biti temelden
  belirsiz; ≥25 B tek kayıt yeterli.

## v0.2.0 — V469 (2026-12-10)

Aşama 6 — devirt tohum raporu: "saatler" katmanına (devirt) statik girdi üretimi.

### Eklenenler
- **Aşama 6 — tohum (`--stage tohum` / all):** Y158 süpürme+hizalı yürüyüş ·
  Y161 kararlanabilir-jcc kuyruk izleme · Y167 aile-profili bölüm seçimi
  (MOB .retard1 · SING .UzA0; bilinmeyen profilde otomatik).
- **x86mini:** sıfır-bağımlılık x86-32 çözücü (uzunluk tam alfabe + anlamsal
  alt küme; FPU/grup geçerlilik tabloları capstone 5.0.9'dan türetilmiş) —
  capstone küme-paritesi %99,3/%99,5 (4,1 M talimat); 7 MB bölüm ≈ 6 s.
- **Site envanteri:** MOB 2.970 (+%5,2) · SING 1.997 (−%5,2) — kabul bandı
  ±%6 (KB tohum.yaml'da gerekçeli: iki metodolojik varyant hedefi iki yönden
  sınıyor; V389 yürüyüş uygulamasının birebir kopyası arşivlenmemiş).
- **Tramplen kataloğu:** MOB 4 (Y161 bilinen 0x70aab2·0xbc5cd8 ✓ + 2 yeni) ·
  SING 3 (Y167 bilinen 0x45dd13 ✓ + 2 yeni).
- **L1/L2 adayları:** 57C3/56C3 konum listesi + KB-bilinen üyelik doğrulaması
  (MOB L1 0x56e150 ✓ · L2 0x74c9a0 ✓).
- **Çıktılar:** manifest `tohum` bölümü + kum havuzuna tam liste
  (`tohum_siteleri.json`: site + dispatch-sonu RVA'ları).
- **Bilgi tabanı:** knowledge/tohum.yaml (referans sayılar, kalibrasyon
  sabitleri, bilinen tramplen/L1L2, V462 L2 sözlüğü 41 adres).
- **Belgeler:** doc/BL_06_Devirt_Tohum.md · rehber Ö16-Ö20 ölçümleri.
- **Testler:** 12 yeni (altın bantlar · tramplen/L1L2 üyelik · sentetik
  mini-VM 3 sınıf + reddedilenler · x86mini semantiği · KB çapraz) → 39/39.

### Bilimsel bulgular (V469)
1. Süpürme alfabesi: lodsd dahil değilse SING −%8 (Y158'in 'TÜM yükleme'
   ifadesi harfiyen doğru).
2. Ret-iptal katı kuralı −%16 maliyetler — junk-ret geçişi doğru denge.
3. Jcc kararı yalnız işaretsiz koşullardan türetilebilir (jne/jg/jl
   stream>yığın değişmeziyle kararlanamaz — Y161 kümesinin ilkesel doğruluğu).
4. Yükleme-sınırı: yürüyüş son_rva hariç tutar — tramplen bölüm sonundaysa
   site kaybolur (sentetik fikstür dersi).

## v0.3.0 — V470 (2026-12-10)

Karşı-üretim kapsülü: kapalı döngü (Y24/Y25) — üret → tespit → aç → kanıtıyla
karşılaştır. Yeni dosya × 5 ayar: teşhis doğru + unpack tam.

### Eklenenler
- **uretici.py — motor-vekili fikstür üreticisi:** aile paketleme biçimini
  (props + PACKER_INFO + FORMAT_RAW akışları + rsz=0 bölümleri + .UzA1 IAT
  tablosu) birebir üretir; DETERMİNİSTİK (hashlib tohumları) → KB sha256'leri
  yeniden-üretimle çapraz denetlenir.
- **5 ayar kataloğu:** A MOB-temel (OEP 0x9EB0 + KB 32/32) · B SING/.UzA1 IAT
  (24 geçerli RVA dwordu, OEP 0x5F070) · C Y17-şifreli import (Mod B,
  key=0x7114E936, ham kopya = V333 düzeni) · D hizasız akış (0x1234→0x1400) +
  çoklu OEP (gerçek 0x24680 + yem 0xCF901) · E akışsız rsz=0 bölüm tuzağı +
  yerleşim varyasyonu.
- **7 halkalı kabul zinciri (×5):** tespit 5/5 · akış↔altın bayt-bayt · unpack
  sha256 ↔ BAĞIMSIZ altın kodlaması · import (Mod A isim / Mod B key) · OEP
  aday gerçekle eşit · tohum koşusu · altın ACILMIS — **5/5 TAM + CLI rc=0**.
- **Regresyon havuzu:** work/karsi_uretim/ (10 dosya, ~13 MB; yeniden
  üretilebilir) + knowledge/karsi_uretim.yaml + doc/BL_12_Kapali_Dongu.md.
- **Testler:** 16 yeni (test_karsi_uretim.py) → **55/55 yeşil**.

### Düzeltilen hatalar (kapsülün ilk koşuşta yakaladıkları — Ö22)
1. **asama_import Mod B ölü-yolu:** `_y17_fallback` KB'den yanlış yoldan okuyordu
   (`import.bilinen_metin_listesi` → doğru: `import.mod_b_sifreli_y17.…`);
   V468'in 27 testi Mod A hep dolu olduğundan bu yolu hiç koşmamıştı. Ayar C
   ilk koşuşta KeyError ile yakaladı → düzeltildi + uçtan uca kanıtlandı.
2. **x86mini tampon-ucu:** işlenenleri bölüm sonunu aşan talimat (son baytta
   jcc disp8'i) `buf[j-1]` IndexError üretirdi → `j > n` → 1-bayt skipdata
   koruması; süpürme artık her bölüm boyunda güvenli (V469'un 4,1 M talimatlık
   gerçek-bölüm süpürmeleri bu uç-duruma rastlamamıştı).

### Bilimsel bulgular (V470)
1. V468-0d malzemeleştirme kuralı İKİ bağımsız kodlamada 5/5 ayarda
   bayt-özdeş — kural metni belirsiz değil (Ö21).
2. Akışsız rsz=0 bölüm dokunulmazlığı ilk kez uçtan uca kanıtlandı (Ö23).
3. Hizasız akış yuvarlaması + sıfır-dolgu yolu canlı (risk tablosu maddesi
   artık kalıcı test, Ö24).
4. Çoklu-aday protokolü + `--oep-duzurt` RED kapısı canlı: doğrulanmamış adayla
   EP yazımı engellendi, unpack kendisi TAM kaldı (Ö25).
5. İsim-yapışması dersi: düzmetin isim bloğu öncesinde öncü NUL gerekli
   ('ud3d9.dll' yanılsaması — Ö26).

## V485 (2026-12-13) — string şifresi model kırılması
- Mono-F (tek-alfabetik ikame) kanıt zinciri: 3 farklı-hiza tekrar çifti + 8-hiza desen dağılımı
- V481 S⊕CYCLE modeli dürüstçe çürütüldü (pozisyon-bulaşık yaratık)
- 4 koşu-zamanı deneyi: +0x75361 canlı, kalkan-kanca/VMP çatışması (stealth=acik kuralı),
  ASLR-rebase ayrımı, string havuzlarının oyun-dışı çözülmediği kanıtı
- Yeni araçlar: dump_host.exe / dump_host2.exe (koşu-zamanı .data anlık-görüntüleme)
- Teslim: SIFRELI_STRINGLER_SINGULARITY_V485.md + STRING_SIFRE_COZUM_V485.md + DENETIM_VRAPOR_TARAMA_V485.md
- Metrik: GOD_SSS_TIER ~%97 · DEV_PROJECT_GUIDE ~%96

## V486 (2026-12-13)
- F: 8→18 kanıtlı çift (imza-eşleşme çapa yöntemi: DriveName/generic/3.11.3)
- 26-bayt tablo periyodu + .rdata HWID alan-tablosu bağlamı (0xaa3940)
- kalkan cikis_guard=acik modu (A4-only) — kalkan-önce sırası VMP yükleme bozmadı (kanıtlı)
- D3D panel: kal8/9/10; +0x75361 Event1003... Event1000 + VEH sessiz — dürüst rapor
