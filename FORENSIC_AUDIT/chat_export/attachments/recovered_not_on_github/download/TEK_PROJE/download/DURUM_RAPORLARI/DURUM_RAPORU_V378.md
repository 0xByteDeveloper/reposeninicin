# DURUM RAPORU — V378 (2 Aralık 2026 — 3 emülatör koşusu + 12 offline analiz + mimari kapanışlar)

## V378 HEDEFİ (kullanıcı talimatı — V377 kapanış planı)
1. İlk zehirli segment-hash kaynağını ayıkla → çatlak segment KÜMESİ.
2. OK-yolunun cerrahi açılışı: k-yaması + akümülatör-yaması birlikte → import
   çözümlemesini izle → IAT rebuild verisi.
3. SING .UzA0 0x1036b5e0+4017 bayt içerik analizi (kod mu veri mi).
4. VIP statik devirt prototipi (Y73 modeliyle tek zincir yürüyüşü).

## ÖZET — BU TURDA ÇÖZÜLENLER (dört görevin TAMAMI + iki büyük ek kapanış)

### 1) GÖREV 1 ÇÖZÜLDÜ — zehir kaynağı = walk akışının kendisi (çatlak lokalize!)
- **Anahtar formülü tamamen çözüldü**: `mov ebx, esi` @0x10bb2276 (#128,056,235)
  ile EBX ← 0x10615fe0 (akış-tepe işaretçisi) RESET edilir; ardından ~297 saf-XOR
  güncellemesi akış dwordlerini karıştırır: **k@verdict = 0x10615fe0 ^ Σ(mutate(D_i))**
  — keylog üzerinden simüle edildi, birebir 0xf3faa6e0 üretti.
- **Walk-öncesi tüm anahtar geçmişi önemsiz** (reset atar) → zehir walk'ın içindedir:
  **0x10615b63-0x10615fe0 (~1.2KB statik .retard1 anahtar-malzeme akışı)**.
- **Kör pencere kanıtı (v378a, 167.423 imaj okuması)**: 167.419'u statik (runtime ==
  imaj); dinamik yalnız 3 IAT-fetch (bizim shim adreslerimiz) + 1 kendi MEMPATCH
  artefaktım. Anahtar zincirine ÇEVRESEL girdi YOK — API sonuçları anahtara girmiyor.
- **PE-eşleme düzeltmesi**: UNPACKED.dll bölümlü PE'dir; naif rva-base okuma bu turun
  başında 300 okumayı yanlışlıkla "runtime-yazılmış" gösterdi — SBOX orak kanıtıyla
  (256/256) eşleme düzeltildi; w=0xe4af1223'ün statikliği bağımsız doğrulandı.
- **ÇATLAK KARAKTERİ**: segment-hash kontrolleri GEÇTİ (segmentler sağlam!) →
  dosyadaki değişiklik VM bytecode katmanında (anahtar-malzeme akışında) —
  segmentlere değil akışa yerleştirilmiş. Δk=0x8a231d78 bu akış baytlarının
  tasarımdan farkının birikimidir.

### 2) GÖREV 2 ÇÖZÜLDÜ — verdict DOĞAL GEÇTİ + OK-yolunun DLL-dışı el-sıkışması
- **Flip-diferansiyeli (v378a)**: [0x10615f1e]^=0x01 → anahtar 0x2660c008→0x6660c008
  (bit-0→bit-30 mutasyon boru hattı) VE 23 talimatta çöküş → walk dword'ları çift
  görevli: mutate(D) hem anahtara XOR'lanır hem VIP'i ilerletir; **dispatch delta'sı
  anahtardan bağımsız (statik akıştan)**. VFORCE'un çöküş nedeni çözüldü: son-andaki
  EBX zorlaması dispatch tutarlılığını bozuyordu.
