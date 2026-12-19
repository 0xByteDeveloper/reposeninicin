# DURUM RAPORU — V377 (2 Aralık 2026 — 4 emülatör koşusu + 3 arkeolojik veri seti + tam analiz dalgası)

## V377 HEDEFİ (kullanıcı talimatı)
1. Round-trip sorusunun cevabı, 2. BEŞ görevin TAMAMI (kayıt-zinciri devirt,
anahtar-zinciri modellemesi, app-check derinleştirme, MOB ana-init savrulması,
imza-tabanlı çağrı-sitesi eşlemesi), 3. geriye dönük hata taraması, 4. tam-RE kalan %,
5. her yöntemin Yontemler.md'ye işlenmesi + GitHub push.

## ROUND-TRİP SORUSUNUN CEVABI (özet)
**Bizi bağlamaz — çünkü bizim pipeline'da round-trip hiç yok.** Unicorn emülatörü
ORİJİNAL x86 makine kodunu talimat-talimat, birebir çalıştırıyor; hiçbir aşamada
"exe → C++ kaynak → derle → koş" yok (decompiler çıktısı hiçbir koşuya girmez).
"Round-trip yok" eleştirisi DEKOMPILE-tabanlı RE süreçleri için geçerlidir; bizim
süreç EMULASYON-tabanlıdır — okunan kod zaten koşuyor.
Round-trip'in bize katacağı TEK şey: devirt ile yeniden-inşa ettiğimiz VM
fonksiyonlarını C++'a çevirip derleyerek Unicorn izleriyle karşılaştırmak =
**doğrulama oracl'ı**. Opsiyonel değerli (devirt çıktısı güvenilirliği için),
ana zincir için gerekli değil. Karar: devirt çıktıları olgunlaştığında oracle olarak
eklenir (Y73 decoder modeli bunun temeli).

## ÖZET — BU TURDA ÇÖZÜLENLER

### 1) VERDICT TAM OLARAK DOĞRULANDI — saf anahtar testi (Görev 2 çekirdeği)
- Talimat zinciri birebir izlendi: `mov ecx,[esi]` ([0x10615b63] = 0xe4af1223 =
  **STATİK imaj sabiti**) → `xor ecx,ebx(k)` → `sub ecx,0x4b994f98` → `rol ecx,1` →
  `not ecx` → `cmp ecx,0x5c454bb9`.
- Formül: **transform(w,k) = ~rol1((w^k) − 0x4b994f98)**; w statik olduğundan
  **verdict = saf ANAHTAR testi**: k = 0x79d9bb98 olmalı.
- ÇAPRAZ-KANIT: mvfa koşusu (V375, EBX←0x79d9bb98 yaması) verdict'i GEÇMİŞTİ
  (MessageBox yok) — V375'in k_req tahmini bu tur bağımsız yoldan KANITLANDI.

### 2) Δk KESİNLEŞTİ: 0x8a231d78 (14 bit) — zehir kanıtı (Görev 2)
- k_ours (verdict anı) = 0xf3faa6e0; k_design = 0x79d9bb98 → **Δk = 0x8a231d78**.
- İKİ bağımsız yol aynı sonuç (V375 türetmesi + V377 gerçek-w türetmesi).
- **TSC ELENDİ (çapraz-koşu)**: üç koşu (TSC×4.0, ×4.5, ×4.5) aynı k=0xf3faa6e0 ve aynı
  tsc-depo değeri 0xffba7cda üretti → zehir TSC'den değil **ÇATLAK verisinden**
  (deterministik). V375'in "TSC deposu" yorumu düzeltildi (0x1076bc3e sabit değer depoluyor).
