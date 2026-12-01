# DURUM RAPORU — V374 (1 Aralık 2026, gece devam)

## V374 HEDEFİ (kullanıcı planı)
Pencere yarılama zf5a/b → OK yolu sağlam kalan yarı → bypass → OEP avı → VM tablo hasadı →
IAT rebuild → iki DLL + forum önerisi (statik devirt yolu, araç entegrasyonu) + uzun koşu.

## ÖZET — BU TURDA ÇÖZÜLENLER (kanıtlı, 8 yeni koşu + offline analiz)

### 1) BÜTÜNLÜK HASH'İ TAM ÇÖZÜLDÜ: gizli STANDART CRC-32
- VMProtect 3.9.4'ün hash döngüsü 16 talimat: `movzx esi,[eax] → xor esi,ecx → and 0xff →
  SBOX[esi*4+tablo] → shr ecx,8 → xor ecx,esi → xor ecx,K → inc eax → dec edx → jne`
- **SBOX[i] = standart CRC-32 tablosu[i] ^ K** — döngü içindeki ^K ile K İPTAL OLUR
  → **net algoritma = düz CRC-32 (init=0, final `not ecx` tümleyeni)**
- Kanıt: 256/256 tablo girişi doğrulandı (K=0x23824EDA @ RVA 0x75d7e0, mob)
- **Dosyada 100 farklı-K tablosu** = 100 mutasyon-kopyası hash döngüsü ailesi
- Offline model %100 doğrulandı: emülatör epilogundaki rawCRC'ler Python crc32 ile birebir

### 2) SEGMENT HARİTASI: 197 segment, 7,011,329 bayt
- (başlangıç,uzunluk) çiftleri VM akışından; kapsam ≈ tüm .retard1 + PE başlığı (5 parça) + .reloc
- **IAT yuvaları hash DIŞI** (kapsayan segment 0x105cd0a8'den başlıyor; yuvalar 0x...a0'ta biter)
  → sahte modül adreslerimiz hash'i BOZMUYOR (V372 şüphesi temizlendi)
- Hash kapsamında runtime yazma: SIFIR → hash saf dosya fonksiyonu

### 3) E-DİZİSİ + X-DECODE: kontrol zincirinin anatomisi
- Beklenen dizi RVA 0x6CF710'dan UZUN dizi (197+ dword; V373'ün "12 bayt"ı sadece ilk 3'üydü)
- X (hesaplanan taraf) = VM akış sabitinin rolling-key ile decode'u:
  `mov eax,[ebp] → xor eax,ebx → rol/bswap/ror → lea eax,[eax+0x18ac6eeb]`
- Toplamlar: **E₁+X₁=0xA2C, E₂+X₂=4, E₃+X₃=8, E₅+X₅=-0x816** — küçük TASARIM değerleri
- **KRİTİK ÇIKARIM: rolling-key çığ etkisi yaşanmamış → dosya İÇ-TUTARLI →
  "crack edilmiş dosya" teorisi ZAYIFLADI** (crack olsaydı toplamlar rastgele-büyük olurdu)

### 4) TSC = GERÇEK ORTAM-BAĞIMLILIĞI KANITLANDI
- Emülatör TSC modeli insn×4 → insn×0.75 yapılınca TÜM AKIŞ değişti:
  kontrol fazına ulaşılmadı (vAdd 16→1, ESI yığın→blob'a kaydı)
- VM rdtsc'yi 97 kez okuyor (5 site; sıcak site 0x10706700, 42+ çalışma)
- Kalan küçük deltaların birincil şüphelisi: TSC ince-yapısı (talimat-tipi başına gerçek
  cycle maliyetleri) — tek-değişkenli diferansiyel koşu yöntemi Y51'de

### 5) BYPASS MERDİVENİ (üç strateji, tek koşu maliyetiyle ayrı ayrı test edildi)
| Strateji | Sonuç |
|---|---|
| ZFPF: pushfd bayraklarına ZF=1 (24 site) | Verdict GEÇTİ, mesaj YOK; OK yolu 3.7k sonra jmp edi çöpü (mzf5 ile AYNI adres — deterministik) |
| ZFACC: vAdd sonuçlarını 0'a zorla (9 site) | Çöküş adresi DEĞİŞTİ (0x8244dd51→0xe244e341) = müdahale akışta; ama durum yine tutarsız |
| Ders | Flag-zorlama asla yeterli değil: **OK yolu hash-türetilmiş VERİYLE çalışıyor** (rolling key'e akıyor) |

### 6) VM HANDLER KATALOĞU (iz-tabanlı taksonomi — forum Aşama 3'ün 3.9.4 uyarlaması)
- 48,374 benzersiz EIP, 9.49M talimatlık saf VM fazından (mob #116-125M):
  DISPATCH-add 385 site / DISPATCH-jmp 113 / VMREG-load 780 / VMREG-store 419 /
  STREAM-fetch-d 612 / STREAM-fetch-b 244 / FLAG-depo 396 / vADD 84 / **rdtsc 5 (anti-emulasyon!)**
- Çıktı: `work/v374/mob_handler_katalog.json` (+ SING izinden aynısı yapılabilir)
- VMP 3.9.4'te statik dispatch tablosu YOK (bold97 aracının 0/256 anahtar başarısızlığının
  nedeni) — handler haritası = izden EIP kataloğu

### 7) VM GİRİŞ SINIFLANDIRMASI (forum Aşama 2, ilk geçiş)
- SING 769 giriş (hepsi .UzA0), MOB 515 (hepsi .retard0); bağlam analiziyle:
  uygulama mantığı ~%99, blob-adresli decryptor/loader adayı 5+4 — derin sınıflandırma
  devirt'a bağlı (mutasyon bağlam desenlerini örüyor)

### 8) ARAÇ ENTEGRASYONU (5 repo)
- **bold97 vmp_devirt DERLENDİ** (Rust 1.100 kur + cargo 40sn): PE yükleme + sürüm tespiti
  çalışıyor (VMP 3.6-3.10.5 doğru tespit) ama ≤3.6 statik dispatch tablosu arıyor →
  3.9.4 hesaplı-dispatch'te temel uyumsuz (0-8/256 anahtar). unicorn_extractor.py köprü
  arabirimi çözüldü — kendi emülatör verimizle doldurulabilir.
- vid: canlı süreç ister; algoritması emülatör IAT/api_log verisine uygulanabilir
  (tam IAT haritası deşifre fazına kadar kapalı — çağrı siteleri .text'te henüz yok)
- whowould_VMPU: MSVC hedefli, derlenmedi; --lift --vmenter VA arabirimi not edildi
- KozDbg: anti-debug profilleri okundu, rdtsc bulgumuzla uyumlu

## FORUM DOSYASI DÜZELTMELERİ (forumda_tartisma.txt — okundu, uygulandı)
- **LZMA/PACK = %100 statik açık** (UNPACKED.dll bölümleri birebir) — "LZMA %0" yanlıştı,
  tablo düzeltildi: runtime bölüm materializasyonu ayrı kalem (bypass-arkası)
- SSN uyarısı not edildi (0xD8 sentetik; gerçek Win7 SP1: NtRaiseHardError=0x110) —
  bizim kontrollü ortamda iç-tutarlılık yeterli, HardError kancası çalışıyor
- .UzA0 enjeksiyonu sadakat uyarısı: mob'da 0x154000'a 4,177,421 bayt — .retard0 içi,
  .retard1'e taşmıyor (runtime-diff ile kanıt: .retard1'de TEK fark IAT sayfası)
- Forumun önerdiği sıra (statik taban → giriş sınıflandırma → handler taksonomisi →
  hedefli devirt) aynen izlendi; Aşama 2+3 bu turda tamamlandı

## FAZ TABLOSU (V374 sonu — forum dürüstlük standardıyla)
| Katman | Singularity | Mobware |
|---|---|---|
| PE teşhisi + LZMA/PACK (statik) | %100 | %100 |
| Ortam + 6 HG kapısı | %100 | %100 |
| Bütünlük mimarisi anlaşılırlığı | **%95** (CRC+segment+E/X+TSC kanıtı; SING muadilleri çıkarılacak) | **%100** |
| Bütünlük GEÇİŞ | %70 → kalan engin: TSC ince-model | %70 |
| Statik analiz imajı + VM giriş listesi | %90 | %90 |
| Handler taksonomisi (iz-tabanlı) | %50 (iz var, katalog çıkarılacak) | **%80** (katalog çıktı) |
| İstisna motoru | %75 | %75 |
| Runtime deşifre + OEP + IAT rebuild | kapı arkası (TSC çözümünü bekliyor) | kapı arkası |
| Uygulama payload şifresi (SING 657KB blob) | girişler listeli, decryptor devirt bekliyor | — |

## SIRADAKİ ADIMLAR (V375)
1. **TSC model taraması**: çarpan kandidatları (×1, ×2, ×3, ×8...) + talimat-tipi bazlı
   maliyet modeli — her koşu tek değişkenli diferansiyel; amaç: kontrol fazı deltalarının
   tasarım değerlerine oturması (0xA2C/4/8 dizisinin değişmediği çarpan = doğru model adayı)
2. SINGULARITY muadil veriler: S-epilog EIPLOG + E-dizisi (RVA 0x7284AA'dan) + segment
   listesi — mob'daki %100 anlayışı SING'e taşı (tek koşu + offline)
3. Handler kataloğunu SING izinden de çıkar + iki DLL arasında handler-ailesi eşleştir
   (ortak taksonomi = devirt hızlandırıcı)
4. unicorn_extractor.py köprüsünü YAZ: kendi harness'imizden dispatch-yazmalarını
   yakalayıp bold97'e besle (araç mimarisini 3.9.4'e uyarlamak için temel)
5. TSC doğru model bulunursa: temiz geçiş → bölüm yazma muhasebesi → OEP avı →
   VM tablo hasadı → IAT rebuild (hepsi harness'e hazır, tek komutla)

## ALTYAPI (v373_diff.py'ye eklenenler — hepsi env-kapılı, geriye uyumlu)
- V373_ZFPF (pushfd bayrak zorlaması), V373_ZFACC (vAdd sonuç-0), V373_VADDLOG/VLLO/VLHI
  (vAdd işlenen günlüğü — kendi pencere env'leri), V373_EIPLOG (EIP-kancalı yazmaç dökümü),
  V373_VALWATCH (değer-izleme), V373_OEPFROM (olaysız OEP avı), V373_IATLOG (IAT yazma
  günlüğü), V373_OUTDIR, canlı-durum sigortası (5M'de bir JSON döküm)

## KOŞU ENVANTERİ (bu tur)
mzf6 (ZFPF), mzf7 (ZFPF+ZFACC), mvadd (vAdd log), mflip96 (saf-veri flip @0x967800),
mseg (segment EIPLOG + vAdd), mepi (epilog CRC EIPLOG), mtsc (TSC=fast diferansiyeli),
+ bold97 derleme/koşuları — toplam ~60 dk saf x86 emülasyonu