- **DOĞAL DÜZELTME (v378b)**: walk bitince (hash2'de EBX sabit; pencerede EBX'i
  dokunan tek talimat verdict xor'u — güvenlik kanıtı) **EBX ^= Δk @#128,066,700**
  → k@verdict = 0x79d9bb98 → **verdict YAMASIZ FORMÜLLE GEÇTİ** (ECX=0x5c454bb9
  @cmp, MessageBox YOK, FAIL yolu hiç alınmadı).
- **EL-SIKIŞMA KANITI**: post-verdict dispatch = EBP(0x10bca97f) + delta_pass
  (0xf36f0eea) = **0x042bb869 → FETCH-UNMAPPED** = öngörülen hedef birebir.
  0x042bb869 = 0x400000 + 0x2bb869 → **gerçek süreçte HOST/ENJEKTÖR EXE bölgesi**:
  DLL init'ini verdict'te bitirir ve kontrolü harici yükleyiciye devreder.
- **HÜKÜM**: OK-yolu DLL içinde devam ETMİYOR — DLL-tek-başına emülasyonun yapısal
  tavanı kanıtlandı. "Akümülatör-yaması" sorusu ortadan kalkdı: yama tek yazmaçla
  (EBX) ve tek noktada yeterli; kalan engel yapısal (host kodu bizde yok).

### 3) GÖREV 3 ÇÖZÜLDÜ — SING .UzA0 bölgesi = mutasyonlu x86 VM handler KODU
- 0x1036b5e0+4017 bayt: entropi 7.60 (bölüm ort. 7.61), x86-opcode eğilimli bayt
  dağılımı (0x66×99, 0xe9×92, 0xff×85), %9.7 fragman-geçerli disassembly,
  imaj-adresi dword %0.4, anlamlı dize yok.
- **HÜKÜM**: mutasyona-uğramış VM handler kod akışı. App-check = VM kodunun
  **öz-bütünlük hash'i** (keyed-CRC K=0x71847985, sentinel 0x6a8864dd) —
  segment-hash'ten bağımsız ikinci katman. SING'in çatlağı handler kodunda →
  her iki bütünlük katmanının davranışı (VMP-geçer ama app-check kalır) tam açıklanır.

### 4) GÖREV 4 ÇÖZÜLDÜ — statik devirt modeli ÖLÇÜM haline geldi
- Model: **delta = mutate(D)** (site-özel boru hattı; örnek site 0x105af17e:
  rol 1 → add 0x24fe7638 → ror 3); **EBP = şifreli-VIP** (0xf4ad1e5e — imaj dışı
  ham değer; delta eklenince gerçek handler adresi doğar).
- **ÜÇ KANALLI DOĞRULAMA**: (a) statik hesaplanan hedef 0x10bc3f64 == v377b
  ring gözlemi BİREBİR; (b) flip'in model etkisi (0x40000000) == gözlenen EBX/EBP
  farkı; (c) simüle zincir (reset^Σ) == k@verdict. Y73 artık tahmin değil ölçüm.
- Tam devirt için kalan: 1.346 mutasyon kopyasının site-site boru-hattı tablosu +
  akış bağlı-liste yürüyüşü (V379 işi — yöntem hazır).

### 5) EK KAPANIŞ — isim→slot sorusu: TEMBEL ÇÖZÜLME modeli kanıtlandı (v378c)
- Yeni orak kancaları: MODREAD (sahte-modül okumaları) + SHIMLOG (stub-değerli
  yazmalar). 128M talimatlık TAM koşuda yalnız **3 ihracat-yürüyüşü**:
  ntdll@#151k, kernel32!IsWow64Process@#216k, user32!MessageBoxW@#128.12M —
  ikili-arama deseni harf-harf görüldü (MZ→e_lfanew→export-dir→isim-dizisi→
  isim baytları→fonksiyon dizisi).
- **HÜKÜM: kalıcı isim→slot tablosu YOK** — çözümleme çağrı-başına tembel
  (işaretçi yığındaki geçici slotta tutulur). 521-isim manifestosu OK-yolunda
  (enjektör bağlamında) talep-üzerine çözümlenecekti. Y85'in "OK-yolunda toplu
  çözümleme" yorumu kesin şekillendi: toplu faz YOK, tembel var.
- **IAT rebuild stratejisi netleşti**: statik devirt (Y93 modeli) + çağrı-yeri
  semantiği + 521-isim envanteri (V376) — dinamik gözlem yolu kapalı (yapısal).

### 6) EK DÜZELTME — bellek-modeli muhasebesi (Y87 düzeltmesi)
- Harness kurulumda (kancalardan ÖNCE) UNPACKED bölümlerini yükler + PE-IAT'ı
  shim'lerle doldurur → emülasyonda imaj ASLA yazılmaz (tüm doğal koşularda
  sayfa_yazma boş; istisna: v377d CRT-hata yolu 0x1017c000'de 288 yazma).
- V377'nin "hash2 bölgesi runtime-yazılan çalışma-alanı" (Y87) sonucu çürütüldü:
  imaj yazılamıyorsa koşular-arası hash2 raw farkı girdi-işaretçisi/tohumdan
  gelmek zorunda — bölge-statikliği V379'da yeniden test edilmeli.

## ALTYAPI (v373_diff.py'ye eklenen 4 kanca — hepsi tek-ortam-değişkenli)
- **V373_MEMPATCH**=0xADDR:0xVAL@INSN — talimat N'de bellek baytına XOR (v378a'da kullanıldı).
- **V373_REGPATCH**=REG:0xVAL@INSN — talimat N'de yazmaca XOR (v378b'nin Δk düzeltmesi).
- **V373_MODREAD**=1 — 0x75000000-0x7A000000 modül bölgesi okuma günlüğü (cap 150k).
- **V373_SHIMLOG**=1 — değeri stub-adresi olan yazma günlüğü (cap 30k, ters stub haritası).
- Analiz betikleri (12 adet): v378_gorev1_dongu/yigin/slot/esleme/gercek/korpencere/
  hashkaynak/dinamik/apigirdi/yigintuketim, v378_gorev2_hazirlik, v378_gorev3_sing_uza0,
  v378_gorev4_devirt, v378_iat_hasat, v378_isimfaz_cozumleme + koşu betikleri a/b/c.