- **Zehir doğuş anı**: keylog'da 0xf3faa6e0 ilk kez **#128,066,654**'te (yazar
  0x106abd42, X=0x514218, ESI=0x10615b67 — verdict slotunun hemen üstü). Zehir son
  karıştırma dizisinde (#128,059M-#128,066M, 291-iterasyonlu döngü 0x10b77b24/33)
  birikti. Kontrol-kümesi #123,215,440-#123,222,588'de çekiler TASARIM deltalarıyla
  (+2604/+4/+8/−2070) geçti → k o anda hâlâ doğruydu; zehir (#123,222M, #128,066M)
  penceresinde girdi.
- Kalan açık: ilk zehirli girdinin hangi çatlak-veri kaynağı olduğu (V378-1).

### 3) HASH2 TAM ÇÖZÜLDÜ — formül kesin, bölge DİNAMİK VM çalışma-alanı (Görev 2)
- Bölge: **0x10719ff1 + 0x675 (1653 bayt)** — setup kaydından (EAX=len, ECX=ptr).
- SBOX @0x10572628 = CRC-tablosu ^ **K=0x6426319e**; formül gözlemlerden çözüldü:
  **s' = (s>>8) ^ T[(bayt^s)&0xFF] ^ K, init=0** → simülasyon raw=0xd7c7e520 =
  v377b'nin gözlenen finali BİREBİR.
- **ÇAPRAZ-KOŞU DÜZELTMESİ**: hash2 raw koşular arası DEĞİŞİYOR (mkey11=0x08a768e0,
  mkey12=0x48adbcc6, v377b=0xd7c7e520) → bölge STATİK KOD DEĞİL — **runtime yazılan VM
  çalışma-alanı** (kontrol tablolarının 0x1071a6xx hemen altı). hash2 = VM-durum sağlaması;
  simülasyon v377b anlık içeriğini (UNPACKED imaj = o koşunun dump'ı) birebir üretti.
- hash2 sonucu (0x28381adf) verdict'e GİRMİYOR (verdict w'si statik) — OK-yolu girdisi.

### 4) SING APP-CHECK TAM ÇÖZÜLDÜ — yazarın 2. katmanı (Görev 3)
- Pivot 0x1022c354 (v377c, 12.073 EIPS kaydı): hash gövdesi 0x1042f146,
  **bölge 0x1036b5e0..0x1036c590 (4.017 bayt, tam sıralı)**, SBOX @0x1048c704 =
  CRC ^ **K=0x71847985** (uygulamanın kendi anahtarı — VMP K'sinden farklı!),
  **init=0**, formül s'=(s>>8)^T[(b^s)&0xFF]^K.
- Bizim final: **0x1ab8c464** (simülasyon birebir; loop-sonrası ilk cmp'de EDX'de görüldü).
- **BEKLENEN DEĞER MEKANİZMASI**: döngü İÇİNDE her iterasyonda `cmp edx,0x6a8864dd`
  — mid-stream SENTİNEL; tasarım akışı bu değere uğramak zorunda; bizim akış 0 kez
  eşleşti → EAX=0 = FAIL. Sonuç: **çatlak .UzA0 içeriğinde (0x1036b5e0+4.017 bayt)** —
  VMP verdict'inden BAĞIMSIZ ikinci yakalama katmanı.

### 5) MOB ANA-İNİT SAVRULMASI TAM ÇÖZÜLDÜ (Görev 4)
- v377d (iz #132.1M+, 2.7M satır): yürüyüş zaten #132.1M'de sürüyordu; kdf_reads
  (doğru konumlandırılmış pencere) son sağlıklı okumaları verdi: 0x1017534a'dan
  **"…ntime Error!\n\nProgram: \0"** — MSVC CRT runtime-error mesajı!
- **Mekanizma**: soğuk-çağrılan ana-init'te initializer başarısız → CRT hata yolu →
  mesajı göstermek için SANALLAŞTIRILMIŞ import (çözülmemiş VM slotu) → çöp adres →
  +2'lik yürüyüş (bölge: .text-sonu sıfır dolgusu → .rdata).
- **Eksik durum = verdict-sonrası init dizisinin TAMAMI** (import çözümü + global
  bayraklar) — tek bir loader global'i değil. OK-yol bağımlılık haritası çıktı.

### 6) İMZA-TABANLI ÇAĞRI-SİTESİ EŞLEMESİ (Görev 5)
- 282 `call [0x1010b334]` sitesinin GERÇEK deseni: `mov edi,[ecx+4]; mov eax,[edi];
  mov esi,[eax+N]; mov ecx,esi; call [CFG]; mov ecx,edi; call esi` = **C++ sanal metod
  dispatch (vtable)** — Y61 düzeltmesi pekiştirildi; hedefler statik kod değil vtable slotu.
- Çalışma-anı API KOMBO imzaları: **GetProcessWindowStation + GetUserObjectInformationW**
  (#128,029M / #128,042M) = anti-sandbox masaüstü-kontrolü; **LoadLibraryA → MessageBoxW →
  FreeLibrary** (#128,098M/128,142M/128,145M) = FAIL-yolu üçlüsü.
- İmza-matching çerçevesi kuruldu: kombo-sıralı API çağrıları = davranışsal parmak izi.

### 7) KAYIT-ZİNCİRİ DEVIRT DURUMU (Görev 1)
- VIP decoder serimi çözüldü (Y73): `xor ebx,edx; add edi,edx; jmp` — decode edilen
  dword hem anahtara karışır hem VIP'ı ilerletir (bağlı-liste akışı); 1.346 mutasyon
  kopyası; A-sınıfı deltalar (≤60, 4-katı) = VIP atlama adımları.
- **KRİTİK KANIT (Y85)**: doğal akışta 521 isimden sadece ~9 API çağrıldı —
  **fonksiyon-adı çözümlemesi OK-yolunda çalışıyor** (soğuk koşularda gözlemez).
  İsim→slot sıralaması runtime izinden ÇIKMAZ → statik VIP devirt (Y73 modeliyle)
  veya OK-yolunun cerrahi açılması (k-yaması + akümülatör-yaması birlikte) gerekir.

## GERİYE DÖNÜK HATA TARAMASI (turlar arası — açık liste)
1. **LZMA "%0 statik" yanlış raporu (V372-öncesi)**: LZMA bölümleri %100 statik
   çözülebilir; sonraki turlarda düzeltildi ama eski raporda yanlış kalmıştı.
2. **Y61 "thunk tablosu" hatası (V376-öncesi)**: 0x1010b334 import-thunk sanıldı —
   CFG-guuard çıktı; bu tur vtable-dispatch olduğu da pekiştirildi (Y81).
3. **ZFPF/ZFACC bypass'ın yanlış umudu (V374)**: mesaj kayboldu ama OK-yolu
   deterministik çöktü — hash akümülatörü VERİ olarak kullanılıyor; bypass tek
   başına yetmez (doğru teşhis V375'te geldi).
4. **w varsayım hatası (bu tur, erken aşama)**: hash2 finalini (0x28381adf) verdict
   girdisi sandım → transform modeli tutmadı; GERÇEK w=[esi]=0xe4af1223 (statik)
   bulunca model birebir tuttu. Ders: girdiyi varsayma, kaynaktan oku.
5. **"512 E ↔ 197 segment eşleşmez" yorumu (V376)**: bunu "segment hash'leri anahtara
   karışıyor" olarak yorumlamıştık — kısmen doğru ama E-tablosu değerleri F1-dönüşümlü
   ANAHTAR çapaları; segment-hash'lerle doğrudan eşleşmemeleri tasarım gereği.
6. **olay_okuma kapsam hatası (bu tur)**: imaj okumalarını yığın-okuma günlüğünde
   aradım (0 sonuç) — kdf_reads penceresi doğru kaynaktı.
7. **Arka plan koşu kayıpları (bu tur, 2 koşu)**: sandbox araç-çağrıları arası süreç
   öldürüyor; setsid+nohup yetersiz → foreground+timeout disiplini (Y83).
8. **mpiv2 okuma-kap kör bölgesi (V376)**: 200k kayıt sınırı #132,095,864'te doldu —
   savrulma bölgesi izlenemedi; v377d hedefli pencereyle çözüldü (Y79).
9. **Bütçe env davranışı (bu tur)**: V372_BUDGET talimat değil blok sınırında
   denetleniyor (v377a 123.4M bütçeyle #125.5M'e koştu) — pencere planlarken hesaba kat.
10. **V375 k_req "tahmin"inin statüsü**: o zaman kanıtsız türetmeydi; bu tur
    kanıtlandı (Y76) — ara raporlarda "kanıtlanmış" gibi yazılmamış olması doğruydu,
    şimdi yükseltildi.
11. **"TSC deposu" yorumu (V375, bu tur düzeltildi)**: 0x1076bc3e'ye yazılan
    0xffba7cda TSC sanıldı — üç koşuda TSC çarpanı farklıyken değer AYNI çıktı →
    sabit/hesaplanmış değer; TSC anahtar zehirlenmesinde rol oynamıyor.
12. **hash2 bölgesi "statik/intakt" varsayımı (bu tur, erken aşama)**: simülasyon
    v377b ile tutunca bölgeyi statik sandım — çapraz-koşu raw farkları bölgenin
    runtime yazılan VM çalışma-alanı olduğunu gösterdi (formül doğru kaldı, bölge
    karakteri düzeltildi).

## FAZ TABLOSU (V377 sonu)
| Katman | Singularity | Mobware |
|---|---|---|
| PE teşhisi + LZMA/PACK (statik) | %100 | %100 |
| Ortam + 6 HG kapısı | %100 | %100 |
| Bütünlük mimarisi (CRC/segment/E/X/verdict) | %97 | **%100** (verdict formülü kanıtlandı, hash2 çözüldü) |
| Bütünlük GEÇİŞİ (bu kopyada) | imkânsız-crack + app-check FAIL (çatlak .UzA0'da) | imkânsız-crack (Δk=0x8a231d78 KANITLI) |
| Statik imaj + VM giriş listesi | %90 | %90 |
| Handler taksonomisi | %80 | %80 |
| OEP | %100 — 0x1005F070 | %100 — 0x10009EB0 |
| Uygulama profili (istihbarat) | **%93** (+app-check çözüldü, K=0x71847985, sentinel) | **%91** (+anti-sandbox kombo, CRT-yol) |
| Uygulama import mekânizması | %90 | **%92** (+OK-yolu kanıtı Y85; slot sıralaması açık) |
| **Anahtar-zinciri tam modeli** | — | **%70** (Δk kesin, doğuş anı kesin; ilk zehirli segment-hash kaynağı açık) |
| **VIP statik devirt** | %35 | %35 (decoder modeli + VIP bağlı-liste yapısı; tam yürüyüş yok) |
| Runtime deşifre + IAT rebuild | statik yol %75 (manifest+envanter; isim→slot açık) | aynı |

## TAM RE KALAN YÜZDE (genel hesap)
- **Anlayış/RE-intelligence düzeyi: ~%91** (bütün koruma katmanlarının algoritmaları
  çözülmüş; kalan: ilk zehirli segment-hash kaynağı + isim→slot sıralaması).
- **Tam yeniden-inşa (çalışan unpacked DLL üretimi): ~%72-75**. Eksikler:
  (1) OK-yolunun cerrahi açılması — k-yaması verdict'i geçiriyor AMA akümülatör-
  yaması da gerekli (zehirli k OK-yolunda veri olarak kullanılıyor); (2) isim→slot
  sıralaması (statik VIP devirt veya sıcak-OK-yolu izi); (3) IAT rebuild üretimi;
  (4) SING .UzA0 çatlağının içerik analizi (hangi baytlar değişmiş — orijinal
  karşılaştırması olmadan sınırlı).
- **Bu kopyada birebir çalışma (crack-geri-alma): kanıtlanmış imkânsız** — tasarım
  anahtarına dönmenin tek yolu çatlak baytların orijinalini bulmak (elredda yok).

## KOŞU ENVANTERİ (bu tur — 4 koşu, ~32 dk saf x86 + arkeoloji)
v377a (kontrol kümesi derin iz: tamiz #123.21M+ 2.3M satır, 102 EIPS, 8.472 keylog),
v377b (verdict fazı: 2.220 EIPS, 162.848 keylog, 9.105 kdf_reads, 1.800 cmp —
MessageBoxW doğal FAIL), v377c (SING app-check pivot: 12.073 EIPS, 18.707 cmp),
v377d (MOB ana-init kuyruğu: tamiz 2.7M satır, 49 kdf_reads [kritik string]).
Arkeoloji: mtam6_eips_log (18 EIP tam pencere), mpiv2 ring/okuma, spiv1 kdf_reads.

## ALTYAPI (v373_diff.py mevcut kancalarıyla — yeni kod YOK, sadece pencere kullanımı)
- V373_TRACE_FROM + V373_EIPS + V373_KEYLOG + V373_CMPLO/HI + V376_KLO/KHI + PIVOT
  kombinasyonları V377 koşu betiklerinde belgelendi (scripts/v377_kosu_[abcd].sh).
- Yeni analiz betikleri (14 adet): v377_kzincir_sinif/mix/yigin[2], v377_decoder_iz,
  v377_kontrol_passfail/zaman, v377_fetch_tablo, v377_verdict_ters/analiz,
  v377_hash2_cozum, v377_passfail_harita, v377_sing_appcheck/hash_tam/final,
  v377_mob_savrulma, v377_savrulma_tam, v377_imza_esleme.

## SIRADAKİ ADIMLAR (V378)
1. **İlk zehirli segment-hash kaynağı**: #128,059M-#128,066M karıştırma dizisinin
   girdi kaynaklarını ayıkla (291-döngünün okuduğu 0x10780a9c-0x10b82941 bölgesi
   runtime-yazılmış mı? hangi hash'ler orada?) → çatlak segment KÜMESİ.
2. **OK-yolu cerrahi açılışı**: k-yaması (verdict) + akümülatör-yaması (stack slot)
   birlikte → OK-yolunda ilk kez yürü; import çözümlemesini İZLE (isim→slot = Görev 1
   tamamlanır!) → IAT rebuild verisi doğal olarak toplanır.
3. SING .UzA0 0x1036b5e0+4.017 bayt içerik analizi (çatlak karakteri — kod mu veri mi).
4. VIP statik devirt prototipi (Y73 modeliyle tek zincir yürüyüşü — decoder doğrulama).
