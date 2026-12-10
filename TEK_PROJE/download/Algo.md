# Algo.md — VMP 3.9.4 KORUMALI DLL ÇÖZME: NOKTA ATIŞI ALGORİTMA VE FORMÜLLER

**Tarih:** 4 Aralık 2026 · **Amaç:** TotalGuided.md'deki sürecin damıtılmış, keşif
aşamaları ve ölü yollar çıkarılmış hali. Bu belge, aynı ailedeki (VMProtect 3.9.4,
Virtualization+Mutation="Ultra") yeni bir DLL verildiğinde sırasıyla uygulanacak
ADIMLAR + FORMÜLLER + SABİTLERDİR. Hiçbir adım atlanamaz; sıra önemlidir.
Not: Keşif aşamaları ve başarısız denemeler bilinçli olarak YOK BURADA — onlar
TotalGuided.md'de. Bu belge yalnız "işleyen" nokta atışı bilgisidir.

---

## ADIM 0 — GİRDİ TEŞHİSİ (dakikalar)

1. **İlk bayt + bölüm tablosu:**
   - Hedef fonksiyon ilk baytı: `E9`→mutasyon (gövde yerinde+junk) · `E8`→virtualize
     CALL-stub · `00/CC`→pack · `FF25/FF15`→import thunk.
   - Bölüm tablosunda **RSZ=0** kalıbı = sanal bölüm (içerik pakette). Bölüm ADINA
     güvenme (`.FYP/.cqM/.retard1/.UzA2` derleme-başı rastgele).