## KOŞU ENVANTERİ (bu tur — 3 koşu, ~24 dk saf x86)
- **v378a** (MEMPATCH anahtar-saptırma + kör-pencere KDF): #128,058,031'de flip-
  çöküşü; 167.423 kdf + 159.939 keylog → zehir-girdi haritası + dispatch-statikliği.
- **v378b** (REGPATCH Δk doğal-düzeltme): #128,096,464'te el-sıkışma çöküşü
  (0x042bb869); verdict doğal geçti; 579 keylog + EIPS kanıtları.
- **v378c** (MODREAD+SHIMLOG tam koşu): #128,178,817 doğal MessageBox; 106 modül
  okuması (3 yürüyüş) + 40 stub-yazma → tembel-import kanıtı.

## FAZ TABLOSU (V378 sonu)
| Katman | Singularity | Mobware |
|---|---|---|
| PE teşhisi + LZMA/PACK (statik) | %100 | %100 |
| Ortam + 6 HG kapısı | %100 | %100 |
| Bütünlük mimarisi | %98 (+app-check bölge karakteri çözüldü) | **%100** (+anahtar formülü: reset+XOR zincir; Δk kökeni: walk akışı) |
| Bütünlük GEÇİŞİ (bu kopyada) | imkânsız-crack + app-check FAIL (çatlak handler kodunda) | **DOĞAL GEÇİŞ KANITLANDI** (Δk REGPATCH ile) — OK el-sıkışması host'a |
| Statik imaj + VM giriş listesi | %90 | %90 |
| Handler taksonomisi | %80 | %82 (+çift-görevli dword modeli, mutasyon boru hatları) |
| OEP | %100 — 0x1005F070 | %100 — 0x10009EB0 |
| Uygulama profili (istihbarat) | %94 | %93 (+tembel-import, anti-sandbox, CRT-yol) |
| Uygulama import mekânizması | **%95** (tembel model KANIT; rebuild = statik devirt) | **%95** (aynı) |
| Anahtar-zinciri tam modeli | — | **%100** (formül+reset+zehir kökeni+doğal geçiş) |
| VIP statik devirt | %45 (model ÖLÇÜM-doğrulandı; site tablosu kaldı) | %45 (aynı) |
| Runtime deşifre + IAT rebuild | statik yol %80 (manifest+envanter+model; yürüyüş kaldı) | aynı |

## TAM RE KALAN YÜZDE (genel hesap — V378 revizyonu)
- **Anlayış/RE-intelligence düzeyi: ~%94** (anahtar formülü, OK-yolu mimarisi,
  tembel-import modeli, çatlak lokalizasyonu çözüldü; kalan: site-site mutasyon
  tablosu + host/enjektör bağlamı).
- **Tam yeniden-inşa (çalışan unpacked DLL): ~%78-80**. Bu tur +3-5 puan: doğal
  verdict geçişi kanıtlandı (tek yazmaç yaması!), IAT rebuild yolu netleşti (statik
  devirt + 521-envanter), OK-yolu tavanı ölçüldü. Eksikler: (1) 1.346 sitenin
  mutasyon tablosu (tam devirt); (2) çözümleme çağrı-yerlerinin statik çıkarımı;
  (3) host/enjektör bağlamı olmadan OK-yolunun son adımı (yapısal — enjektör EXE
  bizde yok; unpacked DLL'in kendi başına çalışması için el-sıkışma yerine standart
  dönüş üretmek gerekiyor).
- **Bu kopyada birebir çalışma (crack-geri-alma): imkânsız (değişmedi)** — tasarım
  akış baytlarına dönüş yine yok; AMA verdict artık TEK YAZMAÇ YAMASIYLA geçiyor.

## SIRADAKİ ADIMLAR (V379)
1. **Site-site mutasyon tablosu**: 1.346 walk-yazar sitesinin boru-hattı çıkarmaımı
   (rol/add/ror/bswap dizileri) → tam statik devirt motoru (Y93 modeli üzerine).
2. **Çözümleme çağrı-yerlerinin statik haritası**: 521-isim envanteri + MODREAD
   deseni (ikili-arama siteleri) → hangi isim hangi çağrı-yerinde → IAT rebuild
   üretimi (standart import tablosuna dönüştürme).
3. **hash2 bölge-statikliği yeniden test** (Y96 düzeltmesi): koşular-arası raw
   farkının kaynağı — girdi işaretçisi mi tohum mu (hedefli pencere koşusu).
4. **Enjektör-el-sıkışma simülasyonu** (opsiyonel): 0x042bb869'a sayfa eşleyip
   yönlendirme koşusu — DLL'in ihracatlarını çağıran mini-host; tembel çözümlemeyi
   tetikleyip kalan ~516 ismin çözümlenmesini canlı izleme fırsatı.
5. SING tarafı: app-check sentinel dizisinin (0x6a8864dd) hangi ara-durumda
   doğacağı — hash döngüsünün tasarım akış simülasyonu (çatlak bayt haritası).
