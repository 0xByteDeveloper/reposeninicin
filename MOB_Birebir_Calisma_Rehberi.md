# MOB — metin2-mobware-v3.dll BİREBİR ÇALIŞMA REHBERİ
## ve "DLL'de neler gizliydi, neler çözüldü?" — tam envanter

**Tarih:** 3 Aralık 2025 · **Sürüm:** V387 · **Kapsam:** V365→V387 (tam proje)
**Hedef okur:** Bu çalışmanın sonuçlarını kullanacak/tekrar üretecek kişi.

---

## 0. YÖNETİCİ ÖZETİ

`metin2-mobware-v3.dll` (Metin2 hile DLL'i) üzerinde 23 sürümlük tersine
mühendislik çalışması sonunda: DLL'in **kurulumdan son `ret`'e kadar tüm
yürütmesi** (#123,200,026 → #128,178,817; 4,978,791 talimat) **saf-Python bir
motorla birebir yeniden üretilebilir hale geldi** ve bu birebirlik **beş ayrı
canlı koşuya karşı, dokuz gözlebilir kanalın tamamında kayıt-düzeyinde
kanıtlandı**:

| Kanal | Birebirlik |
|---|---|
| keylog (EBX/ESI/EBP zinciri) | 161,566/161,566 kayıt (%100) |
| yığın YAZMA | 60,000+60,000 (çift-kanıt) + kuyruk 176,272/176,272 |
| yığın OKUMA | 193,770/193,770 insn, 0 fark |
| **İMAJ-bölge OKUMA (V387 yeni)** | **175,452/175,452 insn, 0 fark** |
| EIP ring | 120,000/120,000 |
| EIPS anlık görüntüleri | 9/9 yazmaç |
| Yazmaç durumu (kanal-sonu/crash) | 9/9 (üç kanalda) |
| API çağrıları | 6/6 |
| Çıktı mesajı | 126/126 karakter + MAGIC_RET #128,178,817 |

Aynı çalışmanın ikinci hedefi olan `Singularity_final.dll`'in app-check çatlağı
da sayısal olarak sınırlandı: fark **≥4-bayt/yapısal** sınıfındadır (1-2-3
baytlık yerel yama sınıflarının tamamı dışlandı).

---

## 1. DLL'DE NELER GİZLİYDİ? — KORUMA KATMANLARI ENVANTERİ

DLL, imzalı/tek-binary bir "koruma yığını" taşıyor. Katman katman:

### 1.1 Paketleme (statik gizleme)
- **Sanal bölümler:** `.text`, `.rdata`, `.data` (ve SING'de `.UzA0`) bölümleri
  dosyada **RSZ=0** — içerik dosyada YOK; runtime'da kuruluyor (anti-statik).
- **LZMA + PACKER_INFO tablosu:** tüm gerçek içerik yüksek-entropili `.UzA2`
  paketinde (entropi 7.85); dosya içinde `Src→Dst` eşleme tablosu (32 giriş)
  ile açılıyor. Bu tablonun bulunup okunmasıyla statik unpack üretildi
  (`*_UNPACKED.dll`, OEP: MOB 0x10009EB0 · SING 0x1005F070).
- **İthalat gizleme:** PE import tablosu tek-fonksiyonluk sahte girişlerle
  asılı (20 DLL × 1); gerçek çözümleme runtime'da.

### 1.2 VM sanallaştırma (kod gizleme) — "yürüyüş" (walk)
DLL'in asıl iş mantığı x86 makine kodu değil, **yorumlanmış bayt-kod**:
- **Şifreli VIP:** gerçek yönerge işaretçisi EBP'de *şifreli* tutulur
  (0xf4ad1e5e tabanlı); handler adresi ancak site-özel `delta` eklendiğinde
  doğar.
- **Site-özel mutasyon boru hatları:** 1.346 yürüyüş-yazar konumunun her biri
  kendi `rol→add→ror` dizisiyle `mutate(D)` üretir (ör. site 0x105af17e:
  rol 1 → add 0x24fe7638 → ror 3).
- **Çift-görevli dword'lar:** `mutate(D)` hem anahtara XOR'lanır hem VIP'i
  ilerletir — veri akışı ile kontrol akışı aynı baytlarda.
- **Dispatch delta'ları statik akıştan** gelir (anahtardan bağımsız) —
  anahtar bozulsa bile akış ilerler; bu, kirlenmenin (poison) tespitini
  zorlaştıran tasarım.

### 1.3 Bütünlük mimarisi (dört katman)
1. **Segment-hash'leri:** bölümler üzerinde ayrı bütünlük kontrolleri
   (bizim kopyada GEÇİYOR — segmentler sağlam).
2. **Anahtar-zinciri + verdict:** yürüyüş başında `mov ebx, esi`
   @0x10bb2276 (#128,056,235) ile EBX ← 0x10615fe0 reset edilir; ardından
   ~297 saf-XOR güncellemesi: **k@verdict = 0x10615fe0 ⊕ Σ(mutate(D_i))**.
   Kopyamızda biriken zehir: Δk = 0x8a231d78 → k = 0xf3faa6e0 (tasarım
   değeri 0x79d9bb98 olmalıydı).
3. **Hash2:** statik dosya baytları üzerinde düz CRC-32 (init=0) — V375'te
   "cmp aldatmacası" çözüldü: verdict `cmp`'inin bayrakları HİÇBİR dalca
   tüketilmiyor (neg/xor eziyor); gerçek karar `transform(w,k)` zincirinde
   (w=0xe4af1223, k=0xf3faa6e0 → 0x688735a8, Python modeli %100).
4. **App-check (öz-bütünlük):** VM handler kod bölgesi (0x1036b5e0+4,017
   bayt, SING) üzerinde keyed-CRC (K=0x71847985, T=std⊕K → aslında düz
   CRC-32), sentinel 0x6a8864dd. Bu katma başarısız olunca ekrana
   *"File corrupted! This program has been manipulated and maybe it's
   infected by a Virus or cracked. This file won't work anymore."*
   (126 karakter) gelir.

### 1.4 İçe aktarma (import) gizleme
- **Şifreli isim tablosu:** 521 isim × 21 modül, tek-KDF ile şifreli:
  **`dec[i] = ((rol32(SEED, i mod 32) & 0xFF) + i) ⊕ enc[i]`**, SEED =
  0x37a93a62. Kırıldı → 521 isimlik tam manifesto (MoveWindow,
  VirtualAlloc, NtOpenFile, ... + 3 sahte-isim "KkW65", "Y1I.", "BYi9").
- **Tembel çözümleme:** kalıcı isim→slot tablosu YOK; 128M talimatlık tam
  koşuda yalnız **3 ihracat-yürüyüşü** görüldü (ntdll@#151k,
  kernel32!IsWow64Process@#216k, user32!MessageBoxW@#128.12M) — her biri
  ikili-arama deseniyle (MZ→e_lfanew→export-dir→isim-dizisi→fonksiyon
  dizisi). Çözümleme çağrı-başına, işaretçi yığın-slotunda geçici.

### 1.5 Ortam ve anti-analiz kapıları
- **6 HG (host-gate) kapısı:** emülatör ortamının geçmesi gereken altı
  kontrol (PEB/fs segment, sürüm alanları, KUSER_SHARED_DATA, sahte
  ntdll + syscall emülasyonu, sahte user32 imajı 0x77a00000, ...) — %100
  karakterize.
- **Anti-dump:** runtime'da işi biten bölgeler sıfırlanıyor (SING app-check
  bölgesi runtime dökümünde sıfır — tek kaynak statik unpack).
- **RDTSC tohumlama:** 9 sitede TSC okumaları koşucu-özel tohumlarla
  sabitlenmeli (motor: tsc_tohum tablosu) — aksi halde akış ayrışır.
- **Kendi kendini modifiye eden kurulum:** kurulum fazında retard bölgesine
  yazmalar (imaj sayfa-yazma sayaçları); kurulum sonrası imaj SABİT
  (0 yazılan sayfa — V387'nin lazy-değer kanıtının temeli).

### 1.6 Host/enjektör el-sıkışması
Verdict geçtikten sonraki dispatch: EBP(0x10bca97f) + delta_pass
(0xf36f0eea) = **0x042bb869** — DLL imajının DIŞINDA (0x400000+
bölgesi = yükleyici/host EXE). DLL'in init'i verdict'te biter, kontrol
harici yükleyiciye devredilir. **Bu kopyada host EXE yok** → b-kanalının
doğal sonu burada (yapısal sınır).

### 1.7 Kanal/dal mimarisi (üç-yollu yürüyüş)
Aynı kurulum IV'lerinden yürüyüş üç kanala ayrılıyor; ayırıcı **tek bir
bit**: kaynak hücre [0x10615f1e] bit-0 —
- **0xfc (doğal)** → EBX 0x2660c008 + EBP 0x10bc3f64 (yaşam yolu; yürüyüş
  sürer)
- **0xfd** → EBX 0x6660c008 + EBP 0x50bc3f64 (ölüm yolu; #128,058,031'de
  çöküş)
Kanal seçicisi = **tohum-kanalı + hücre biti** (Y142). a↔b loglarında
199,618 ortak girdinin TAMAMI aynı, tek fark #128,058,031'deki
[0x2f7058] `ret` okuması.

---

## 2. NELER ÇÖZÜLDÜ? — ÇÖZÜM KRONOLOJİSİ

| Sürüm | Tem kırılma |
|---|---|
| V365-368 | Statik unpack (LZMA + PACKER_INFO), PE teşhisi, VMProtect ailesi mutasyon tespiti, sahte-modül altyapısı |
| V369-371 | Ortam kapıları (6 HG %100), koşu altyapısı (unicorn harness + kanca sistemi) |
| V372 | Sahte ntdll + syscall emülasyonu, tembel IAT, istisna motoru |
| V373-374 | Diferansiyel av enstrümantasyonu (ring, snapshot, sayfa sayaçları, olay dökümleri) |
| **V375** | **Verdict anatomisi TAM:** "cmp" aldatmaca (bayraklar tüketilmiyor), transform(w,k) formülü %100, hash2 = düz CRC-32 |
| **V376** | **İsim-KDF çözüldü:** şifreli import tablosu statik okunur oldu — 521 isimlik manifest |
| V377 | 4 koşu + arkeolojik veri setleri; app-check mekanizmasının iz-iterasyonu |
| **V378** | **Zehir kaynağı lokalize:** walk akışının kendisi (0x10615b63-0x10615fe0, ~1.2KB); **tek-yazmaç yamasıyla verdict DOĞAL GEÇTİ** (EBX ⊕= Δk @#128,066,700); el-sıkışma hedefi 0x042bb869 kanıtlandı; SING .UzA0 = mutasyonlu VM handler kodu; tembel-import kanıtlandı |
| V379 | Slot/bytecode fazları, mutasyon tablosu, walk-site modelleri |
| **V380** | **Saf-Python motor** (devirt son katman): unicorn'suz tam yürüyüş + kör pencere çözümü |
| V381-382 | Kurulum zinciri üretimi; bayrak modeli düzeltmeleri (SHRD OF, TEST/AND AF) |
| **V383** | Post-handshake tam üretim; C(-106) %100; motor düzeltmeleri #13 (SHLD/SHRD g=0) |
| V384 | Hizalama + kayıt-116 + tam-kurulum; 1,492 yazma sınıfı bulundu |
| **V385** | **Üç kanal tek-koşuda** (a/b/c aynı IV); yazma kanıtı TAM (176,272/176,272 v378k); kanal seçici çözüldü; motor 14 düzeltme (bsr, SHLD/SHRD, QEMU bayrak modeli 840/840 diferansiyel); SING "keyed-CRC" aslında düz CRC-32; iki-bit MITM 0 hit |
| **V386** | **Okuma kanıtı TAM** (v378l: 193,770/193,770; miss sınıfı 0 kaldı — 1,429 log-sonrası + 8 API-içi); rep hizalaması numaralandırmayla kapandı; SING iki-bayt sınıfı DIŞLANDI (120 ≈ 122 şans) |
| **V387** | **İmaj-okuma kanıtı** (v378m: 175,452/175,452; MBW/FL/MAGIC_RET bölgesi 1,379/1,379); SING üç-bayt sınıfı DIŞLANDI (kapalı-biçim 41.7M gürültü + empirik 464↔454); altıncı canlı koşu-çapraz kanıtı |

**Bugünkü durum:** anlayış ~%99.9 · tam yeniden-inşa ~%99.8 · 107 yöntem
(Y1-Y154).

---

## 3. BİREBİR ÇALIŞMA REHBERİ — NASIL YENİDEN ÜRETİLİR

### 3.1 Gereken dosyalar
```
work/binaries/metin2-mobware-v3.dll              paketli DLL (orijinal)
work/binaries/metin2-mobware-v3.UNPACKED.dll     statik unpack (motor imajı)
work/v378/v378i_imgdump_123200025.bin            retard bölgesi runtime dökümü
                                                  (kurulum-sonrası imaj; 11,194,368 bayt @0x10154000)
work/v378/v378a_snap.bin + v378a_snap_idx.json   yığın anlık görüntüleri (8 KB @0x2f6000)
work/v378/v378{a,d}_keylog.json                  tohum logları (IV + doğrulama hedefi)
work/v378/v378{a,c,d}_olay_{okuma,yazma}.json    tohum/kanıt logları
work/v378/v378c_olay_ring.txt                    EIP ring + kanal-sonu yazmaç başlığı
work/v378/v378{h,j,d}_tamiz.txt                  EIP doğrulama kaynakları
scripts/v380_motor.py                             saf-Python x86 motoru (14 düzeltmeli)
scripts/v385_1_abc_tekkosu.py                     üç-kanal tek-koşu üretimi
scripts/v386_2_c_okuma.py / v387_1_c_imgread.py   c-kanalı okuma/imaj-okuma izli üretim
```

### 3.2 Kurulum IV'leri (c-kanalı, insn #123,200,025 anı)
| Yazmaç | Değer | Kaynak |
|---|---|---|
| EIP | 0x10b86f3c (k0 talimatının sonu) | keylog k0 eip + insn boyu |
| EBP | 0x2f7b50 | keylog k0 |
| EBX | 0x103ce70f | keylog k0 (son kl değeri) |
| ESI | 0x10b86ecc | keylog k0 |
| EDI | 0x106ea6d7 | (sabit — kanal kimliği) |
| ESP | 0x2f7a64 | (sabit) |
| EAX, ECX, EDX | 0 | |
| Yığın | v378a_snap ilk kaydı (8 KB @0x2f6000) | |
| TSC tohumları | 9 site (#128,059,696 … #128,169,575) | rdtsc logları |

`insn0 = #123,200,026` (k0+1). Motor buradan #128,178,817'ye (MAGIC_RET
0xf000010) kadar ~62 saniyede (saf Python) yürür.

### 3.3 Tek-yazmaç yaması — verdict'i doğal geçirme (b-kanalı)
```
V373_REGPATCH = ebx:0x8a231d78@128066700      # EBX ⊕= Δk
```
- #128,066,700'de tek XOR → k@verdict = 0xf3faa6e0 ⊕ 0x8a231d78 =
  **0x79d9bb98** (tasarım değeri) → verdict YAMASIZ FORMÜLLE geçer
  (MessageBox YOK, FAIL yolu hiç alınmaz).
- Sonrası: post-verdict dispatch → **0x042bb869** (host/enjektör bölgesi —
  bu kopyada eşlenmemiş; b-kanalının doğal sonu, `jmp ebp`).
- Kanıt: kl 160,236/160,236 · yazma 60,000/60,000 (hash2/el-squeeze ilk kez)
  · EIPS 3×9/9 · crash durumu 9/9 (`jmp ebp` → 0x042bb869).

### 3.4 Üç kanalın üretimi (aynı IV'den)
| Kanal | Yamalar | Sonuç |
|---|---|---|
| **a** | `V373_MEMPATCH=0x10615f1e:0x1@128057000` (hücre bit-0: 0xfc→0xfd) | ölüm dalı: #128,058,031'de çöküş · kl 159,938/159,938 (fork kaydı dahil) · crash durumu 9/9 |
| **b** | `V373_REGPATCH=ebx:0x8a231d78@128066700` | verdict geçer → el-sıkışma 0x042bb869 · kl 160,236/160,236 |
| **c** | yamasız (doğal) | app-check FAIL yolu: MessageBoxW @#128,141,565 (126 karakter) → FreeLibrary → MAGIC_RET 0xf000010 @#128,178,817 · kl 161,566/161,566 |

Kanal seçicisi (Y142): tohum-kanalı + hücre biti. a↔b ayrımı tek okumada
(#128,058,031 [0x2f7058] `ret`); b↔c ayrımı verdict'te.

### 3.5 Doğrulama zinciri (tam kanıt tablosu)
| # | Kanıt | Değer |
|---|---|---|
| 1 | keylog (EBX/ESI/EBP) | a 159,938 · b 160,236 · c 161,566 — %100 |
| 2 | yığın yazma | c: 60,000+60,000 (çift-kanıt, 0 fark); kuyruk: v378k/l son_yazma 176,272/176,272 |
| 3 | yığın okuma | v378l penceresi: 193,770/193,770 insn, 0 fark; MBW/FL/MAGIC_RET bölgesi 1,427/1,427 |
| 4 | imaj-okuma | v378m: 175,452/175,452 insn, 0 fark (adres+çokluk+değer); MBW/FL/MAGIC_RET 1,379/1,379 |
| 5 | EIP ring | 120,000/120,000 |
| 6 | EIPS anlık görüntü | 9/9 yazmaç × kontrol noktaları |
| 7 | kanal-sonu yazmaç durumu | 9/9 (c ring-başlığı; a,b crash) |
| 8 | API çağrıları | 6/6 (GMFNW/GPWS/GUOIW/LLA/MBW/FL) |
| 9 | mesaj + MAGIC_RET | 126 karakter TAM · #128,178,817 |
| 10 | canlı determinizm | v378k↔l (4/4) · v378m↔l (5/5) · v378m↔1.koşu (5/5) — bayt-bayt |

Motor "miss" muhasebesi: 1,437 = 1,429 log-sonrası bölge (v378l ile kapandı)
+ 8 API-emülasyon içi (kancasız-ortam modeli) + **0 kalan**.

### 3.6 Komut tarifleri
```bash
# canlı c-kanalı koşusu (imaj-okuma dökümüyle — V387)
V373_IMGRING=400000 bash scripts/v387_kosu_m.sh

# motor: üç kanal tek koşuda (V385)
python3 scripts/v385_1_abc_tekkosu.py

# motor: c-kanalı okuma iziyle (V386)
python3 scripts/v386_2_c_okuma.py

# motor: c-kanalı imaj-okuma iziyle (V387)
python3 scripts/v387_1_c_imgread.py

# karşılaştırmalar
python3 scripts/v387_3_img_dogrula.py     # imaj-okuma + determinizm + koşu-çapraz
python3 scripts/v385_3_v378k_dogrula.py   # yazma-tamamı
python3 scripts/v386_3_v378l_dogrula.py   # okuma-tamamı
```

---

## 4. KALANLAR (yapısal sınırlar — bu kopyada veri yok)
1. **Host/enjektör bağlamı:** verdict sonrası el-sıkışma hedefi 0x042bb869
   harici yükleyici EXE'sinin bölgesi — bu kopyada yok. OK-yolunun son
   adımı (ve kalan ~516 ismin tembel çözülenmesi) ancak mini-host
   simülasyonuyla izlenebilirdi.
2. **SING app-check farkı:** ≥4-bayt/yapısal sınıf (1/2/3-bayt yerel yama
   sınıfları sayısal olarak dışlandı; paketli dosyada .UzA0 raw verisi
   yok — tek kaynak elimizdeki UNPACKED dökümü, o da gerçekten
   değiştirilmiş). App-check bu kopyada TASARIMI GEREĞİ çalışıyor.
3. **Tam statik devirt:** 1.346 sitenin mutasyon boru-hattı tablosu —
   model ölçüm-doğrulanmış (%45→%100 giden yol tanımlı); motor bu tabloya
   ihtiyaç duymaz (imgdump + IV'lerle çalışır).

---

## 5. DOSYA ENVANTERİ (teslim edilmiş başlıca çıktılar)
- `download/DURUM_RAPORU_V365..V387.md` — sürüm sürüm durum raporları
- `download/Yontemler.md` — 107 yöntem (Y1-Y154) + dersler
- `download/v387_kritik_bulgular.json` — bu sürümün makine-okunur özeti
- `download/mob_import_manifesti.json` + `mob_sifreli_isim_tablosu_cozuldu.txt`
  — 521 isimlik çözülmüş import manifestosu
- `download/mob_iat_rebuild.def` + `mob_iat_rebuild.json` — IAT rebuild malzemesi
- `work/v379/v387_2_sing_ucbayt.json` — üç-bayt dışlama kanıtı
- `work/v380/v387_1_c_imgread*.json` + `v387_3_img_dogrula.json` — imaj-okuma kanıtı

---

## 6. SING BÖLÜMÜ (V391-3 statik devir + V392 canlı koşu)

Ailenin ikinci örneği Singularity_final (.UzA0 = VM kodu, .UzA2 = 7MB şifreli
akış). MOB yöntemlerinin doğrudan aktarımıyla elde edilenler:

- **Aynı VM çekirdeği** (statik site-boru envanteri): 2.106 dispatch site +
  1.283 mutasyon-site; uzak-zincir 316/316 çözüldü, hepsi TEK tramplene
  (push ebp; ret, 0x1045dd13 — MOB'da 2 tramplen vardı) %100 yoğunlaşıyor.
- **Boru alfabesi**: SING ⊂ MOB (10 ortak op; yalnız and×2 MOB'a özgü).
- **16-bit D1-D5 ailesi** SING'de de mevcut (xor bx,R16 ×112, keymix ×131) —
  aile-geneli mekanizma.
- **İsim-KDF**: SEED=0x343c3dc2 (MOB: 0x37a93a62), aynı rol32 formülü;
  444 isimlik statik manifest (sing_import_manifesti.json).
- **Uygulama-check (V392 düzeltmesi)**: SBOX@0x1048c704 (CRC^K, K=0x71847985)
  ile 4.017 baytın keyed-CRC hash'i hesaplanıyor; sentinel'li
  `cmp edx,0x6a8864dd` @0x1042f14b ÇÖP-obfuscation (ardındaki `and esi,0xff`
  ZF'yi yıkıyor) — gerçek tasarım **hash-as-key** (hash sonraki aşamanın
  anahtarına karışıyor). Çatlak .UzA0 → yanlış anahtar → çözülemeyen faz.
- **Doğal akış (v392c, ilk 140.6M-sonrası gözlem)**: isim-çözümleme
  140.337M'de AKTİF (ntdll.dll blob okundu), 140.351M'de NtRaiseHardError
  ismi çözüldü (fail-yolu), 141.3M'de savrulma. Tembel-isim fazı bu kopyada
  yapısal olarak erişilemez — orijinal .UzA0 baytları gerekir.
- **Terminal kod-çiftliği** (aile ortak): MOB 0x10bf9709-0x10c00320 ve SING
  0x10bee200-0x10bf6200 — 12-bayt periodlu obfuscation handler çiftlikleri;
  veri tablosu değil (kod-veri karışması hatasına dikkat — Y169).

**Karşılıklı ders:** iki örnek aynı çekirdeği paylaşıyor; örnek-özeli
farklar (tramplen sayısı, K sabiti, SEED, bölüm adları) yapılandırma
düzeyinde. Yöntem kataloğu üçüncü örneğe (VMP394 adayı) doğrudan
taşınabilir durumda.