2. **Şifreli blob bölgesi teşhisi:** histogram (düz değil) + lag-özilinti (0'a yakın)
   + 7.5+ entropi → VM akış bölgesi (MOB: `.retard1` 7MB; SING: `.UzA2` 7MB).
3. **32/64-bit ilk adımda netleştir.**

## ADIM 1 — STATİK UNPACK (5 adım, saatler)

```
1) RSZ=0 bölümleri işaretle → paket bölümünü bul (en yüksek entropi)
2) LZMA props imzası ara: 5D 00 00 00 01  (dosyada TEK aday olmalı)
3) PACKER_INFO tablosu: magic 0xFACE0100; girdi = {uint32 Src, uint32 Dst} × 8 bayt;
   İLK girdi props'u gösterir (Dst=5). Sonraki girdiler Src→Dst decompression haritası.
4) LZMA decode: python lzma FORMAT_RAW, filtre LZMA1 dict=1<<24 lc=3 lp=0 pb=2
   (BAŞLIKSIZ + boyut alanı YOK — end-marker'lı; ALONE başlığı ARANMAZ)
   Dst RVA'ya yaz → sanal bölümler dolar → *_UNPACKED.dll
5) Doğrulama: OEP baytları orijinal RVA'da sapasağlam (32/32 bayt); import thunk'lar
   ff25→e8 ailesi farkları sınıflanabilir.
```
Örnek sonuç: MOB OEP=0x10009EB0, SING OEP=0x1005F070 (SING'de TLS-VA tuzağına dikkat:
OEP tırmanışını TLS callback değil thread-spawner'dan yap).

## ADIM 2 — İSİM-KDF: ŞİFRELİ IMPORT MANİFESTİ (tek formül)

**Formül (aile-sabit):**
```
dec[i] = ((rol32(SEED, i mod 32) & 0xFF) + i) XOR enc[i]
```
- `enc` = isim-blob bölgesindeki ham baytlar (unpack edilmiş imajda, VM akış bölgesi
  İÇİNDE isim adası: MOB 0x1055xxxx-0x10bfxxxx bandı).
- `i` = ismin kendi içindeki bayt indeksi (isim SIFIRINDAN başlar — her isim kendi
  i=0'ından çözer).
- **SEED aile değerleri:** MOB=0x37A93A62 · SING=0x343C3DC2. Yeni örnekse ADIM 9'daki
  SEED avıyla bulunur.

**Uygulama:**
1. İsim bölgesinde her ofsetten çözümle (her-hiza tarama; kelime filtresi:
   `^[A-Za-z][A-Za-z0-9_@.]{3,}$`).
2. Gerçek kayıtların **önünde 00-ayraç baytı** var (E3 ayırıcısı); gürültüde yok.
3. Çıktı: tam import manifestosu (MOB: 521 kayıt/21 modül; SING: 444 kayıt).
4. **Runtime doğrulama:** emülatörde isim-çözümleme penceresinde okunan ofsetler,
   çözülen gerçek isimlerin ofsetleriyle örtüşmeli (gürültü HİÇ okunmaz).

**Gürültü sınıflaması (4 mekanik kanıt — hepsi otomatik uygulanır):**
1. KDF-inversiyon: kaydın çözümü bilinen API sözlüğünde 0 isabet (852 isimlik sözlük,
   tüm başlangıç ofsetleri).
2. Runtime-okuma: emülatör kanallarında o ofset HİÇ okunmadı.
3. 00-ayraç ön-eki YOK.
4. Beklenti matematiği: kelime-benzeri rastgele çözümleme sayısı L4≈113.8, L5≈31.1
   (kontrol-SEED kalibrasyonuyla uyumlu olmalı).

**İkinci tablo/ikinci SEED hipotezini kapatma (SEED avı):**
- Aday uzay = kanonik atomlar (el-sıkışma hash, sözleşme yazmaçları, iki SEED, SBOX-K,
  VIP'ler, anchorlar, tramplenler, mini-IAT, bölge SBOX-CRC'leri) × kapalı-form
  türevler (~, bswap, rol1..31, tüm çiftler xor/+/−) → ~2.800 aday.
- Vektörel iki-aşamalı tarama: 8-bayt yazdırılabilir önsüzgeç (numpy AND) → aday
  ofsetlerde tam çözümleme. Eşik: ≥5 GERÇEK isim üreten aday = gerçek SEED.
- Beklenen sonuç: TEK tablo, TEK SEED (doğrulanmış: MOB ve SING'de ikinci tablo yok).

## ADIM 3 — VM MİMARİSİNİN STATİK ENVANTERİ

1. **Dispatch site taraması** (VM bölgesinde):
   - `push ebp; ret` (S1) · `jmp ebp` (S2) · uzak-zincir: `add ebp,imm; ...; jmp ebp`.
   - MOB: 2.822 site (1.373+816+633), 299 tekil boru. SING: 2.106 dispatch + 1.283
     mutasyon sitesi. Tramplen sayısı: MOB 2, SING 1 (push ebp;ret @0x1045dd13).
2. **Mutasyon borusu (pipeline) modeli:** her yürüyüş-yazar sitede
   `mutate(D) = ror( add( rol(D, r1), k ), r2 )` ailesi (site-özel r1,k,r2;
   ör. site 0x105af17e: rol 1 → add 0x24fe7638 → ror 3). Boru alfabesi: rol/add/ror/
   xor/not/... 16-bit D1-D5 ailesi (xor bx,R16 ×112, keymix ×131) aile-geneli.
3. **VIP protokolü:** VIP = dispatch'in RETADDR+1'i; EBP'de ŞİFRELİ tutulur
   (VIP_base ⊕ delta). **Y73 VIP decoder serisi:** `xor ebx,edx; add edi,edx`.
4. **δ-boru atama tablosu (statik devirt için):** her dispatch kuyruk sitesi için
   hizalı yürüyüş + süpürme envanteriyle site→boru eşlemesi; δ akışları
   anahtar-evrimi hakemliğiyle statik çözülür (MOB: 1.096/1.096 doğrulandı).
5. **Terminal çiftlikleri:** 12-bayt periodlu obfuscation handler KOD bölgeleri
   (MOB 0x10bf9709-0x10c00320; SING 0x10bee200-0x10bf6200). VERİ tablosu değildir —
   taramada 'periyodik veri' sanılmaz (kod-veri ayrımı zorunlu).
6. **Uzak-zincir kuyrukları:** kararlanabilir jcc'lerle statik izlenir; hepsi
   tramplen(ler)e yoğunlaşır (SING 316/316 → tek tramplen).

## ADIM 4 — EMÜLATÖR KOŞUSU (Unicorn 32-bit Win32)

**Kurulum reçetesi (bağımlılık sırası önemli):**
1. PE görüntüyü base'e ser; düşük bellek (0..0x40000) önceden eşle.
2. Dönüş adresini YIĞINA yaz (emu_start(başlangıç, dönüş) değil — vmenter çerçevesi
   dönüşü yığından çeker).
3. TÜM GP yazmaçlarına GEÇERLİ işaretçiler (giriş obfuscasyonu canlı kayıtları okur;
   çöp değer → yanlış dal → aldatmaca akış).
4. TEB/PEB/Ldr/KUSER_SHARED_DATA(0x7FFE0000) GERÇEK Windows değerleriyle
   (BeingDebugged=0, NtGlobalFlag=0, NtQIP(DebugPort)→0).
5. Sahte modüller GERÇEK export tablolarıyla (ntdll, kernel32, user32 @0x77a00000...);
   sahte ntdll + syscall emülasyonu (istisna-tabanlı VM için VEH davranışı da).
6. RDTSC koşucu-özel sabit tohumlarla (akış ayrışmasını önler; MOB'da 9 site).
7. API emülasyon katmanı: stdcall + dönüş-değer tohumları + kanca-argüman kaydı.

**Doğru yol / aldatmaca ayrımı:** 0 bellek olayı = aldatmaca akış; ≥olay = doğru yol.
**Kanca/ring enstrümantasyonu (kanıt kanalları):**
keylog (EBX/ESI/EBP zinciri) · olay-okuma/yazma (adres+değer+insn) · EIP ring ·
EIPS anlık yazmaç görüntüleri · imaj-bölge okuma ringi · sayfa yazma sayaçları ·
MEMPATCH/REGPATCH enjektörü (koşu-içi zamanlamalı).

## ADIM 5 — ANAHTAR ZİNCİRİ + VERDICT FORMÜLLERİ (MOB değerleriyle)

```
Anahtar zinciri (walk):
  reset:  mov ebx,esi @0x10bb2276  → EBX ← 0x10615fe0 (akış-tepe işaretçisi)
  güncelleme: ~297 saf-XOR:  k ← k ⊕ mutate(D_i)
  k@verdict = 0x10615fe0 ⊕ Σ(mutate(D_i))

Verdict (saf anahtar testi):
  transform(w,k) = ~rol1( (w ⊕ k) − 0x4b994f98 )
  w = [0x10615b63] = 0xe4af1223  (STATİK imaj sabiti)
  k_req = 0x79d9bb98   (tasarım değeri)
  k_poison = 0xf3faa6e0 (bu kopyada biriken zehirli değer)
  Δk = 0x8a231d78       (zehir miktarı)
  cmp hedefi: 0x5c454bb9 (bayraklar hiçbir dalca tüketilmez — cmp aldatmacası;
               gerçek karar transform zincirindedir)

Zehir DÜZELTMESİ (tek-yazmaç yaması):
  insn #128,066,700'de  EBX ⊕= 0x8a231d78  →  k = 0x79d9bb98 → verdict doğal GEÇER

El-sıkışma (post-verdict dispatch):
  EBP(0x10bca97f) + delta_pass(0xf36f0eea) = 0x042bb869   (DLL-DIŞI, host/loader EXE)

Kanal seçici (üç-yollu yürüyüş):
  [0x10615f1e] bit-0:  0xfc → yaşam (EBX 0x2660c008, EBP 0x10bc3f64)
                        0xfd → ölüm (EBX 0x6660c008, EBP 0x50bc3f64, çöküş)
  b↔c ayrımı verdict'te; a↔b ayrımı tek okumada (#128,058,031 [0x2f7058] ret)

hash2: statik dosya baytları üzerinde DÜZ CRC-32 (init=0), bölge bazlı.
  ("keyed-CRC" görünümü SBOX^K artefaktı; K=0x71847985 SING'de)

SING app-check: SBOX@0x1048c704 (CRC⊕K, K=0x71847985), 4.017 bayt @0x1036b5e0;
  sentinel cmp edx,0x6a8864dd @0x1042f14b = ÇÖP-obfuscation (and esi,0xff ZF'yi
  yıkıyor); GERÇEK tasarım = hash-as-key (hash sonraki aşamanın anahtarına karışıyor).
  Çatlak .UzA0 → yanlış anahtar → çözülemeyen faz → NtRaiseHardError fail-yolu.
```

**Sınır kuralı:** DLL init'i verdict'te biter; kontrol 0x042bb869'daki harici
yükleyiciye devredilir. Host EXE kopyada yoksa OK-yolunun son adımı (tembel isim
çözümlemeleri dahil) yapısal olarak erişilemez — bu 'boşluk' değil, veri-dışı sınırdır
(43 mini-host senaryosu + 4-sınıf eliminasyonla kanıtlanır).

## ADIM 6 — SAF-PYTHON MOTORU (devirt son katmanı)

1. **Girdi (IV seti):** imgdump (kurulum-sonrası retard bölgesi anlık dökümü) +
   9 yazmaç IV (keylog k0 kaydından) + 8KB yığın anlık görüntüsü + 9 TSC tohumu +
   junk-API adres çözümlemeleri.
2. **Motor:** x86 semantic core + QEMU kesin bayrak modeli (SHLD/SHRD g=0, RCR/RCL
   sayı-maskesi &0x1F, mul bayrakları, cmp bellek, bsr...) + UB-semantik envanteri +
   kronolojik bayt-tohumu (çakışan hücrelerde en-geç-yazma kazanır).
3. **Üretim:** #123,200,026'dan MAGIC_RET'e kadar ~5M talimat, ring'siz, saf Python.
4. **Doğrulama — 9 kanalın TAMAMI birebir olmalı:**
   keylog · yığın-yazma · yığın-okuma · imaj-okuma · EIP ring · EIPS · kanal-sonu
   yazmaç durumu · API çağrıları · çıktı mesajı (126 karakter) + çoklu-koşu
   determinizmi (4-5 koşu bayt-bayt).
5. **Fark sınıfı muhasebesi:** her miss ya 'log-sonrası bölge' ya 'API-içi kancasız
   ortam' ya da 'gerçek model hatası' olarak sınıflanır; 0 sınıflanamayan miss
   kalmadan tur kapanmaz.

## ADIM 7 — KORUMA SINIFI TEŞHİSİ (imza deneyi)

Aynı 5-imza profili (S1 push-ebp;ret yoğunluğu, S2 jmp-ebp, S3 tramplen sayısı,
S4 boru alfabesi, S5 16-bit D1-D5) hedef + referans varyantlarda ölçülür:
- **Virtualization kanıtı:** yüzlerce push-ebp;ret (MOB 705/7MB = 10.1/100KB; tek
  fonksiyon korumalı referans: 3 mutlak) + dev VM bölümü (referans Mutation varyantı
  AYRI VM bölümü AÇMAZ — yerinde obfuske).
- **Mutation kanıtı:** runtime evrim sayıları + kopyalı VIP decoder siteleri
  (MOB 1.346) + 16-bit D1-D5 ailesi.
- İkisi birden = **Ultra (V+M)**. Ölçek-uyumsuzluğu dürüstçe not edilir: referanslar
  tek fonksiyon korur, hedef tüm ikiliyi — sayısal değil SINIF-PROFİL eşleşmesi kullanılır.

## ADIM 8 — AİLE-DEVRİ PROTOKOLÜ (yeni örnek: SING, VMP394, ...)

1. Statik unpack (ADIM 1) → bölge teşhisi (ADIM 0).
2. SEED avı (ADIM 2): bilinen SEED'ler + el-sıkışma atomları kapalı-form türevlerle
   denenir; isim manifesti çıkar.
3. Statik VM envanteri (ADIM 3): dispatch siteleri, tramplenler, boru alfabesi,
   uzak-zincir kuyrukları, terminal çiftliği.
4. Fark tablosu: yeni örnek ↔ bilinen örnek (boru alfabesi alt-küme mi, tramplen
   sayısı, SEED, K sabiti, bölüm adları — hepsi YAPILANDIRMA düzeyi farktır).
5. Emülatör koşusu (ADIM 4) + formül türetimi (ADIM 5): sabitler örnek-özeldir ama
   ŞABLON ailedir (reset-XOR zinciri, transform biçimi, hash-as-key).
6. Yeni örnekten öğrenilen her şey kataloga geri yazılır (aile-genellemesi güçlenir).

## ADIM 9 — SINIR TESPİTİ (ne zaman DURULUR)

- Açık hipotez kalmadıysa (formül envanteri %100),
- liste tamlığı 3 eksende (yapısal tarama + runtime çapraz + SEED avı) kapandıysa,
- kalan tek kalem 'kanıtlanmış veri-dışı sınır' ise (host-fazı, anti-dump edilmiş
  bölge, kopyada olmayan ikili) → DUR. Elde-edilebilir bilginin %100'üne ulaşıldı.

---

## SABİT ENVANTERİ (tek yerde — hızlı başvuru)

| Sabit | Değer | Nerede |
|---|---|---|
| MOB isim-KDF SEED | 0x37A93A62 | isim tablosu |
| SING isim-KDF SEED | 0x343C3DC2 | isim tablosu |
| LZMA props | 5D 00 00 00 01 | paket bölümü |
| PACKER_INFO magic | 0xFACE0100 | ham dosya |
| verdict w | 0xE4AF1223 | [0x10615b63] statik |
| verdict k_req | 0x79D9BB98 | tasarım |
| Δk (zehir) | 0x8A231D78 | walk akışı |
| transform sabiti | 0x4B994F98 | ~rol1((w⊕k)−C) |
| cmp hedefi | 0x5C454BB9 | (aldatmaca) |
| delta_pass | 0xF36F0EEA | el-sıkışma |
| el-sıkışma EBP | 0x10BCA97F | +delta_pass→0x042BB869 |
| SING SBOX-K | 0x71847985 | app-check |
| SING sentinel | 0x6A8864DD | (çöp-obfuscation) |
| SING tramplen | 0x1045DD13 | push ebp;ret |
| VIP taban | 0xF4AD1E5E | EBP-şifreli VIP |
| kanal hücresi | [0x10615F1E] bit-0 | 0xfc/0xfd |

## TOOL ENVANTERİ (hangi iş için hangi betik sınıfı)

| İş | Betik ailesi (scripts/) |
|---|---|
| Teşhis/unpack | FAZ-1 TersineCevirici reçetesi (Y22 5-adım) |
| Unicorn koşu + kancalar | v377_kosu_*.sh, v378_kosu_*.sh altyapısı |
| Ring/olay analizi | v378_gorev*, v379_gorev* |
| Saf-Python motor | v380_motor.py (14 düzeltmeli çekirdek) |
| IV üretimi | v381/v382/v383 zinciri |
| 3-kanal üretim + doğrulama | v385_1, v386_2, v387_1/3 |
| Mini-host sürücü | v388_1a |
| Site→boru + δ çözümü | v389_1a/1b |
| Motor'suz VIP zinciri | v390_1a/1b |
| KDF çapraz + devir | v391_0*, v391_3 |
| Sözlük inversiyonu + SING | v392_1*, v392_2 |
| Gürültü/SEED avı/farm/koruma | v393_1a..4 |

**Son kural:** Her adımın çıktısı JSON + rapor olarak arşivlenir; her iddia kanıt
sayısıyla yazılır; ölçülmemiş şey "çalışıyor" sayılmaz.
