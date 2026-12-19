# TotalGuided.md — MOBWARE ÇÖZÜMÜ: SIFIRDAN V394'E KRONOLOJİK TOPLAM REHBER

**Tarih:** 4 Aralık 2026 · **Kapsam:** `metin2-mobware-v3.dll` (MOB) %100 çözüm sürecinin
tamamı + SING (Singularity_final.dll) bölümüne geçiş (V394 başlangıcı).
**Amaç:** Bu süreci yaşarken atılan HER adımı — keşif aşamaları, vakit kayıpları,
gereksiz görünen ama zorunlu olan testler dahil — kronolojik olarak kaydetmek.
**Okuma kuralı:** Bu belge "nasıl geldik" hikâyesidir. Nokta-atışı formüller için
`Algo.md`'ye bakın. İkisi birlikte okunur: Algo = harita, TotalGuided = yolculuk günlüğü.

**Önemli not (kullanıcının kendi cümlesi):** "vakit kaybetmek gerekiyor, keşif aşaması
gerekiyor ve gereksiz diyeceğimiz testler her zaman gerekiyor çünkü onlar olmasa sonraki
basamağa basamazdık." Bu belgedeki her 'başarısız' tur, bir sonraki turun zorunlu
ön-koşuludur. Hiçbiri silinmedi, hepsi ders olarak kataloğa işlendi (Yontemler.md Y1-Y175).

---

## FAZ 0 — ORTAM VE HEDEF TANIMI (başlangıç koşulları)

**Ortam:** Linux sandbox (root yok, Windows process YOK, seccomp kısıtlı).
Çalıştırılabilir tek RE ortamı: **Unicorn x86/x64 emülasyonu + saf-Python analiz**.
32-bit PE bu sandbox'ta koşmaz (WOW64 yok) → Windows davranışı EMÜLE edilmek zorunda.

**Hedef ikililer:**
- `metin2-mobware-v3.dll` — 32-bit, VMProtect 3.9.4 korumalı (Metin2 hile DLL'i, "MOB")
- `Singularity_final.dll` — 32-bit, aynı koruma ailesi ("SING")
- Kullanıcının derlediği referans varyantlar (`test641.*.vmp.exe`: Mutation /
  Virtualization / ULTRA / complexity 1-100 / debugger) — BİLİNEN kontrol grubu
- VMProtect 3.5.1 tam kaynağı (universalAllver.rar içinden kurtarıldı) — formatların
  KAYNAKTAN okunmasını sağlayan en değerli varlık

**Başlangıçta bilinen:** hiçbir şey — yalnızca "bu DLL'ler VMP ile korulu" teşhisi.

---

## FAZ 1 — VMProtect'ın KENDİSİNİN ÇÖZÜLMESİ (V301-V346, 23-29 Kasım 2026)

MOB'a dokunmadan ÖNCE koruma motorunun kendisi çözüldü. Bu faz olmadan FAZ 2+
imkânsızdı: formatlar tahminle değil kaynak-okumayla çözüldü.

### V301-V311 — Sürüm envanteri ve UI madenciliği
- VMProtect GUI'lerinin (kendisi de self-protected + Qt-statik) canlı RAM analizi:
  vtable → metaObject() thunk → QMetaObject zinciri + `/proc/PID/mem` UTF-8/16 tarama.
- 11 sürümün menü/özellik envanteri çıkarıldı (Y1).
- **Ders:** tespit kodu negatif sonuç veriyorsa ARACI yamala, hedefi suçlama.

### V308-V309 — 15+ varyasyon matrisi
- Test_64.exe, 15+ koruma kombinasyonunda derlendi; 11 sürümde 140/165 ölçüm (Y2).
- fn-virt=2.539.008 B, fn-mutation=14.848 B — koruma sınıfının bölüm boyutu imzası.

### V312-V316 — Kaynak kurtarma + formatların kaynaktan okunması
- 3.5.1 tam kaynağı (1.338 dosya) arşivden çıkarıldı; `packer.cc/loader.cc/intel.cc/
  crypto.cc` satır satır okundu (Y4). LZMA props formatı, PACKER_INFO yapısı,
  EncryptString algoritması, determinizm hatası, cpEncryptBytecode lisans kapısı —
  hepsi bu okumadan geldi.
- 3.5.1 ↔ 3.9.4 özellik farkı: en.lng anahtar-diff + Qt Help .qch madenciliği (Y5).
- MyRepo kaza: `git add -A && push --force` 83 commit silmiş → reflog forensics ile
  TAMAMI kurtarıldı (Y6 — askeri kurallar kataloğa girdi).
- Yeni komut (BMI2/AVX2) sanallaştırma ölçümü; **V313 yanlış kanıt geri çekmesi**:
  test şablonu komutu fonksiyon dışında bırakıyordu → 185/185 "tamam" yanlıştı (Y7).
  **Ders: testin kendisi test edilmeden ölçüm yok.**

### V320-V323 — Unicorn kaldırıcı zinciri + doğru VM girişi
- Emülatör kurulum reçetesi: dönüş adresi YIĞINA yazılır, TÜM GP yazmaçlarına geçerli
  işaretçi, düşük bellek önceden eşlenir (Y9).
- Sahte-Windows çevre (TEB/PEB/Ldr/KUSER gerçek değerlerle) → PEB-tabanlı anti-debug
  YOK kanıtı (Y10).
- **İki yanlış VM girişi dersi (Y11):** gövde-içi kripto köprüsü = anti-emülasyon tuzağı;
  56.870 adım "anlamlı" döngü SAHTE yoldaydı. KRİTER: **0 bellek olayı = aldatmaca
  akış; ≥olay = doğru yol.**
- Doğal oracle doğrulaması: emülatör koşusu ↔ wine'daki orijinalin olay dizisi
  birebir (111.170 adım, 51 dispatch, 12/12 olay — Y12).

### V324-V327 — Mutasyon devirt + komut semantiği
- **Y13 mutasyon statik devirt:** VMP mutasyonu orijinal baytları TAŞIMAZ, arasına junk
  gömer → her-hiza çözümleme + opkod+ÇÖZÜLMÜŞ-hedef imzası + derleyici eşdeğerleri →
  42/42 talimat birebir. Junk sınıflaması: ölü-yazmaç / ölü-bayrak / akış-jmp.
- **Y14:** 941/941 komut 42-tip semantiğe etiketlendi (4 varyant C++↔Python birebir).
- **Y15 süperoperatör füzyonu keşfi:** aynı fonksiyon 4 farklı komut sayısına derleniyor
  (51/8/859/23) — complexity = işleyici-birleştirme olasılığı; ultra'da ~49× katman.

### V328-V334 — Statik ALL unpack (serinin taçı)
- LZMA formatı kaynaktan: props `5D 00 00 00 01` AYRI 5 bayt; akış BAŞLIKSIZ ve
  boyutsuz (end-marker'lı) → S1-S4 imza taramalarının neden boş çıktığı anlaşıldı (Y16).
- **Y17 known-plaintext import kırma:** `enc[i] = pt[i] ^ uint8(rotl32(key,i)+i)`;
  bilinen DLL adının 4 dilimi key'i tek geçişte verir (3.9.4: 5.617 string, 13 DLL —
  sbiedll Sandboxie tespiti, sice.sys SoftICE ailesi, wine_get_version tespiti).
- Y18 OEP: EP taşınır ama OEP baytları silinmez → 32/32 birebir doğrulama.
- **Y21 pivot dersi:** ALL'u emülatörde açmak 3 kez denendi (43+64 dk, RIP 1,3GB
  yürüdü, .text'e yazma 0) → "RIP ilerliyor" başarı DEĞİL; 3 başarısızlık = yaklaşım
  değiştir → **Y22 5-adımlı statik unpack:** RSZ=0 bölüm desenini bul → props imzası →
  PACKER_INFO (0xFACE0100) → LZMA FORMAT_RAW → import+OEP. SIFIR bilinmeyen fark.

### V335-V346 — Kapalı döngü + motor 3.9.4'e yükseltme
- Y25 kapalı döngü: yamalı motorun ürettiği pack'li dosyayı kendi unpacker'ımız çözdü
  (üretim ve çözüm iki uçta da kontrolümüzde).
- Y27 Windows PE çapraz derleme (root'suz MinGW + Qt 5.15 statik) → kontrol edilebilir
  referans üretimi.
- Y28-Y29: ORJ 3.9.4 ile %100 boyut/parite: vm_count Instances=1 düzeltmesi, cryptor
  tip eksikleri (or/adc/sbb), junk profili (%47 kısa 2-bayt ALU), runtime segment
  gömme → MovePlayer ULTRA 2.531.840 B = ORJ ile TAM AYNI.
- **Bu fazın çıktıları (MOB'da kullanılacak aletler):** TersineCevirici (teşhis+unpack),
  GOD_SSS_TIER yamalı motor (referans üretimi), Unicorn kaldırıcı şablonu, mutasyon
  devirt imza yöntemi, LZMA/PACKER_INFO/import/OEP reçeteleri.

---

## FAZ 2 — MOB DLL'İN AÇILMASI (V365-V369, 30 Kasım-1 Aralık 2026)

### V365 — 32-bit statik unpack
- FAZ 1'in 5-adım reçetesi 32-bit MOB'ya uygulandı: `.text/.rdata/.data` RSZ=0,
  paket `.UzA2` (entropi 7.85), PACKER_INFO 32 giriş → statik unpack
  (`metin2-mobware-v3.UNPACKED.dll`, OEP 0x10009EB0) + rebuild üretim-doğrulaması (Y29-Y31).
- Aynı akşam SING de açıldı (OEP 0x1005F070; TLS-VA tuzağı + thread-spawner tırmanışı — Y63).

### V366 — VM census + blob teşhisi
- Sanallaştırılmış fonksiyon sayımı (Y32); şifreli blob tanıma: histogram + lag-özilinti
  + float64 tuzağı (Y33). `.retard1` (7MB) = şifreli VM akış bölgesi teşhis edildi.

### V367 — Unicorn 32-bit Win32 ortamı (k-zinciri)
- **Y34-Y35:** 32-bit k-zinciri emülasyonu kuruldu; **VM giriş protokolü çözüldü:
  VIP = RETADDR+1** (dispatch dönüş adresi = sonraki baytkod işaretçisi), bytecode
  `.text` içinde değil VM bölgesinde.
- Y36 loader davranış haritası; sahte-modül altyapısı (gerçek export tablolarıyla).

### V369 — Kapı savaşı + gerçek-dünya bellek modeli
- **Y37:** WTSSendMessageW = 3.9.4 bütünlük kapısı kanalı; nokta-atış şablonu.
- Y38-Y39: bayrak-TERS-flip tuzakları; açık→yaz→kapa muhasebesi (hangi API hangi
  bölgeye dokunuyor). 6 host-gate (HG) karakterize edilmeye başlandı.

---

## FAZ 3 — KOŞU ALTYAPISI + BÜTÜNLÜK MİMARİSİ (V370-V374)

### V370-V371 — Ortam sadakati
- Y41 gerçek-dünya API semantiği (küçük yanlışlar büyük kapılar kapatır);
  Y42 string-KDF öğütmesi (hata merdiveni); Y43 ortam-pertürbasyon matrisi;
  Y44 Heaven's Gate çift-mod; Y45 "File corrupted" hükmünün kanıt zinciri.

### V372 — İstisna motoru
- Y46 istisna sevkiyat mühendisliği; Y47 .UzA0 enjeksiyonu; **Y48 VMP istisna-tabanlı
  VM mimarisi keşfi** (AV-tuzağı → VEH → LUT → gerçek kızak).

### V373-V374 — Diferansiyel av enstrümantasyonu + bütünlük çözümü
- Ring-buffer loglar (keylog/olay/EIP/EIPS), snapshot, sayfa sayaçları, MEMPATCH/
  REGPATCH enjektörü — sonraki FAZ'ların ana aleti (tool: `v373_diff.py` altyapısı).
- **Y49 bütünlük mimarisi TAM:** CRC-32 + segment sistemi; Y50 E-dizisi+X-decode;
  Y51 TSC gerçek ortam-bağımlılığı KANITLANDI; Y52 komutlu-difflü bypass döngüsü
  (hipotez → yama → koş → fark sınıfı → düzelt); Y53 emülatör-dışı araç notları;
  Y54 iz-tabanlı handler kataloğu.

---

## FAZ 4 — VERDICT + OEP + İSİM-KDF (V375-V377) — ANA KAPILAR AÇILIYOR

### V375 — Verdict anatomisi + ÇİFT OEP
- **Y55 verdict TAM:** "cmp aldatmacası" (verdict cmp'sinin bayrakları HİÇBİR dalca
  tüketilmiyor); gerçek karar `transform(w,k)` zincirinde; Y56 keylog rolling anahtar
  zinciri; Y57 ortam-duyarlılık matrisi (verdict üçlüsü invaryant); Y59 cerrahi
  verdict-force.
- **Y60 MOB OEP statik kurtarma:** çağıran-zinciri tırmanması; Y61 .rdata thunk
  tablosu (CFG-guard ayrımı Y68 ile düzeltildi); **Y63 SING OEP** (TLS-VA tuzağı);
  Y65 üçlü eliminasyon: crack hükmünün deneysel kanıt zinciri.

### V376 — İSİM-KDF ÇÖZÜLDÜ (ilk büyük veri madenisi)
- **Y66:** isim-KDF emülatör izinden çözüldü: `dec[i] = ((rol32(SEED,i%32)&0xFF)+i) ^ enc[i]`
  — MOB SEED=0x37A93A62. **Y67 tam-blob statik tarama:** her ofsetten çöz + kelime
  filtresi → **521 isimlik import manifestosu** (21 modül; MoveWindow, VirtualAlloc,
  NtOpenFile, ...). Bu tablo MOB'un içeriğinin ilk %100 bilinen parçası oldu.

### V377 — 4 koşu + arkeoloji dalgası
- **Y74 verdict formülü tam doğrulama:** `transform(w,k) = ~rol1((w^k)−0x4b994f98)`,
  w=0xe4af1223 STATİK imaj sabiti → verdict = saf anahtar testi, k_req=0x79d9bb98.
- **Y75 hash2 tam rekonstrüksiyonu** (bölge+SBOX+formül+init); Y76 Δk çapraz
  doğrulama; Y77 zehir doğuş-anı avı; **Y78 SING app-check keyed-CRC çözümü**
  (SBOX@0x1048c704, K=0x71847985, 4.017 bayt, sentinel 0x6a8864dd); Y79 savrulma
  analizi; Y80 CRT runtime-error imzası; Y81 vtable dispatch doğası; Y82-Y87 koşu
  disiplinleri. Arşiv: v377a/b/c/d koşuları (4 kanlı koşu).

---

## FAZ 5 — ZEHİR LOKALİZASYONU + STATİK DEVİRT KANITI (V378-V379)

### V378 — Zehir kaynağı + OK-yolu
- **Görev-1:** anahtar formülü TAM: `mov ebx,esi` @0x10bb2276 reset; ~297 saf-XOR →
  `k@verdict = 0x10615fe0 ⊕ Σ(mutate(D_i))` → **zehir walk akışının KENDİSİNDE**
  (0x10615b63-0x10615fe0, ~1.2KB statik anahtar-malzeme akışı). Kör pencere kanıtı:
  167.423 okumanın 167.419'u statik — anahtara ÇEVRESEL girdi yok.
- **Görev-2:** **tek-yazmaç yamasıyla verdict DOĞAL GEÇTİ** (EBX ⊕= Δk=0x8a231d78
  @#128,066,700) → post-verdict dispatch **0x042bb869 = DLL-DIŞI (host/loader EXE
  bölgesi)** — el-sıkışma hedefi kanıtlandı (Y92). Tembel-import modeli kanıtı (Y95):
  kalıcı IAT YOK, çözümleme çağrı-başına.
- Y88 PE-eşleme düzeltmesi (dosya-ofset ≠ RVA — SBOX orak kanıtı); Y90 flip-diferansiyeli;
  Y91 doğal anahtar düzeltmesi; Y93-Y96 devirt modeli + bölge karakterizasyonu.

### V379 — Site-site mutasyon tablosu + statik devirt motoru
- **Y97-Y99:** geriye-tiling disassembly, iz-tabanlı geri-veriakışı, birleşik zincir
  değerlendiricisi = statik devirt çekirdeği; **575/575 adım birebir** — slot fazı VE
  bytecode fazı TAMAMEN statik hesaplanabilir. Y100 üç-kanallı model doğrulama
  (dairesellik yakalandı!); Y101 çift-akış keşfi; Y103 sentinel flip-taraması;
  **Y104 minihost ret-sondı** (tek-yönlü sözleşme karakterizasyonu).
- SING çatlağı ≥2 bayt matematiksel kanıt (bu turda başladı, V385-V387'de 3-bayta uzandı).

---

## FAZ 6 — SAF-PYTHON MOTORU: DEVİRT SON KATMANI (V380-V383)

### V380 — Motor'un doğuşu
- **Y111 SAF-PYTHON YÜRÜYÜŞ MOTORU** (`v380_motor.py`): statik imaj + 5 yazmaç IV +
  112 bayt yığın tohumu → TAM kuyruk yürüyüşü RING'SİZ üretildi; 576/576 keylog kaydı
  insn-SAYISI dahil birebir; REGPATCH uygulanınca **el-sıkışma dispatch'i 0x042bb869
  motor tarafından üretildi**. Y112 kronolojik bayt-tohumu (çakışan hücre tuzağı);
  Y113 geriye-dönük bulgu-denetim protokolü.
- **Kör pencere (#123.2M-#128.05M, ~4.8M talimat) çözüldü:** sabit faz = VMProtect
  uyarı dizesinin çalışma-zamanı çözümü — *"File corrupted! This program has been
  manipulated and maybe it's infected by a Virus or cracked. This file won't work
  anymore."* (126 UTF-16 karakter; karakter başına 33.488 talimatlık VM çevrimi).

### V381 (redo) — Kurulum IV üretimi + ölüm yolu
- İlk deneme #128,029,181'de yarıda kalmıştı → kök neden: **RCR sayı-maskesi &0x1F**
  (Y119). Redo: kör pencere kl 42,739/42,739 (%100); kuyruk 299/299; **el-sıkışma
  kontratı 5/5 (EDX=0x28381adf motorun kendi üretimi)**; hash2 tam 1.653 okuma;
  **ölüm üretimi** (Y121): doğal koşunun crash'i motorla üretildi (0x50bc3f64 birebir);
  Y120 çatallanma-ikili koşu; Y122 TSC-tohum; Y123 yazma-değer ikili arama.

### V382 — IV türetim zinciri
- Y124 çevrim-delta geri sarma; Y125 kaynak-farklı orak katmanları; Y126 kayıt-geri
  yazmaç türetimi; Y127 junk-API adres emülasyonu; Y128 UB-semantik envanter büyümesi;
  Y129 EIPS tek-nokta kanıtı.

### V383 — Post-handshake + imgdump
- Kurulum+C(-106) iz-iterasyonu %100; **Y132 İMGDUP:** canlı koşuda retard bölgesi
  anlık dökümü (motorun imaj girdisi); Y133 RDTSC-değer kancası; Y134 gerçek-iz tersine
  EDI/ESP türetimi; Y135 motor-gerçek EIP hizalama (ilk sapma = kök neden);
  Y136 sahte-modül stub_map doğrulaması.

---

## FAZ 7 — DOKUZ KANALDA BİREBİRLİK KANITI (V384-V387)

- **V384:** kurulum 910 kayıt %100 (EIP-hizalamalı iz-iterasyon); 1.492 yazma fark
  sınıfı bulundu → çözüm yolu tanımlandı. Y137 ret-okuma adresinden ESP0; Y138 kanca
  sayaç-kayması tohumu; Y139 REP-string sayaç hizalaması; Y140 ring-buffer sınırı =
  fark sınıfı teşhisi; Y141 kanal-kol ayrımının yazma-birebir kanıtı.
- **V385:** **üç kanal tek koşuda** (a=ölüm/b=verdict-geçiş/c=doğal, aynı IV);
  **kanal seçici çözüldü:** [0x10615f1e] bit-0 (0xfc yaşam / 0xfd ölüm) + tohum-kanalı
  (Y142); yazma kanıtı TAM 176,272/176,272; **motor 14 düzeltme** (bsr, SHLD/SHRD,
  **Y146 QEMU kesin bayrak modeli** 840/840 diferansiyel); Y147 CRC anahtar-iptali +
  cebirsel MITM çatlak taraması; SING "keyed-CRC" aslında düz CRC-32 düzeltmesi.
- **V386:** okuma kanıtı TAM 193,770/193,770 (Y150 koşu-sonu okuma dökümü — olay-anı
  ring'inin kör bölgesi); miss sınıfı 0; Y148 anlamsal süzgeç; Y149 şans-yoğunluğu
  kanıt testi; Y151 tohum-miss sınıflaması; SING iki-bayt çatlak sınıfı DIŞLANDI.
- **V387:** **imaj-okuma kanıtı** 175,452/175,452 (Y152 img_read modeli + Y153
  lazy-değer); SING üç-bayt sınıfı DIŞLANDI (Y154 kapalı-biçim + empirik); MOB
  Birebir Çalışma Rehberi teslim edildi. **MOB anlayış ~%99.9.**

---

## FAZ 8 — MİNİ-HOST + STATİK DEVİRT TAMAMLAMA (V388-V390)

### V388 — Mini-host sürücüsü + protokol eliminasyonu
- **Y155 mini-host sürücüsü:** 0x042bb869'ya sayfa eşleyip el-sıkışmayı canlı izleme
  girişimi → **43 canlı senaryo** süpürüldü; **Y157 protokol eliminasyonu:** dönüş-yok
  + zincir-devamsız + tek-giriş-yetersiz + native-yok/anti-dump → payload YALNIZ host
  EXE'nin üreteceği taze VM bağlamıyla giriyor; **host EXE arşivlerde YOK** (önemli
  negatif bulgu). Y156 δ-boru yeniden üretimi (imaj-içi iniş filtresi).

### V389 — Site→boru tablosu + δ'nın statik şifre çözümü
- **Y158 site→boru tablosunun statik çıkarımı:** hizalı yürüyüş + süpürme envanteri →
  .retard1'de TÜM dispatch kuyruk siteleri (push-ebp-ret / jmp-ebp varyantları)
  tarandı: **1.096/1.096 delta akışı statik çözüldü** (Y159 anahtar-evrimi hakemliğiyle).
  Y160 yapısal rezerv haritası (hiç-yürütülmemiş kod × hiç-okunmamış veri).
- Statik devirt üretim tablosu %45'e ulaştı; %45→%100 yolu tanımlandı (motor bu tabloya
  ihtiyaç duymaz — imgdump+IV ile çalışır; tablo saf-statik devirt içindir).

### V390 — Motor'suz VIP zinciri + rezerv sınıflaması
- **Y161 uzak-zincir tramplen kataloğu:** kararlanabilir jcc ile statik kuyruk izleme;
  **Y162 motor'suz VIP zinciri:** baytkod+mutasyon+köprü durum-yürütücüsü — 93'lük
  kesintisiz seri üretildi; 0x105cd000 gösterici tablosunun çözümleme sırası statikleşti.
  Y163 rezerv sınıflaması (4KB ızgara). Rehber PDF teslim edildi.

---

## FAZ 9 — MOB %100 KAPANIŞ (V391-V393)

### V391 — Name-fazı motor'suz + el-sıkışma hash + SING'e devir
- Name-fazı 385 adımın TAMAMI motor'suz (227'lik kesintisiz seri); **Y166 EIPS-log
  çapalı algoritma türetimi:** el-sıkışma hesap döngüsünün tam-yazmaç izinden
  algoritma türetildi (kullanıcının "hash-as-key" sezgisinin MOB kanıtı);
  **Y164 gürültü kalibrasyonlu kısa-kayıt sınıflaması:** 20-SEED kalibrasyonu,
  00-önek %36 vs %4, runtime KDF-okuma 0/165 → kısa kayıtlar GÜRÜLTÜ;
  Y165 16-bit mini-dispatch idiom kataloğu (D1-D5 ailesi);
  **Y167 aile-devri:** MOB yöntemlerinin SING'e statik aktarımı — SING 2.106 dispatch
  site + 1.283 mutasyon-site envanteri, uzak-zincir 316/316, TEK tramplen
  (push ebp;ret @0x1045dd13), boru alfabesi SING ⊂ MOB, SING SEED=0x343c3dc2,
  444 isimlik manifest.

### V392 — Sözlük inversiyonu + SING canlı koşusu
- **Y168 sözlük inversiyonu:** 165 kısa kayıt × 852 isimlik sözlük × tüm ofsetler =
  0/165 isabet → kısa kayıtlar HİÇBİR SEED altında isim değil (mekanik kanıt);
  GetDC sınıf düzeltmesi (gerçek user32 API — gürültü sayısı 165→164);
  **Y169 kod-veri ayrımı dersi** (terminal çiftliği 12-bayt periodlu KOD'dur, veri
  tablosu sanma); Y170 V373_PATCH sabit-yama + TB önbellek temizliği; Y171 sandbox
  arka-plan kısıtı ölçümü; **Y172 çöp-karşılaştırma teşhisi:** SING sentinel
  `cmp edx,0x6a8864dd` @0x1042f14b ardındaki `and esi,0xff` ZF'yi yıkıyor → çöp-
  obfuscation; gerçek tasarım **hash-as-key**. SING canlı koşusu (v392c): doğal akış
  isim-çözümlemeye 140.337M'de ulaştı, NtRaiseHardError çözüldü (fail-yolu), 141.3M'de
  savrulma — tembel-isim fazı bu kopyada yapısal olarak erişilemez.

### V393 — %100 kapanış turu (kullanıcı x1-x4)
- **x1:** 3 GÜRÜLTÜ kaydı (KkW65/Y1I./BYi9) 4 mekanik kanıtla kapatıldı (KDF-inversiyon
  0, 21 kanalda runtime-okuma 0, 00-ayraç yok, beklenti matematiği L4=113.8/L5=31.1).
- **x2 liste tamlığı 3 eksen:** yapısal yeniden-tarama 1.978 yeni çözümleme → 0 anlamlı;
  runtime 28 tekil API → 0 eksik; **Y173 kapalı-form SEED avı:** 33 kanonik atom ×
  kapalı-form türevler = 2.837 aday-SEED, vektörel tarama 74 sn → ≥5 gerçek isim üreten
  TEK aday bilinen SEED → **İKİNCİ TABLO/SEED YOK; 521 kayıtlık TEK tablo.**
- **x3 koruma sınıfı:** ÜÇÜ BİRDEN = **Ultra (V+M)**: virtualization (2.822 statik
  dispatch sitesi: 1.373 push-ebp-ret + 816 jmp-ebp + 633 uzak-zincir; 299 tekil boru)
  + mutation (49 runtime evrim, 1.346 kopyalı VIP decoder Y73, 16-bit D1-D5 aile-geneli).
  İmza deneyi: MOB↔SING profilleri 5 imzada özdeş; referans Virtualization varyantı
  3 mutlak push-ebp;ret vs MOB 705 → MOB tüm iş mantığını VM'e çevirmiş.
- **x4 yapısal sınır:** farm'ın 21 runtime okuması ANAHTAR DEĞİL KOD-FETCH (Y174;
  "hash+1" koinidansı hizasız-okuma artefaktı, Y175 çoklu-karşılaştırma düzeltmesiyle
  p≈0.08 anlamsız); imgui/runtime-inject'e GEREK YOK (kanıtlanmış giriş-verisi yokluğu;
  43 canlı senaryo + host EXE arşivlerde yok).
- **Hüküm: MOB bu kopyada elde-edilebilir TÜM bilginin %100'üne ulaştı.**
- Yöntem kataloğu Y175'e ulaştı; MOB kanıt zinciri 9 kanalda %100 birebirlik üzerine
  oturuyor.

**Geriye-dönük sağlama (V394-0a, bu belge yazılırken yeniden koşuldu):** KDF formülü
6 gerçek isimde yeniden üretildi (birebir); envanter 521 = 354 uzun + 3 kısa gerçek
(GetDC + Sleep×2) + 164 gürültü — dosya VE veri tutarlı; tek bulgu: V393 rapor
metnindeki "165 gürültü" ifadesi V391 döneminden kalan eski sayımdı (V392 GetDC
düzeltmesi sonrası doğrusu 164) — metin düzeltildi, veri hatası yok.

---

## SÜRECİN BÜTÜNÜNDEN ÇIKAN 12 SÜREÇ DERSİ (tur sayılarıyla)

1. **Formatı tahminle değil KAYNAKTAN oku** (Y4) — 10 satırlık saldırı, 10 günlük
   brute-force yerine geçer.
2. **3 başarısızlık = yaklaşım değiştir** (Y21) — koşu-yaklaşımı 3 kez düştü, statik
   pivot 1 saatte çözdü.
3. **"RIP ilerliyor" başarı değil** — hedef bölgeye YAZMA olmadan koşu kızaktır (Y11/Y21).
4. **0 bellek olayı = aldatmaca akış** (Y11) — emülatör hatasız koşuyor olmak kanıt değil.
5. **Testin kendisi test edilmeden ölçüm yok** (Y7) — 185/185 yanlış kanıt geri çekildi.
6. **Dairesellik yakala:** model, doğrulama verisinin nereden geldiğini bilmeli (Y100).
7. **Kanıt arşivle:** her tur JSON + rapor + 3 kopya; geriye-dönük denetim protokolü (Y113).
8. **Kod-veri karışımı tuzağı:** periyodik desen görününce önce kod mu veri mi sor (Y169).
9. **Çoklu-karşılaştırma düzeltmesi:** koinidans bulunca p-değerini düzelt (Y175).
10. **Negatif sonuç da sonuçtur** — envanter tamlığının kanıtı çoğunlukla "yok" kanıtıdır.
11. **Aile-devri:** ikinci örnek, birinci örneğin yöntem kataloğuyla saatler içinde
    açılır (Y167) — her yeni örnek kataloğu zenginleştirir, sıfırdan başlatmaz.
12. **Keşif aşaması zorunludur:** her 'vakit kaybı', sonraki basamağın ön-koşuluydu —
    bu belge tam olarak bunu kanıtlar.

---

## FAZ 10 — SING DERİN TARAMA + AİLE FORMÜLÜ (V394-V398)

### V394-V396 — SING üç örnekle aile kanıtı
- SING static manifest (6.832 site) + SEED=0x343c3dc2; VMP394 = VMProtect.exe'nin
  kendisi (üçüncü örnek): aile yaz-kayıt mimarisi (6-bayt {u32 hedef, u16 değer})
  SING ↔ VMP394 tablo (345.925 giriş) arası doğrulandı; .UzA1 = IAT (devirt katkısı 0);
  ikiz-çiftlik keşfi (.UzA0 ↔ .UzA2); mesaj köprüsü: yığın-üretimi + statik şifreli
  şablon (0x10ae1b4a) + karakter başına 33.934-talimat T-çevrimi.

### V397 — Mesaj şifresi değer-düzeyinde KAPANDI
- pt[j+1] = XNOR(ct[j], K[j]) · K[j+1]=(2K[j]+j+b_j) · 124/124 ileri-üretim;
  0x10aa erken-dizisi = doğrusal bayt-yürüyüşü (V395-2 düzeltmesi); VMP394 motor =
  C++ kütüphanesi (yorumlayıcı değil), tablo RVA'ları sentetik grid; .UzA0 "3.028 KB
  rezerv"in %91'i okunmamış İKİZ ÇİFTLİK KODU (292.550 32-mer) — gerçek 308 KB/21 bölge.

### V398 — Tohum/P kökeni + iki-yarım harita + MOB ters profili + başarı-yolu sınırı
- **KAPALI FORM:** K[j] = NOT((ROL(SEED,j+1)&0xFFFF)+(j+1)) — 125/125; P=0xDE21E1E9 =
  NOT(ror(bitrev(SEED),1)) birebir TÜRETİLDİ (bağımsız sabit değil); **AİLE TESTİ: MOB
  20/20 kendi SEED'iyle** — mesaj şifresi = isim-KDF SEED'inin rotasyonu (üç boru hattı
  tek sabitte birleşti). shld @0x10571757 (EAX=EDX=SEED, CL=çevrim+1).
- **VMP394 tablo-sonrası 14,6 MB = İKİ YARIM:** ~6,5 MB şifreli akış + ~7,5 MB mutasyon
  kod çiftliği (964 ada, 8,09 MB, 1.578 giriş) — SING .UzA2'nin x64 büyük kardeşi;
  tablo RVA'ları adalara da düşmüyor (0; 42 'diğer'den 41'i imaj dışı).
- **MOB rezerv TERS PROFİL:** ana rezerv 3.845 KB %99,4 GERÇEK AKIŞ (3.824 KB) — ikiz
  test 0 eşleşme (tek-çiftlik mimarisi içerik-düzeyinde); aile rezervleri SING 308 KB ↔
  MOB 3.824 KB; .retard0 (4 MB) çalışma-zamanında hiç dokunulmamış.
- **BAŞARI-YOLU ÜÇ DENEYLE YAPISAL SINIR:** v398c (kapı kararı yerel cmp'de değil —
  hash-as-key), v398z (12 pushfd-zorlamada savrulma — bayrak-yuvaları taşıyıcı),
  v398y (dar ZFLO bile çağrıdan 1.423 talimat önce savrulma — son-faz çöp cmp'leri de
  bayrak besliyor); .UzA0 0 okuma — başarı-yolu ancak orijinal .UzA0 baytlarıyla.
- Yöntem kataloğu Y195'e ulaştı (Y192 kalibre katografi · Y193 shld-aynalı türetim ·
  Y194 sayfa/bayt-harita ikilisi · Y195 bayrak-zorlama yoklaması).

## V399 — STATİK ŞİFRE ENVANTERİ + ÖZET-SÜPÜRMESİ + REZERV COĞRAFYASI (4 Aralık 2026)

- **AİLE MESAJ SETİ TAM ÇÖZÜLDÜ (statik, koşusuz):** SING .UzA2'de 6 statik şifreli
  mesaj (5 yeni: procedure-entry-point · ordinal · initialization-error · debugger ·
  virtual-machine) — hepsi j0=0, ilk karakter tohum'dan; MOB .retard1'de AYNI 6 mesaj
  (3'ü tek-parite); SING↔MOB 6/6 metin birebir (yalnız SEED farklı). Blok öncesi u16
  işaretleyici = taban|ID (SING 0x3d80 · MOB 0x3a20 · Δ=0x360; ID 3/4/11/17/22).
- **MOB ÖZET-SÜPÜRMESİ:** .retard1'in her baytı tam bir kez okunuyor (1.432 sayfa ×
  tam 4.096) — okuyucu 0x10721d6d: movzx esi,[eax] → S[·]@0x1075d7e0 → (ecx>>8)^esi^
  0x23824eda (zincirli S-box özeti, 16 talimat/bayt, koşunun ~%88'i #0,56M-#120,4M);
  kapsam: PE-başlık+.retard1+.reloc+.rsrc (korunan yük) — .retard0/.text HARİÇ; en
  sıcak sayfa 0x1075d000 (7.016.057 okuma) = S-kutusu.
- **REZERV COĞRAFYASI DÜZELTİLDİ:** V398-3'ün "3.824 KB hiç-okunmuyor" bulgusu
  pencere-relatifmiş (kuyruk #83,4-91,8M'de süpürmeyle bir kez okunmuş); V398-3'ün
  "tek-çiftlik" hükmü de düzeltildi: **.retard0 = uyku ikiz-katmanı** (TÜM .retard1
  kaynağıyla Y191: 860 ikiz blok 3.440 KB %84 + GERÇEK REZERV 134 blok 536 KB; tam
  koşu dokunuş 1×4B #50.110 @0x1017cf20 değer 0) — SING .UzA0 ↔ .UzA2 ile aynı
  mimari (SING: 748 ikiz + 73 gerçek 292 KB ↔ MOB: 860 ikiz + 134 gerçek 536 KB).
  Faz tablosu (F0-F7) kuruldu: .retard0 gerçek rezervi HİÇBİR fazda okunmuyor.
- **VMP394 ÇİFTLİĞİ SINIFLANDI:** ada envanteri birebir (964/8.093.440); giriş-tohumlu
  yeniden-hizalama (sağlık %85,2; sınırlar grid'den bağımsız); 1.578 girişten 1.551
  tekil imza — TAM mutasyon; pushfq ailesi 353 (%22); x86 yazıcı-şekli x64'te YOK
  (dürüst negatif); junk sözlükleri farklı (x86 bayrak-çöpü ↔ x64 yığın/aritmetik
  çöpü); 0x7178fc → 0x630984 (pushfq + dönüş-adres karıştırma + sabit-çözme) →
  0x6be635 (bağlam yürüyüşü) üç katmanı tam gövdeyle çözüldü.
- **Altyapı:** emülatöre ikinci bölge-filtreli img-ring + SAYFA-HARİTA (sayfa→ilk/son
  insn/sayaç/eip) eklendi; determinizm 5/5 kanal (api/rdtsc/keylog/sayfa/ozet-tag).
- Yöntem kataloğu Y200'e ulaştı (Y196 statik şifre-taraması · Y197 bilinen-açık-metin
  ct-araması · Y198 çoklu img-ring + sayfa-harita · Y199 özet makinesi kimliklendirme ·
  Y200 sağlık-hizalama + imza sınıflaması).

## SIRADA: V400 — ÖZETİN KAPIYA AKIŞI + MESAJ SEÇİCİLERİ

V399 V400 önerisi: (1) SING özet-paraleli (SING koşusunda da S-box özet geçişi var
mı — sayfa-harita koşusu; 0x10aa denetimleriyle ilişki); (2) MOB özet durumunun
(ecx zinciri) kapı kararına değer-düzeyinde akışı; (3) mesaj seçicisi — fail-yolu
ID=4'ü seçti, diğer 5'in seçilme koşulları; (4) mesaj-tablosu yapısının statik
çözümlemesi (işaretleyicilerden geriye tablo düzeni).

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.

---

## V400 — "ANAHTARLI-CRC" MASALININ ÇÖKÜŞÜ + AİLE ÖZET-PARALELİ (4 Aralık 2026)

V399'un açtığı dört kapı da bu turda kapandı — ve turun en büyük dersi, önceki turların
BİR YORUMUNU yıktı: ailenin tüm bütünlük makineleri "anahtarlı-CRC" DEĞİL, **düz CRC32**.

### Turun akışı (nasıl geldik)

1. **Hazırlık (veri yokken):** v396a'nın sayfa-sayaçları SING'de 1.449 tam-4096 sayfa
   gösteriyordu (paralel izi) — ama okuyucunun kimliği ve .UzA0'un gerçek kaderi için
   yeni kanal gerekiyordu. v399b'nin sayfa-haritasından MOB süpürmesinin ZAMAN eksenini
   çıkardık: süpürme DOĞRUSAL değil — **segment-sıralı** (sayfalar dağınık sırada,
   950 sayfalık dev blok #29,5-91,7M arası), hız TAM 16,0 talimat/bayt.
2. **Statik tur (koşular beklerken):** Görev 4 için işaretleyicileri ham dosyadan
   doğrularken iki hata yapıldı ve düzeltildi: (a) tek-parite bloklarda işaretleyici
   u16-dizisi elemanı değil (bayt-hizalı @VA−2 okunmalı); (b) blok-birimleri bölüm-hizalı
   değil BLOK-hizalı (parite kaydırması gereksizdi — 3 MOB bloğu düşüyordu). Düzeltilce
   **etiket formülü çözüldü: ((SEED&0xFFFF)^0x42)|ID — 12/12**. Tam envanter: 6+6 giriş,
   27 boş slot, işaretçi tablosu YOK (0 hit), ID-22 çift blok (procedure+ordinal, VA
   sıraları iki görüntüde TERS → sıra semantiği yok).
3. **CRC32 keşfi:** S-kutusunu standart CRC32 tablosuyla XOR'layınca K=0x23824eda sabiti
   çıktı — 256/256. Komut zaten `xor ecx,0x23824eda` yapıyor → **K kendini iptal
   ediyor**. Aynı test hash2'ye (K=0x6426319e), SING app-check'e (K=0x71847985), SING
   süpürmesine (K=0x50b04c5c) uygulandı — HEPİSİ düz CRC32. Y75/Y78'in "anahtarlı-CRC"
   yorumu düzeltildi. Statik tarama: **227+207 CRC^K tablosu** (her kullanım-yeri kendi
   kopyasını gömer; uyku katmanında aynı K'lı ikizler).
4. **Çift koşu (paralel):** v400a (SING: sayfa-harita + .UzA0 ring + soğuk-bant eip'li
   ring) + v400b (MOB: süpürme-kuyruğu EIPS 9 site + geniş keylog + yaz-pencere).
5. **Görev 1 kapandı:** SING süpürmesi TAM KANIT (1.449 sayfa × 4.096, okuyucu
   0x106ff6a6, TAM 17 talimat/bayt, S-kutusu 0x10563f3c, çıkış MOB-özdeş: not+hücre+VIP).
   .UzA0: 141,3M talimatta 3 okuma — ikiz-uyku kayıt-düzeyinde. V397-2'nin "0x10aa ilk
   denetim" yürüyüşü = ana süpürmenin segment-ziyareti (düzeltme).
6. **Görev 2 kapandı:** 49/49 geçiş dosya baytlarıyla birebir (init=0 gözlemlendi);
   son segment [0x106c42cc-0x106c42fe] CRC=0x4a7237e9 = hücre 0x2f7b58'e yazılan değer.
   Verdict zinciri runtime yakalandı: w(0xe4af1223)^zehir(0xf3faa6e0)→sub→rol→not→
   0x688735a8≠0x5c454bb9 → FAIL. Zehir doğumu #128.066.654 birebir. MOB imaja 0 sayfa
   yazıyor → zehir dosya-içeriği kaynaklı; kapsam-delikleri bulundu (IAT sayfası 159
   bayt CRC-dışı).
7. **Görev 3 kapandı:** işaretleyici İLK okunur (#123.235.734 — V399'un "ilk okuma"si
   birim-0'ymış); birim-başa 33.488 talimat (damla); tarama YOK (VA ön-hesaplı); 5
   mesaj sayfası TAM 4.096 = dormant kanıtı. SING de ID=4 ile düşüyor.
8. **Arşiv:** Y201-Y204; v400_kritik_bulgular.json; bu rapor.

### Turun dersleri (Yontemler'e işlendi)

- Y201 iptal-anahtar testi · Y202 kuyruk-birebir makine doğrulaması · Y203 bayt-hizalı
  işaretleyici + SEED-tabanlı etiket · Y204 sayfa-sayac tüketim-ayrımı.
- En büyük ders: bir "anahtar" bulduğunda önce İPTAL testini yap — tablo^K + formülde
  ^K = hiçbir şey; kozmetik obfuscation matematiksel anlam taşımıyor ama 227+207
  tablonun HEPSİNİ tek formüle (düz CRC32) indirgedi.

### SIRADA: V401 — SEGMENT TABLOSU + KARIŞIM CEBİRİ

(1) tam-koşu .retard1 img-ring → kesin segment listesi + kapsam-deliği haritası;
(2) her segmentin düz CRC32'si ↔ E-tablosu (Y70'un "hiçbiri eşleşmiyor" bulgusu düz
CRC32 ile yeniden-test) → Δk=0x8a231d78'nin kaynağı ("kaynağın kaynağı" son halkası);
(3) içerik-farkı/verdict-geçiş deneyi (süpürme-öncesi bayt yaması); (4) SING'in kendi
değer-akışı (EIPS'li koşu).

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.

## FAZ 11 — V401 (segment tablosu + karışım cebiri + verdict-geçiş sınırı)

### Turun özeti (kanıt zincirleriyle)

1. **Koşu ailesi (5 koşu, ~55 dk):** v401a (MOB tam: EIPS 6 site + IMGSZ=1 img-ring 7,19M
   bayt-okuma + 3 İMGDUMPFULL + RETARDLOG) · v401b (SING tam: EIPS + keylog 232K + cmp-log 202K +
   img-ring + 2 döküm) · v401c (MOB nedensellik sondası: seg137 4-bayt yama) · v401e (MOB faz-A
   yakalama: filtresiz halka) · v401f (MOB verdict-geçiş içerik-yaması). Determinizm: v401a/b/e
   crash/olay birebir; v401c akış 2,7M kısaldı (anahtar aynı); v401f doğum+5'te savrulma (tasarım).
2. **Kesin segment tablosu:** MOB 197 segment / 7.011.961 B — 197/197 paketli-dosya CRC (seg137
   UNPACKED-başlık analiz hatasıydı); SING 191 segment (202 mağaza = 191 CRC + 10 durum +
   1 tohum). Delik haritası 1.859 B: IAT deliği TAM 168 B [0x105cd000,0x105cd0a8) — 27 slotun
   tamamı (V400'ün 159'u düzeltildi); PE-checksum @0xd8 delik; 4-bayt tanımlayıcı boşlukları.
3. **Y70 düzeltmesi (turnuva bulgusu):** segment CRC'leri verdict anahtarına GİRMİYOR — v401c
   sondası (CRC öngörü-birebir değişti, anahtar değişmedi) + sabit-EBX (0xef340745 süpürme
   boyunca; SING 0x2175a4ab). Anahtar = slot-yürüyüşü + ön-çözme zinciri.
4. **Zehir doğum formülü (üç-kanal üçlemesi):** zehir = EBX ⊕ (rol2([0x10615b67]⊕EBX)+1);
   ara değer 0x00514218 = V377'nin X'i (24 tur sonra açıklandı). "Kaynağın kaynağı" son halkası
   = [0x10615b67]=0x33bfb47d + slot zinciri [0x10615b52-0x10615b82].
5. **E-tabloları:** özel-CRC tabloları (TAB[σ]^K3 / TAB[τ]^K2 — blok permütasyonlu), beklenen-hash
   tablosu DEĞİL (197 gerçek CRC ile 0 eşleşme — Y70 bulgusu düz-CRC32 ile de doğrulandı).
6. **İçerik = dosya (tam-imaj kanıtı):** 3 döküm birebir; kapılar (6 HG, 2,1M 64-bit) imaja
   yazmıyor; süpürme-öncesi bellek ↔ paketli dosya CRC-kapsamında 0 fark.
7. **Verdict-geçiş içerik-yaması (v401f):** anahtar tarafı MÜKEMMEL (eax=0x8a725f60 EIPS-birebir →
   EBX=0x79d9bb98) ama eax VIP imlecini de ilerletiyor (add ebp,eax → +2,3GB → savrulma) —
   **çifte-görev bağlaşımı → içerik-düzeyi geçiş yapısal imkânsız; kapı tasarımdan zırhlı.**
   Yazmaç-düzeyi geçiş (V378 REGPATCH) geçiyor; OK-yolu host el-sıkışmasında tavan.
8. **SING değer-akışı:** 191 segment + CRC'ler + anahtar ölçüldü; verdict cmp'si bulunamadı
   (aile-C + tüm-imaj w-havuzu + adres-işaret → 0 güçlü aday — dürüst sınır); zehir-k_sing
   belirlenemedi (EBX fail-yolunda çizik).
9. **Düzeltmeler bu tur:** Y70 (segment-hash→anahtar), V400 (IAT 159→168 B), V377-Y77 (291-döngü
   = verdict-sonrası temizlik, son karıştırıcı = slot-yürüyüşü), V377 (hash2 bölgesi "runtime
   yazılan" → imaj değişmiyor), seg137 (analiz hatası → 197/197).
10. **Arşiv:** Y205-Y209; v401_kritik_bulgular.json; bu rapor.

### Turun dersleri (Yontemler'e işlendi)

- Y205 mağaza-aralığı kümelemesi · Y206 tam-imaj anlık-döküm farkı · Y207 tek-değişkenli
  nedensellik sondası (negatif sonuç = eleme) · Y208 doğum-ani tam-zincir üçlemesi (eski turların
  ara-değerleri çapraz-kanıt) · Y209 çifte-görev bağlaşım testi (tek-değer-çok-tüketici zırhı).

### SIRADA: V402

(1) slot-yürüyüşü 9 adımının tam transfer cebiri (anahtar+imleç ikilisini birlikte koruyan tek-slot
yaması var mı?); (2) ön-çözme zinciri [0x10615faf→] tam çözümleme — tasarım-taban türetimi;
(3) SING verdict deseni (cmp-dışı tarama) + zehir-k_sing; (4) REGPATCH OK-yolu izleme (host
el-sıkışma tavanının haritası).

---

## V402 — TRANSFER CEBİRİ TAM KANIT + TEK-SLOT YAMA TEOREMİ + SING VERDICT (cmp-DIŞI) + OK-YOLU HARİTASI (5 Aralık 2026)

**Koşular:** v402a (MOB orta-zincir yama doğrulaması — öngörü birebir: crash 0x111c3f64
@#128,066,426) · v402b (SING REGRING 215.899 kayıt — akış v401b birebir) · v402c (MOB REGPATCH
OK-yolu — verdict geçti, host 0x042bb869 tavanı) · v402d (SING Δk aile testi — öngörü birebir:
crash 0xc927b0c2 @#141,307,707, NtRaiseHardError hiç tetiklenmedi).

### Anahtar sonuçlar

1. **Transfer cebiri TAM:** her dword adımında EBP=0x106b6767 (SABİT — handler girişi) →
   dispatch = 0x106b6767+e (içerik-adresli). Son iterasyonun 64 xor'u + 44 dispatch'i: **43/43
   iniş = EBP+operand birebir** — her anahtar-karıştırma xor'u AYNI operandla dispatch ediyor.
   Anahtar ve akış AYNI sayılar (bağlaşım artık teorem).
2. **Tek-slot yaması YOK (teorem, üç kanal):** bayt [0x10615b6b] 256 değer → tasarıma 0/256;
   dword [0x10615b67] → hedef 0x9addc6c7 eşlenmemiş (v401f); doğum denklemi TÜM çözümleri
   (O(1) bit-dilim, 20.000 brute-force doğrulama) → tek çözüm EBX_6'=0xdb0b1de0 → hedef
   0xb33e0ddf eşlenmemiş. Erken slot: ilk değişen dispatch'te sapma (v402a birebir kanıt).
3. **Ön-çözme zinciri tam tablo:** 7 iterasyon, 341 EBX-xor'u, 94 bayt-xor, 263 akış-dword'u;
   akış [0x10615b67,0x10615fce); anahtar 0xefe87a30→0xf3abe4f8→0xf3faa6e0.
4. **Tasarım-tabanı hükmü:** akış öz-tutarlı (doğal koşu çalışıyor + tek-bayt yaması kırıyor)
   → dosya akışta çatılmış olamaz; Δk=0x8a231d78 zincir-öncesi/çevresel. MOB'ta .UzA0 yok;
   SING .UzA0 anahtara girmiyor.
5. **SING verdict BULUNDU:** cmp-DIŞI — karar dispatch'in kendisi (δ=rol24-boru(w⊕k), yazmaçlarla
   birebir); **zehir-k_sing=0x8128c1fc**; w=[0x1070ec39]; fail-başlatıcı: bayt-adımından
   argüman-sayısı (6) → itme döngüsü → NtRaiseHardError (V401'in "geri-sayım" okuması
   düzeltildi). Uzun faz = 4.117-iterasyon hash [0x10bee415,+4117).
6. **Δk aile testi NEGATİF:** Δk_sing ≠ Δk_MOB (v402d — öngörü birebir; iniş anlamsız bölge).
   Δk dosya-özel.
7. **OK-yolu tam harita:** 29.764 talimat, TEK dispatch (verdict), EBX dokunulmaz, hash2 =
   3.303-iter CRC [0x10719ff3,0x1071a666)=1.651 B .retard1 → 0x28381adf; **0 API çağrısı**;
   verdict w-slot = [0x10615b63] (doğum slotunun 4 bayt altı); host sözleşmesi: EBX=0x8ab6b572,
   ESI=0x10615b63, EDX=hash2, [ESP]=0. **Beklenen API yok — devir ham VIP sıçraması** (0x042bb869,
   DLL dışı → yapısal tavan).

### Anlayış payı

MOB ~%99,99 (kalan: Δk'in zincir-öncesi giriş noktası) · SING ~%98 (kalan: k_design_sing).

### Turun dersleri (Yontemler'e işlendi)

- Y210 mağaza-aralığı kümelemesi (paylaşılan epilog kümeleri) · Y211 REGRING yazmaçlı
  talimat-izi (cmp-dışı desen avı) · Y212 öngörü-ve-doğrula (adres+talimat-no birebir) ·
  Y213 doğum denkleminin O(1) bit-dilim tersinürliği · Y214 öz-tutarlılık argümanı (dosya
  kendine karşı tanık) · Y215 fail-başlatıcı okuması (adlandırma yerine gövde okuma).

### SIRADA: V403

(1) Δk'in zincir-öncesi girişi (geniş-keylog koşusu + EIPS #1-34 küme analizi); (2) SING
k_design (OK-hedef hipotez tükenimi / hash2'den geri-türetim); (3) çevre-hipotezi testi
(başlangıç-bağlamı varyasyonları — Δk bağlam parmak izi mi?); (4) mini-host T-tablosu sondası
(0x042bb869'da 67-boru kataloğu).

---

## V403 — TOHUM-SOYU + ÇEVRE-KANALLARI + İŞ-LİSTESİ İŞARETÇİLERİ

### Turun açılışı

V402'nin açık uçları: (1) Δk nereden giriyor?; (2) SING k_design; (3) Δk çevresel mi?;
(4) host devamı hangi boruyla? — Beş koşu (v403a/b/c/d/s) + statik dalgalar.

### Kesinleşen bilgi durumu

1. **Δk'in giriş mekanizması (Görev 1):** V402'nin "zincir-öncesi evrim" çerçevesi yanlıştı
   — süpürme-sonu→zincir-başı arasında EBX 181.477 kez değişir (çoğu çizik); **anahtar soyu
   zincir-başından 1.038 talimat önce ADRES-TOHUM'la yeniden doğar**: #128,056,235
   `mov ebx,esi` → EBX=ESI=0x10615fe0 (iş-listesi okumasından). Tohumun kendisi hesap:
   **0x10615fe0 = [0x106d4d51] + 0xc69fde07** (imaj-okuması + iş-listesi akümülatörü;
   akümülatör = pipe(imaj⊕anahtar)). SING aynı desen (0x1070e1ff = [0x1072d428]+0x01f9bee7).
   **Verdict anahtarı = F(dosya baytları) — Δk dosyada pişmiş; öncül yürüyüş soyları ve
   süpürme anahtarı zincire AKMAZ.**
2. **Çevre-kanalları KAPANDI — ÜÇ FARK KOŞUSU DA NULL (Görev 3):** yol İÇERİĞİ word-okuma
   döngüsüyle okunur-işlenir (~13.6K talimat) ama anahtara girmez (v403b: keylog
   185.488/185.488 BİREBİR, tam yakınsama); GMFNW dönüşü (UZUNLUK 29) tüketilir ama
   29→30 da null (v403c, 7.640-talimat pencere); GPWS tanıtıcısı 1→0x66 da null
   (v403e, 13.508-talimat pencere); GWOI dönüşü gerçek süreçte de 1 (Δ yok).
   **Verdict anahtarı = F(dosya baytları) — çevre-hipotezi ÖLÜ; Δk %100 dosyada pişmiş.**
   (V378'in "API girmiyor" hükmü tamponlar için doğru, dönüşler için eksikti; bu turun
   kendi hatası — stack_rd yalnız 4-bayt okuma logluyordu, word-okuma görünmezdi —
   fark-koşusu düzeltti.)
3. **SING boru tersinir + k_design dürüst sınırı (Görev 2):** gömülü tasarım sabiti YOK
   (ara-değer denetimsiz); host-bölge taraması şans-düzeyi; en yapısal aday aynı-istemci
   host-VIP: **T=0x042bb869 → EBX_req=0x0702c7c1 → Δk_sing=0x862a063d** — v403s ÖNGÖRÜ
   BİREBİR: FETCH-UNMAPPED 0x042bb869 @#141,307,707 (adres+talimat-no; NtRaiseHardError 0).
   Verdict anahtarının son adımı dosya baytından ([0x1070ec38]=0x93 → cl=0x3c → bl⊕=0x3c).
4. **Mini-host T-tablosu + iş-listesi işaretçileri (Görev 4):** 20× genişletilmiş matris
   (299 boru × 18 kaynak × 3 anahtar × 5 taban ≈ 80K) → 654 imaj-içi iniş, site-evrenine
   isabet 0 — **host devamı DLL boru-cebiriyle ifade edilemez**. YENİ köşe: iş-listesinde
   [EDI+4]=0x106c4817 (260-bayt çerçeve = GMFNW nSize!) ve [EDI+8]=0x106e4c96 — v403d'de
   8 senaryo KOŞULDU: fonksiyonlar GERÇEK BÜYÜK kod (6.175 tekil EIP — v388'in tipik
   senaryolarından 200× büyük!) ama çözümleme olayı 0 (hesap-yalnız); devir yalnız
   host-bağlamıyla. T-tablo zayıf isabetleri 10-34 talimatta çöktü.

### Anlayış payı

MOB ~%99,99+ · SING ~%98+.

### Turun dersleri (Yontemler'e işlendi)

Y216 geniş-keylog soy-izi (EBX'in rolü yanlış biliniyordu) · Y217 tohum-kökeni hop analizi ·
Y218 çevre-kanalı tam-kapama protokolü (tampon vs dönüş değeri ayrımı) · Y219 fark-koşusu
matrisi (tek-değişkenli çevre testi) · Y220 iş-listesi işaretçi senaryoları (veri-buradan
aday üret).

### SIRADA: V404

(1) çatlak-yerelleştirme (tohum-girdi zinciri [0x106d4d51] vs akış — PATCH tohum-kayması
testi); (2) iş-listesi işaretçi fonksiyonlarının haritası (0x106c4817'nin 6.175-EIP
yürüyüşü — OK-yol payload'ının ilk doğal gövdesi?); (3) SING iş-listesi dökümü;
(4) orijinal dosya elde etme yolları (Δk'in tam çözümü için).

---

## V404 — TOHUM KANALI ELİNDİ · fn1=İSİM-YÜKLEYİCİ (KDF KODDA) · İŞ-LİSTESİ=MESAJ KUYRUĞU

**3 koşu (v404a/b/s) + statik dalgalar.**

1. **Tohum kanalı kapandı — öngörü adres+talimat-no BİREBİR (Görev 1):** transfer
   cebirinden ilk adım yeniden-kuruldu (pipe_1 = bswap(rol1(not(w⊕k))−0x3a081084); iniş =
   0x10bb2287+operand; doğal 0x106de8dd birebir); **13/13 tohum-kayması offline imaj-dışı**;
   v404a: PATCH [0x106d4d51]=0x49c181da (Δ=+1) → tohum 0x10615fe1 (keylog BİREBİR) →
   **FETCH-UNMAPPED 0x4b5e8d5a @#128,056,268 — öngörü tam isabet**. Akümülatör soyu: digest
   bölgesi **[0x10b87ebf,0x10b88142) 643 bayt** byte-yürüyüşü; boru: `not(neg(rol1((w⊕EBX)
   +0x50bc5051))−0x329031fc)`. Kuyruk haritası: 14 slot zaman çizelgesi; son içerik
   dispatch'i 0x106b6767; sonrası YALNIZ [0x10615b6b]+[0x10615b67] (=V402 teorem kapsamı).
   **HÜKÜM: çatlak kuyruk slot-zincirine hapsoldu; tohum kanalı (tohum-girdi+digest+
   akümülatör) elendi; tam atıf orijinal dosya gerektirir.**
2. **fn1 çözüldü — KODDA KDF (Görev 2):** 0x106c4817 = **tembel-isim yükleyicisi**:
   `mov eax,0x37a93a62` (SEED kodda!) + rol/add/xor döngüsü = Y66 formülünün birebir
   uygulaması; 260-bayt çerçeve = isim tamponu; LoadLibraryA IAT'den; **EAX=şifreli
   isim-blob işaretçisi** sözleşmesi. V403'ün "6.175-EIP büyük kod yolu" düzeltildi:
   **%99,2 null-sayfa gezintisi** (0x0'dan 0x2ffe'ye 2-bayt adımlar — RET [ESP]=0'ya döndü);
   gerçek fn1 = 52 EIP. "API çağrısı 0" da düzeltildi: fn1 her senaryoda LoadLibraryA
   çağırdı (arg-tampon 0x2f6f54 hex-döküldü — KDF keystream'i görünür). **fn2 = bağlam-
   kaydı + isim-tablosu yürüyüşü** (0x1055xxxx'te 4.342/9.565 tekil-EIP GERÇEK yürüyüş;
   el-sıkışma bağlamını imaja yazar). **Üçlü-çözücü mimarisi:** SEED sabiti her dosyada 3
   sitede (MOB: fn1/0x107180d9/0x10b7fe35-kopya; SING: 0x1058ed7e/0x10b459c4/0x10b920ea).
3. **İş-listesi = mesaj kuyruğu + SING el-sıkışması (Görev 3):** MOB kasası: [hash2, fn1,
   fn2, taban, 0, 0x800c, **UTF-16 "File corrupted! This program has been manipulated and
   maybe it's infected by a Virus or cracked…"**]. SING (v404s, WLDUMP): [ntdll-işaretçisi,
   0x50000018, …, **0x800c**, taban, **aynı mesaj**] — aile kanıtı; **fn1/fn2 YOK** (fail-path
   durumu; SING OK-yolu hiç yürümedi → devam-fonksiyonları dolmadı); SING doğrudan
   host-VIP'ye atlıyor (EDX=δ_sing 0xf3d98eb0 ✓, ESI=0x1070ec3d).
4. **Orijinal dosya yolları (Görev 4):** MOB: UC indirme id=40993, elitepvpers 5149223
   (106+ sayfa), metin2hub 3096, 4metin.ro t804; SING: elitepvpers 5248669
   ("[RODNIA] Singularity Multihack" — özel-sunucu hilesi, Xenos+F12). **Hepsi CF/kayıt
   kapılı — kumboxtan otomatik erişim engelli; insan oturumu gerekli.**

**Kullanıcı soruları:** (1) retard1 şifreli isimler ÇÖZÜLDÜ — formül+SEED'ler (521/444
isim), bu tur MOB 8/8 + SING 104-aday yeniden doğrulandı, KDF kodda bulundu; (2) Unicorn —
koşular zaten Unicorn'da, üç canlı test birebir; kalan sınırlar DLL-dışı (emülatör
çözemez); (3) MOB formülleri SING'de yürüdü (aile kanıtları); eksik 4 köşe: k_design hedef
kanıtı, SING OK-yol iş-listesi, Δk bayt-atfı, SING tembel-isim fazı erişilemez.

**Düzeltmeler:** V403 "6.175-EIP büyük yol" (null-artefakt) · "API çağrısı 0" (fn1
LoadLibraryA çağırdı) · "hesap-yalnız kod" (fn1 yükleyici, fn2 kayıt+yürüyüş).

### Anlayış payı

MOB ~%99,99+ (kalan: çoklu-slot tasarım evreni — orijinal dosya) · SING ~%98+ (kalan:
k_design hedef kanıtı + OK-yol doldurma — host kodu).

### Turun dersleri (Yontemler'e işlendi)

Y221 ilk-iniş cetveli (kanal katılığı: offline 13/13 + tek doğrulama koşusu) · Y222 senaryo
EIP kümeleri önce kümelendirilir (null-sayfa kırmızı bayrak; 2048/sayfa=sıfır-yürütme
imzası) · Y223 SEED sabitini ara → çözücüleri bul (statik→canlı köprüsü) · Y224 WLDUMP
(el-sıkışmada veri-kasası; dword'ları çoklu-yorumla) · Y225 izleyici hedefini izlemeli
(sayaç 0 ≠ olay yok; ham-bayt dökümü).

### SIRADA: V405

(1) fn2'nin isim-tablosu yürüyüşünün algoritması (4.342/9.565 EIP); (2) SING üçlü-
çözücülerinin haritası (0x1058ed7e — isim-bölgesindeki site); (3) orijinal dosya temini
(5 belgelenen kaynak — insan oturumu); (4) fn1'i 521 envanter adresiyle çağırma süpürmesi
(tembel-isim fazının canlı doğrulaması).

---

# V405 — SVM YORUMLAYICI + IMPORT ÜÇLÜSÜ + %100 CANLI SÜPÜRME (5 Aralık 2026)

**Girdi:** V404 sonrası dört görev (kullanıcı: "full devam") — fn2 algoritması,
SING üçlü-çözücü haritası, orijinal dosya, fn1×521 süpürme.
**Çıktı:** 3 koşu (~28 dk) + statik dalgalar; commit (bu tur push'u).

## BİLGİ AĞACI GÜNCELLEMESİ

### 1. fn2 = SVM yorumlayıcı programı (iz-kanıtlı)
- Giriş: 0x106e4c96 `push 0x6cce46ee; call 0x105590ba` → prolog TÜM yazmaçları
  (ebx, eflags, eax, edi, edx, esi, ebp, ecx, 0) VM yığına iter — canlı 11
  push birebir.
- Çekirdek döngü: opcode=movzx[imleç] (iş-listesi baytları!) → xor anahtar →
  and 0xff → **mov esi,[esi*4+0x10780a9c]** (256×4B anahtar-mutasyon tablosu;
  ikincisi 0x10b46d28/ECX) → shr 8/xor → inc/dec → dispatch (push reg;ret/jmp
  edi). Dur: yığın-sınırı (esp+0x60) / sayaç.
- Görev kaydı: 12 dword [0x106e4c6e..0x106e4c9a] (δ, hash2, user32, VM-yığın-ptr,
  0xce46ee68, çalışma-alanı 0x441ae86c, bayraklar) — EBP alçalan imleç.
- fn2 API ÇAĞIRMAZ; isim-slotu OKUMAZ (isim-oku 0) — "isim-tablosu yürüyüşü"
  düzeltmesi: yürüyüş = denize dağılmış handler-chain yürütmesi.
- İz profilleri: doğal 10.591 insn/4.342 chunk (57×+27×+6×); iş-listesi-EAX
  39.294/9.565 (370× anahtar-çizelgesi).

### 2. Üçlü-çözücü = import üçlüsü (6 zincir uçtan uca)
- {LLA, GMHA, GPA} × {MOB, SING}: MOB-LLA=fn1 0x106c4817 · MOB-GMHA=0x10b7fdf3 ·
  MOB-GPA=0x107180bc · SING-LLA=0x10b45994 · SING-GMHA=0x10b920ba ·
  SING-GPA=0x1058ed5a. Her zincirin kendi `jb → SEED` döngü-kapanışı statik
  kanıtlı; GPA ailesi yığın-argümanlı ([ebp+8]=handle, [ebp+0xc]=isim),
  çerçeve 0x114, prologue'suz VM-thunk.
- SING IAT: LLA=0x105050b8, GMHA=0x105050bc, GPA=0x105050c0 (MOB:
  0x105cd08c/0x105cd090/0x105cd094).

### 3. fn1×521 = %100 (tembel-isim fazı canlı kapandı)
- 521/521 TAM eşleşme; NUL-sonlandırma (xor ZF → je); tablo = enc(isim)+enc(NUL)
  (521/521 dosya-kanıtı); kontrol EAX=0 → TEB keystream ✓; push_ret ile temiz
  dönüş (128-828 insn; EIP 53).
- Gürültü yuvaları da gerçek girdiler (aynı SEED) — ikinci tablo yok.

### 4. Orijinal dosya: +3 yol, hepsi insan oturumu
- singu.space (yapıcı sitesi AKTİF; Discord-kapılı) · lalaker1 ekosistem bağlamı
  · Wayback içeriksiz; 5 klasik kaynak kapalı doğrulandı. 4metin önbelleğinden
  MOB komut yüzeyi (/wallhack /hack F6, auto potting, /attacksel).

## AÇIK SORULAR (V406 gündemi)
1. İşlev-adı yuvaları GPA ile, modül-adı yuvaları GMHA ile canlı
   doğrulanmalı (yuva→çözücü eşlemesi).
2. SING fn1-eşdeğeri (0x10b45994) SING envanteriyle canlı çağrılmalı.
3. [0x106e4c6e] görev kaydını OK-yolda kim OKUYOR? (tüketici avı)
4. Orijinal dosya (singu.space/elitepvpers — insan oturumu) → Δk bayt-atfı.

---

# V406 — ÜÇ ÇÖZÜCÜ CANLI + SING %100 + KAYIT=BAYT-KOD (5 Aralık 2026)

**Girdi:** V405 sonrası dört görev (kullanıcı: "full devam").
**Çıktı:** 4 koşu (~50 dk; 2 iç-düzeltme koşusu) + statik dalgalar; commit (bu tur).

## BİLGİ AĞACI GÜNCELLEMESİ

### 1. Üç çözücü canlı — tablo paylaşımlı
- GMHA gerçek girişi 0x10b7fe01 (55 + junk 81ed + 8bec + 81ec 0401) — V405 tahmini
  düzeltildi (yanlış giriş isim-oku 0 ile ifşa).
- GMHA 521/521 TAM · GPA 53/53 TAM (tabakalı; sahte-çerçeve: EDI=handle 0x10000000,
  [ebp+0xc]=yuva) · LLA 521/521 (v405a) → tablo ÜÇ çözücüde ortak; semantik bölünme
  (18 modül + 503 işlev adı) çağıran tarafında.
- Üç null-kaynak kontrolünün keystream'i özdeş (d6baa514…) — KDF çekirdeği tek.
- GPA null-gezinti artefaktı: thunk prologu atlanınca epilogue dengesiz (~6.144
  adım) — yakalama çağrı anında; ispat sağlam.

### 2. SING fn1-eş 1.172/1.172
- Envanter sıfırdan: tarayıcı MOB 521/521 sağlaması → SING 2.586 aday → uz≥5:
  1.172 yuva (22 modül adı) → download/sing_isim_envanteri.json.
- 0x10b45994 × 1.172 → hepsi TAM; EIP 55; 1.172/1.172 temiz dönüş. v392c
  yapısal-erişilmezlik sınırı AŞILDI.

### 3. Kayıt = SVM bayt-kodu (öz-değiştiren)
- Statik xref 0 (packed+unpacked); doğal fazda tek okuyucu 0x10721d6d =
  yorumlayıcı fetch'i (xor ecx; tablo 0x1075d7e0 — üçüncü tablo), bayt-bayt,
  16-talimat aralığı; senaryo fazında yalnız fn2'nin geri-okuması.
- [0x106e4c6e..0x106e4c9a] = fn2 giriş bölgesi = VM PROGRAM bayt-kodu; fn2'nin
  yazımı bağlamı programın kendisine gömer; tüketici = yorumlayıcı.
- MIMARI ÖLÇEK: 8b 34 b5 deseni → 101 dispatch sitesi × 101 farklı tablo (≥101 alt
  sınır; V393 1.346-çözücü ile tutarlı).

### 4. Orijinal dosya
- singu.space/downloads yok; CF duvarları sürüyor; yeni ayna yok; metin2hub
  önbelleği MOB özellik listesi verdi (Auto Login/Revive, WaitHit) — insan oturumu
  sınırı değişmedi.

## AÇIK SORULAR (V407 gündemi)
1. 101 tablonun anahtar-varyant sınıflandırması (EDX/ECX/EBX) + sabitlerin rolü.
2. SING GMHA/GPA eşdeğerlerinin canlı süpürmesi (0x10b920ba / 0x1058ed5a).
3. Kayıt-bayt-kodunun deşifresi (0x10721d6d yürüyüşünü izleyip opcode dizisi).
4. Orijinal dosya (insan oturumu) → Δk bayt-atfı.

---

# V407 — TEK MASTER: MASKELİ CRC-32 · 161-BÖLGE HARİTASI · SING ÜÇLÜSÜ CANLI

## 1. Tablo mimarisi (Görev 1 — V406 revizyonu)
- Desen-ailesi taraması: MOB 223 ham site → 200 CRC ailesi (100 .retard1 + 100
  .retard0); SING 202 (101+100+1). V406'nın 101 sayımı tek kodlamanın alt kümesiydi.
- TEK MASTER KANUNU: tüm tablo çiftleri XOR-delta ilişkili (780/780); normalize
  S[i]^S[0] sonrası BİREBİR aynı master = STANDART CRC-32 TABLOSU (poli
  0xEDB88320, 256/256). MOB master == SING master.
- S[0]-KANUNU: tüketicideki `xor KEY, sabit` sabiti == tablo[0] (maske) —
  MOB 90/90 + SING 70/70 %100; runtime'da maske iptal → her site saf CRC-32:
  c'=(c>>8)^CRC32[(b^c)&0xff], c0=0, sonuç=~c = zlib.crc32(veri, 0xFFFFFFFF).
- Anahtar yazmaçlar: EAX/ECX/EDX (EBX 1 istisna); imleç: EAX/ECX/EDX.
- CRC-dışı kalıntılar: MOB 22 gerçek veri/switch tablosu; SING 2 ikiz-yanılsama
  (0x1097fc8a — .UzA0/.UzA2 aynı baytlar) + 1 adres tablosu.

## 2. Kayıt desifresi (Görev 3)
- 0x10721d6d = CRC-32 BÜTÜNLÜK döngüsü (dispatch değil): canlı 31/31 bölge
  zincir-TAM; depolanan değer zlib ile birebir.
- 161-bölge bütünlük haritası (CRCWRITE kanalı): sonuçlar [0x2f7b58]'e tek-tek;
  .retard1 + PE-başlığı; bölge-sonları yazma anındaki EAX'tan okundu.
- KAYIT-BÖLGESİ: [0x106e453e, 0x106f6d89) = 75.852 bayt (fn2 girişi + 12-dword
  kayıt + 75KB çevre), CRC=0x06b4bc93, #110.9-112.1M. V406'nın "64 bayt"ı OKP
  pencere boyuydu.
- YENİ — GERÇEK SVM AKIŞI: [0x106ea6aa, 0x106ea829) — 76×(dword,bayt) kaydı,
  77 tekil polimorfik EIP zinciri, taşima-cebirsli deşifre (dword: xor ebx; ror 1;
  sub 0x31b03663 / bayt: xor bl; ror al,1; …), İKİ ÖZDEŞ geçiş (deşifre değil
  çift-okuma). EBP +4/kayıt (VM çerçeveleri). Tam deşifre V408'de (xor-anı EBX
  kanalı gerekiyor).

## 3. SING üç-çözücü canlı (Görev 2)
- Giriş düzeltmesi KOŞUDAN ÖNCE: GMHA-eş 0x10b920ba→**0x10b920b6** (Y240);
  GPA-eş 0x1058ed5a ✓ (`mov eax,0x343c3dc2` SING SEED).
- v407s (δ_sing ✓, 1.313 senaryo): GMHA-eş **1.172/1.172** · GPA-eş **118/118**
  · fn1-eş sağlama **20/20** — 1.313/1.313 temiz dönüş.
- fn1es-ctrl ≡ gmhaes-ctrl keystream (c2850a14…) — SING'de de tek KDF + ortak
  tablo; gpaes-ctrl arg0=MZ ✓.

## 4. Orijinal dosya (Görev 4)
- Tüm duvarlar sürüyor (UC JS / elitepvpers CF / metin2hub CF / Discord-kapılı);
  2026 YouTube aynaları mobware değil. İnsan oturumu sınırı değişmedi.

## DERSLER (Y236-Y242)
Y236 tek-master testi · Y237 dispatch-CRC ayrımı (lookup sonucunun akıbeti) ·
Y238 EIP-eşleşmeli kanal + insn-pencere · Y239 sonuç-yazma = bölge haritası ·
Y240 prolog doğrulaması koşu-öncesi · Y241 pencere kanalı olguyu değil pencereyi
raporlar · Y242 çift-geçiş aynı-değer testi.

## AÇIK SORULAR (V408 gündemi)
1. SVM akışı [0x106ea6aa+) tam deşifresi: (dword,bayt) semantiği + xor-anı EBX
   kanalı + 77 zincirin çözücü-ailesiyle eşlemesi.
2. 161 CRC sonucunun tüketimi: karşılaştırma noktası + Δk bağlantısı.
3. SING CRC-bölge haritası (MOB'un 161'inin karşılığı).
4. Orijinal dosya (insan oturumu) → Δk bayt-atfı.

---

# V408 — SVM AKIŞI TAM DEŞİFRE · (bayt,dword) VM DİLİ · CRC→VM VERİ-AKIŞI KAPANDI · SING CRC ERKEN-FAZ (5 Aralık 2026)

**Koşular:** v408k (determinizm kanıtı; IZP pencere-dışı — Y248) + v408k2
(IZP 270 tetik × 48 talimat = 7.654 iz; 892 olay) + v408s (SING 141.6M,
7.120 fetch) + v408s2 (SING 156M, el-sıkışma-sonrası faz).

## 1. SVM akışının TAM DEŞİFRESİ (Görev 1 — KAPANDI)

**Zincir yapısı (77 okuyucu EIP → 17 formül ailesi):**
jmp-takipli sembolik çözüm (Y243) — junk (hedef-dışı) ele, sayıları iki
biçimde ayrıştır, tek-operand işlemleri dahil et. Ortak sema:
`oku → ilerle → xor hedef,EBX/BL → dönüşümler → anahtar-güncelleme
(xor EBX/BL,decoded) → add ESI,decoded (geçiş) VEYA mov [ebp],r (değer)
→ jmp ESI`.

**(bayt,dword) VM dili (Y244/Y249):** her adım = bayt-okuyucu zinciri
(bayt çöz → k^=bayt → [ebp] geri oku → EDX) + köprülü dword-okuyucu
(dword çöz → k^=dword → ESI+=dec [geçiş] veya [ebp]'ye yaz [değer]).
bayt/4 = [esp+...] hedef slot (0-15, 58/58 %100); dword geçiş tipiyse
bağlı-liste dispatch (ESI zinciri 154/155), değer tipiyse VM-yığını yazımı.

**Anahtar:** EBX kalıcı (mov ebx,imm YOK — 77 zincirde kanıt); her adımda
bayt VE dword ile XOR'lanır; okuma-anı EBX = xor-anı EBX (zincir içi
değişim yok) — V407'nin 'zamanlama kayması' teşhisi formül-karışım
artefaktıymış (tek formül 77 aileye uygulanmıştı).

**Kanıtlar:** IZP izlerinden formülden-bağımsız kesin değerler (talimat-öncesi
kayıt + sonraki-satır kuralı): vm_yazin 58/58 · ESI zinciri 154/155 ·
anahtar-güncelleme 270 olay ΔXOR=decoded · iki-geçiş determinizmi 135/135 ·
offline bayt formülleri %100.

**V377 eşlemesi:** VIP-decoder (1.346 mutasyon, advance-by-decoded +
anahtar-XOR) ailesinin İKİ-KANALLI genişletmesi: işaretçi ESI, dispatch
jmp esi, + bayt-slot kanalı + [ebp]/[esp+slot] tüketicileri.

**Rekonstrüksiyon:** 102 adımlık SVM programı (slot, dword, ESI-Δ, taşınan
EDX) — v408_svm_programi.json.

## 2. 161 CRC sonucunun tüketimi (Görev 2 — KAPANDI)

- **119/119** pencere-içi CRC yazımı **+24 insn** sonra [ebp]'den geri
  okunuyor: 0x105f1b25 `mov edx,[ebp]; lea ebp,[ebp+4]` (Y247).
- 38 eşleşmeyenin tamamı rolling-düşüş (yazım #10.8M öncesi) — gerçek
  eşleşme %100.
- **[0x2f7b58] = SVM EBP-yığın zincirinin SON halkası:** SVM çerçevesi
  0x2f7b2c'den +4 adımlarla CRC slotuna ulaşır; CRC değeri EDX ile veri
  akışına taşınır → [esp+slot] yazımı.
- Slot çok-amaçlı (10.163 okuma: imaj-adres 2.637/küçük 2.254/diğer 5.263);
  taşınan değerler 0x0X0080XX protokol ailesi + küçük tamsayılar.
- **Δk bağlantısı:** CRC bütünlük sonuçları SVM veri-akışına girer —
  dosya-bütünlük kapısı ile el-sıkışma/verdict arasındaki köprü SVM
  adımları üzerinden (program JSON'undan izlenebilir).

## 3. SING CRC-bölge haritası (Görev 3 — erken faz + v408s2)

v408s (70 fetch-EIP dinleme): 7.120 fetch / 5 aktif EIP
(0x10ac678a 2.878 · 0x10ad8ca4 1.319 · 0x1076e177 1.277 · 0x10b55bbe 1.251 ·
0x10525e4c 395); erken faz (0-10M) yalnız 1.048 — MOB'un 161-bölge
süpürme düzeni SING'de el-sıkışma (#141.3M) sonrasına kaymış; v408s2
(156M) el-sıkışma-sonrası 14.4M insn'i tarar.

## 4. Orijinal dosya (Görev 4)

YENİ KAYNAK: metin2resources.com thread 762 (İtalyanca forum, 30 Temmuz
2025) — 'mobware-v3-loader.exe' + 'mobware-external' dağıtımı; indirme
kayıt-gizli. Diğer duvarlar sürüyor. İnsan oturumu hedef listesi +1.

## DERSLER (Y243-Y249)
Y243 jmp-takipli sembolik zincir çözümü · Y244 iz-pencere kanalı (talimat-öncesi
kayıt + sonraki-satır) · Y245 yazmaç-evrimi çapraz-kanıtı · Y246 semantik
oracı (bilinen-delta ile formül düzeltme) · Y247 çok-amaçlı slot ayrımı
(yazım→okuma zinciri) · Y248 pencere-dışı-bölge dersı (determinizm kontrolü) ·
Y249 çift-kanal kayıt semantiği ((bayt,dword) adım yapısı).

## AÇIK SORULAR (V409 gündemi)
1. SVM programının ÜST-DÜZEY semantiği: 102 adımın opcode-anlamları (slot
   desenleri + taşınan değerlerin VM durum makinesindeki rolleri).
2. SING süpürme düzeni: v408s2 el-sıkışma-sonrası CRC haritası + SING'in
   kendi SVM akışı (MOB aynası [0x106ea6aa+ bölgesinin SING karşılığı).
3. Orijinal dosya: metin2resources.com kayıt-gizli indirme (insan oturumu).
4. Δk tam bayt-atfı (orijinal dosyaya bağlı).

# V409 — SVM = KALICI ÇEKİRDEK YORUMLAYICI · 22+43 AKIŞ AİLESİ · CRC MOTORU TAM ÇÖZÜM · SING AYNI VM DİLİ (5 Aralık 2026)

## 1. Mimari hüküm değişikliği (Görev 1)

SVM bootloader DEĞİL — DLL'in KALICI ÇEKİRDEK YORUMLAYICISI. Kanıt: aynı
polimorfik zincir düğümleri (0x1074b147, 0x10b69a8a, 0x105f1b25, 0x1075038f)
erken fazda (#406k-556k) VE geç fazda (#10.8M-112.9M) çerçeveyi okuyor;
[0x2f7b58] geç fazda 10.163 okuma. MOB'un 'SVM fazı' aslında 22 akış-segmenti
(1.369 çift, 13 alt-program: S1 51×2, S2==S4 61, S6 50×2, S12 49×2, S15
184…) + ŞİFRELİ TANIMLAYICI-AKIŞI [0x106f10dc, 0x106f14cd). V408'in 102
adımlık programı = S1'in iki geçişi (51+51) — adım 50==101 tekrarının çözümü.
Akışlar STATİK dosyada (120/120 bayt birebir).

## 2. CRC motoru + orkestrasyon (Görev 1/4)

Motor talimat-talimat: 0x10721d6d movzx esi,byte[eax] → xor esi,ecx →
and esi,0xff → 0x10721d7f mov esi,[esi*4+0x1075d7e0] (MASKED) → 0x105813c2
shr ecx,8 → xor ecx,esi → xor ecx,0x23824eda (maske=tablo[0], S[0]-yasası
canlı) → dec edx → 0x106141d9 jne. Tablo-okuyucu EIP bölgeye göre değişir
(bölge-1 0x105813c2, 2+ 0x10721d7f). TANIMLAYICI-AKIŞI KANUNU: bölge
listesi de (bayt,dword) VM diliyle işlenir — bölge geçişinde VM tanımlayıcı
baytını çözer, anahtarı günceller, slot'a yazar, motoru çağırır (#880,012-56
dökümü). S13 ile 2.364-B CRC geçidi SIRALI (iç içe değil).

## 3. SING aynı VM yazılımı (Görev 2)

SING'in kendi SVM'i: 6.509 adım / 5.684 çift / 43 alt-akış / 6 makro-segment
(#150k-1.47M+). Slot-değer sözlüğü MOB'la 23 ORTAK değer (0x200800a/
0x3008016 protokol, 0x2f7fa4/0x2f7fc4 AYNI yığın adresleri, 0x1db0/0x1db1,
0x46/0x82/0x86…) — aynı yazılım. EBP çerçevesi 21 konum her ikisinde (MOB
0x2f7b24+ / SING 0x2f78c4+). Fark: SING 83.001-okumalı dev bütünlük geçidi
(0x106ff6a6+0x10b44055, tablo 0x10563f3c) akışlarla döngüsel-iç içe; MOB
sıralı. Geçitler: 560 (#154k) · 1048 (#184k) · 2424 (#451k) · 83K (#535k+).

## 4. Dal haritası (Görev 4)

Tam akış kısmında (156.925 iz kaydı): 19.603 jmp-imm · 3.289 koşullu-ALINDI
· 1.587 ret · 808 dispatch (jmp esi×608/edi×146/ebp×54, 145 benzersiz EIP) ·
3 düşüş. Tek koşullu aile: döngü-devam (ja ×636 ana döngü — cmp ebp,0x2f7ac4
alt-sınır, EBP aşağı yürür; jne ×2.363 CRC geçidi). VERİ-BAĞIMLI KARAR DALI
YOK — V402 cmp-dışı yasası tüm VM geneline genişledi: karar değerlerde.
Yazmaç-etkisi çapraz doğrulaması: 7.565/7.650 (%98,9) statik=canlı.

## 5. Orijinal dosya (Görev 3)

metin2resources thread 762 TAM OKUNDU: 'HACK METIN2 GAMEFORGE SERVERS',
RESOURCES HUB, 30 Tem 2025, çok-dilli (EN/IT/ES/AR); maps_points.zip +
mobware-external/mobware-v3-loader.exe (YÖNETİCİ, DLL adı sabit); indirme
kayıt-gizli. Kullanıcı raporu: yükleyici penceresi 'Mobware by back' (yazar
imzası: back). YENİ kaynaklar: inforge 615742 (CF; özellikler: WaitHack,
AutoPickup, Radar, GM Detector, SpeedHack, Auto Login) · cheatglobal 47913
(CF, 151 sayfa, v3-EOL) · v2.mobwa.re (CF — yazarın MOBWARE++ v2 alan adı) ·
UC id=40993 'mobware-metin2.dll'.

## DERSLER (Y250-Y256)
Y250 tam-faz akış haritası (bitişiklik testi + polimorfik-okuyucu) · Y251
ikiz-geçiş ayrımı (tekrar=döngü değil yeniden-okuma) · Y252 hariç-tutma EIP
kümesi tamlığı (tablo-okuyucu dersi) · Y253 yazmaç-etkisi çapraz doğrulaması
(statik=canlı) · Y254 sözlük-kesişimi aynı-yazılım testi (0x2f7fa4 yığın
adresi birebir!) · Y255 tanımlayıcı-akışı kanunu (operand kaynakları da
akıştır) · Y256 kanal-sınırı yapılandırması (IZPMAX + kapasite planı).

## AÇIK SORULAR (V410 gündemi)
1. 13 alt-programın İŞ-anlamları: slot+çerçeve etkisi ne kuruyor (CRC çağrı
   hazırlığı / iş-listesi büyüsü / protokol paketi)? S2==S4 şablon eşitliği.
2. Bölge-161-sonrası tüketici: budget ~45M — süpürme bitince (≈#42M) VM ne
   yapar (geç-faz köprüsünün başlangıcı)?
3. SING akış-semantiği segment-segment (MOB S-haritası muadili) + SING
   tanımlayıcı-akışı arayışı.
4. Orijinal dosya (insan oturumu) → Δk tam bayt-atfı.

# V410 — SÜPÜRME 197 BÖLGEDE KAPANDI · 3-MOTOR KASKAD · LEHÇE-BAĞIMSIZ GRAMER · SING DÜZELTMESİ (5 Aralık 2026)

## 1. Süpürme tamamen kapandı (Görev 2)
"161 bölge" bütçe artefaktıydı: 197 bölge (son yazım #120,489,889; ardından
7.6M talimat sıfır). "62.6M boşluk" = ~4.17M baytlık TEK dev CRC bölgesi
(halka-sondası kanıtı: motor-1 #44.88M'de kesintisiz). Süpürme-sonrası faz =
ÇOKLU-MOTOR KASKADI: IAT patlamaları (#110.16M 24-slot, #120.55M LoadLibraryA,
#127.48M, #128.03M) + motor-2 (tablo 0x10780a9c, maske 0x3c791347) + motor-3
(tablo 0x10572628, maske 0x6426319e, geri-sayaç, #128M'de baskın). Üç motor da
aynı master tablo (S[0] yasası + master⊕maske türetmesi üçünde doğrulandı).

## 2. Alt-program iş-anlamları: ÇAĞRI-ÇERÇEVESİ KURUCULARI (Görev 1)
13 alt-programın işi = 16-slot argüman alanı [esp+0..0x40] kurmak. Kanıtlı
vakalar: S13 = CRC-geçit çağrısı (slot5+slot0←0x93c=2364 BİREBİR geçit
uzunluğu; slot6←0x10747efb; sonuç slot15←0x835c2f9b); S15 = bölge-1 çağrısı
(son adım slot15←0x105d9984; slot7←0xba42e463 = bölge-1'in hesaplanan CRC'si
HESAPTAN ÖNCE = GÖMÜLÜ BEKLENEN-CRC). S2==S4 ÇÜRÜTÜLDÜ; doğru yasa: çift-geçiş
aileleri = aynı program + farklı veri.

## 3. Lehçe-bağımsız gramer → 1.475 adım (Görev 1)
Yazmaç-rol dönüşümü keşfedildi (S0/S5: EBP=akış, ESI=çerçeve, EDI=zincir;
S14: EDI=akış, ESI=akümülatör). Evrensel sinyal: xor ebx,REG anahtar-güncellemesi
= çözülmüş değer. S0/S5/S14/S3/S8 kurtarıldı (1.103→1.475 adım); V409'un
"S3/S8 slot-yazım YOK" düzeltildi (gramer artefaktı).

## 4. SING düzeltmesi + tanımlayıcı adayı (Görev 3)
SING slot haritası düzeltildi (V409 EAX-indeks hatası: 3.725/3.725 yazım
16-slot alanında; MOB değer sözlüğü). Tanımlayıcı-akışı ADAYI: [0x10ae344f,
0x10ae35d1) = 76 (dword,byte) çifti × 3 tam geçiş, geçitlerle iç içe; ikinci
aday 0x10603f6a+ (328 çift). SING akış yönü = MOB'un aynası (aşağı-yürüyen).

## 5. Orijinal dosya (Görev 4)
YENİ: Joe Sandbox 1413717 (metin2-mobware-v3.dll tam analizi — insan-oturum
hedefi). ".back" elitepvpers'te yeniden doğrulandı; metin2hub 3096 özellik
güncellemeleri (Auto Revive vb.). İndirmeler hâlâ insan-oturumu gerektiriyor.

## DERSLER (Y257-Y262)
Y257 lehçe-bağımsız gramer (anahtar-güncellemesi evrensel sinyal; zorunlu
yan-etkiye kur) · Y258 bütçe-artefaktı yasası (son-olay ≈ bütçe-sonu ise toplam
şüpheli; ikinci koşu + sessizlik kanıtı) · Y259 indeks-yazmaç doğrulaması
(lehçe-varsayımı taşıyan kayıt şemaları) · Y260 halka-sondası (bilinmeyen fazın
kod kimliği: bütçeyi fazın içine bitir) · Y261 kardeş-motor türetme (master⊕maske
= aile üyelik kartı) · Y262 aynı-program-farklı-veri testi (gövde ∪ çözüm-akışı
= kimlik; değerler kimlik değildir).

## AÇIK SORULAR (V411 gündemi)
1. Motor-2/3 bölge listeleri + sonuç hedefleri (CRCFETCH + CRCWRITE2 kanalları).
2. Beklenen-CRC envanteri: akışlara gömülü 32-bit değerler ↔ 197 hesaplanan
   CRC çapraz eşlemesi (0xba42e463 kalıbı geneller mi?).
3. SING tanımlayıcı adayı [0x10ae344f+) semantiği (bölge tanımlayıcısı mu /
   anahtar çizelgesi mi).
4. Dev bölgenin kesin [başlangıç,bitiş) sınırları (~4.17M bayt).
5. Orijinal dosya insan oturumu: Joe Sandbox 1413717 + metin2resources →
   Δk tam bayt-atfı.

---

# V411 — TAM YAŞAM DÖNGÜSÜ + 197/197 BÖLGE + KASKAD KAPANIŞI

## 0. Turun özeti
Beş görev KAPANDI: (1) kaskad haritası; (2) beklenen-CRC envanteri 197/197;
(3) SING tanımlayıcı semantiği; (4) dev bölge sınırları; (5) orijinal dosya
hazırlığı. Dört koşu (k1 145M-bütçe → DOĞAL BİTİŞ #128,178,817 · k2 29.45M ·
k3 122.7M · s1 SING 5M — toplam 283.1M talimat) + statik dalgalar.

## 1. Tam yaşam döngüsü (tarihi ilk)
MOB emülasyonu ilk kez kendi sonuna ulaştı: giriş → SVM → 197-bölge süpürme →
kaskad (SONLU 7.69M insn) → LoadLibraryA → MessageBoxW "File corrupted!"
(#128,141,565) → FreeLibrary → ret @0x10b52517 (#128,178,817). Bütçe 145M
hiç gerekmedi — DLL kendisi bitti.

## 2. Kaskad = 2 son VM-kod kontrolü (V410 düzeltmesi)
Motorlar yalnız son 54k talimatta: M3 [0x10719ff1,0x1071a666) 1.653 B →
[0x2f7104] (EIP 0x1060b35b); M2 [0x10b8281f,0x10b82942) 291 B → [0x2f70f8]
(0x10700585). Kalan 7.6M = VM/İAT/ortam işi (anti-sandbox sorguları dahil).
Statik CRC'ler yakalanan sonuçlarla birebir.

## 3. Üç motor formülü kapandı
CRC-32 (standart tablo) · init=0 · final=not(^FF). M1: durum ECX, tablo
0x1075d7e0 (maske 0x23824eda). M2: EDX/EAX/ECX, 0x10780a9c (0x3c791347).
M3: EDX/ECX/EAX, 0x10572628 (0x6426319e). SING: EAX, 0x10bc4210 (0x384a30e7).
Tek-adım kanıtı bölge-83: son okuma ECX + son bayt → yazım değeri birebir.

## 4. Bölge envanteri: 197/197 + gömülü beklenen 197/197
Her bölge [başl,son) CRC-kanıtlı (192 statik + 5 PE-başlık: DOS başlığı 28 B,
PE imza 152 B, sözlük dilimleri 32/64 B — bölge-138 yükleyici-yamalı runtime
başlıkla). Toplam 7.011.992 B (imajın %55,8'i). Uçlar: 1 bayt (bölge-2) ↔
3.910.883 B (bölge-84). Zamanlama modeli: 35.750 + boyut×16 + 3.800 (ortanca
hata %0,03) → erken yazımlar motor-öncesi = GÖMÜLÜ. Karşılaştırma okumaları:
[0x2f7b58]@0x105f1b25 vs [0x2f7a80]@0x106b6122/0x10bf92a1.

## 5. Dev bölge + M1 tablosu
[0x1078a33b, 0x10b4501e) = 3.910.883 B (başlangıç: yazım#83 sonrası ilk okuma;
bitiş: eax@#84). Statik CRC = 0x389ecd08 birebir. M1 maskeli tablo = 0x1075d7e0
("üçüncü anahtar tablosu" = M1'in CRC tablosu).

## 6. SING: tanımlayıcı = bölge listesi + motor ailede
[0x10ae344f+) 76-77 çift = bölge tanımlayıcı akışı (kanıtlar: şifreli statik;
akış işaretçisi slotu; 4 bölge-başı birebir eşleşme; (başl,son) çiftleri).
SING süpürmesi 5M pencerede: 16 bölge / 226.347 B. Motor: 0x1076e177 /
0x10bc4210 / 0x384a30e7.

## 7. Orkestrasyon deseni
Motor çıkışları: sonuç-yaz + `lea REG,[REG-4]` + `mov ecx,[REG]` +
`xor ecx,ebx` — aşağı-yürüyen şifreli parametre listesi, kalıcı EBX anahtarı
(0xef340745 süpürme · 0x24e40777 M2 · 0xf3faa6e0 M3). SING aynası ile
çapraz-DLL mimari yasası.

## 8. "File corrupted!" kapısı
Tam metin yakalandı (#128,141,565). Süpürme 197/197 geçti → başarısız kontrol
süpürme-dışı (adaylar: sahte LoadLibraryA modülü, GetModuleFileNameW yolu,
GetUserObjectInformationW, M2/M3 beklenenleri) — V412.

## DERSLER (Y263-Y268)
Y263 VA→ofset bölüm-eşleme (RAW-düzen dökümler; disasm çöpü = eşleme şüphesi)
· Y264 tek-adım motor kanıtı (son okuma durumu + bir güncelleme = formül)
· Y265 prep-motor-sarmalama zamanlama modeli (erken yazımın kökeni kanıtı)
· Y266 beklenen-değer envanteri (pencere taraması + statik çifte doğrulama)
· Y267 aşağı-yürüyen şifreli parametre listesi (orkestrasyon çıkış yolunda)
· Y268 doğal-bitiş yakalama (epilogue + API sırası + crash=None üçlüsü).

## AÇIK SORULAR (V412 gündemi)
1. File-corrupted tetikleyicisi (süpürme-dışı hangi kontrol? #128.12M-128.14M).
2. M2/M3 parametre-liste girdi formatı + liste-sonu davranışı.
3. SING tam bölge listesi (30M+ koşu; ikinci aday 0x10603f6a+ birleşmesi).
4. Tanımlayıcı akış şifresi → bölge listesi + beklenen-CRC'lerin STATİK üretimi.
5. Orijinal dosya insan oturumu (Joe Sandbox 1413717 + metin2resources) → Δk.

---

# V412 (6 Aralık 2026) — Tetikleyici VM-Seviyeye Daraltıldı · SING Süpürmesi %93

## Ne Kapandı
1. **M2/M3 GEÇTİ (toplamlar 0x100000000→0)** — girdiler beklenen CRC'nin tümleyeni;
   ADD-biriktirici deseni çözüldü. Tetikleyici M2/M3 değil.
2. **LoadLibraryA = "user32.dll"** — mesaj makinesi (MZ/PE/ihracat-karma yürüyüşü
   izlendi, MessageBoxW 0x77a02bc0 bulundu). Kontrol hipotezi elendi.
3. **Karar native kodda YOK** — 20.765 talimat tam yazmaç izi: yalnız döngü-
   korumaları → hüküm kaskad VM fazında (7.6M talimat bayt-kodu).
4. **Tanımlayıcı akışı = ilk 9 bölgenin hazırlık bayt-kodu** (uç +0x3f1 birebir;
   ~30 fetch-site çifti; sabitler [0x106f0d97]/[0x106f0f5b]) — V410 modeli düzeltildi.
5. **M2/M3 parametre-liste yapısı**: xor-EBX aşağı-yürüyen akışlar; liste-sonu =
   ADD toplamı 0 (geçiş sinyali).
6. **SING süpürmesi**: 32 kesintisiz bölge + DEV ~3.4M bayt (#9.2M-#63.7M) +
   73+ faz → imajın ~%93'ü süpürüldü (s3 = doğal bitiş koşusu).
7. Ortam hipotezleri (TSC/YOL/WOW64/WSF) arşiv + tur kanıtıyla ELENDİ.

## Tamamlanma (iki katman)
- Koruma/loader tarafı: MOB ~%99,999 · SING ~%99,0+
- TAM-RE (payload dahil): MOB %73,8 · SING %61,7 · GENEL ~%69
- En büyük açık: post-OEP payload (%23 ağırlık, %0) — bypass = V413 hedefi.

## V413 Önerisi
(1) Kaskad VM-programı deşifresi → hüküm kaynağı + bypass; (2) post-OEP kapısı;
(3) SING tam liste CRC-kanıtlı; (4) bölge 10-197 parametre kaynakları;
(5) orijinal dosya insan-oturumu.

# V413 (6 Aralık 2026) — SING 197 Bölge Kanıtlandı · Gizemli Fazın VM Mimarisi · TSC Elendi

## Ne Kapandı
1. **SING tam bölge listesi (Görev 3) — TARİHİ İLK:** 197 bölge CRC-kanıtlı;
   birleşim 7.273.450 B = runtime imajın %99,90'ı; dev bölge 3.208.589 B kesin;
   s1 çapraz 31/31. **MOB da 197 — aile bölge-sayısı yasası.**
2. **Gizemli fazın VM mimarisi (Görev 1):** üç paralel (dword,byte) akış bankası
   (A 310 kayıt / B / C / D) + ~20 küçük segment; ESP=akış imleci (site-bazlı
   yazmaç-rol takası!); testere-dişi döngü [390,1537)×127 yürüyüş; döngüde
   bellek-ADD yok; akışlar süpürülen bölge-15'in içi (CRC'lenip çalıştırılıyor).
3. **TSC hükümden bağımsız (Görev 2 adımı):** üç çarpan (0.75/4/8) üç farklı
   yol-ofleti ama hüküm aynı — yol-oflet okuması TSC-tüketim yerlerini
   haritaladı (SVM + M3 penceresi + mesaj makinesi).
4. **MOB param tablosu (Görev 4 yapısal):** [0x10741180, 0x10741310) 400B
   şifreli; dev bölge yürüyüşü 3.910.883 B #29.4M-#91.9M; tabanlar düz-metin 0/197.

## Kanıt Zinciri (yeni dersler Y274-Y280)
- Y274 koşan-CRC uzunluk çözümü (taban+CRC+imaj+formül → uzunluk)
- Y275 aile-sabiti doğrulaması (197=197)
- Y276 TSC çarpan diferansiyeli (oflet stabilizasyon okuması)
- Y277 yazmaç-rol takası (etkin-adres zorunluluğu)
- Y278 testere-dişi imleç analizi (döngü yapısı oku-pencereden)
- Y279 sandbox-yenilenmesi kurtarma protokolü
- Y280 bütçe-farklı sayfa-harita diferansiyeli

## Tamamlanma (V412 → V413)
- MOB %73,8 → **%74,6** · SING %63,6 → **%65,1** · GENEL ~%69,7 → **%70,0**
- En büyük açık: post-OEP payload (~%23) — kapı = hüküm kaynağı çözümü.

## V414 Önerisi
1. k5 izinden VM adım dizisinin tam çözümü → hüküm karşılaştırması kimliği
   (değer-akışı semantiği; ADD-biriktirici dışı).
2. Bypass: tutarlı-durum üretimi (Y59 konum-diverjans dersi: tek-değer
   zorlama çöker; akış kayıt çözümünden tasarım-değerleri türet).
3. Param tablosu [0x10741180+) kayıt-çözümü → 197 bölgenin statik üretimi.
4. SING kapı-öncesi karar zinciri (NtRaiseHardError'ı besleyen yuva).
5. Orijinal dosya insan-oturumu (Joe 403 devam).

---

## V414 — HÜKÜM KAPANDI + BYPASS ÇALIŞTI + TABLO DÜZELTMESİ (2026-12-06)

**Koşular:** k1 hüküm-penceresi tam izi (91.565 satır, #128.05M-#128.14M) ·
k2 param-tablosu fetch izi (OKP 27.885 + IZP 400k) · s3 SING kapı-öncesi izi
(207.785 satır) · k4 Δk-bypass (mesajsız bitiş!) · s4 SING-bypass aynası.

1. **Hüküm kaynağı KAPANDI:** yürüyüş (reset 0x10615fe0 + 360 saf-XOR,
   formül birebir) → motor_3 (statik-CRC birebir) → zincir (w statik sabit;
   sahte-cmp; gerçek tüketim add ebp,ecx) → FAIL iniş 0x106da258. Δk=
   0x8a231d78 = çatlak imzası (akış bölge-136 içinde, CRC yeniden-imzalı).
2. **Bypass ÇALIŞTI (k4):** EBX^=Δk @#128,066,700 → cmp doğal geçti (ECX=
   0x5c454bb9) → iniş 0x042bb869 el-sıkışma → **"File corrupted!" YOK**.
   Post-el-sıkışma: ret→NULL→sıfır-kayma → DLL-dışı tek-yönlü çıkış kanıtı.
3. **Param tablosu düzeltmesi:** 400B = SABİT bölge-geçiş dispatch programı
   (80×5B; 198 özdeş yürüyüş; crc_write→+20.697→yürüyüş 196/196). İlk kayıt
   decode: anahtar=imleç; ror1/sub/bswap/dec borusu. Bölge parametreleri
   yürüyüş-sonrası makinede VM-yuvalarından.
4. **SING kapı anatomisi + AMPİRİK BYPASS (s4):** k=0x8128c1fc; boru
   +0x3e3939ae/^0x1c005f1f/+0x69c66569/rol24; doğal iniş 0x10a9ce68→
   NtRaiseHardError; s4: EBX→0x0702c7c1, delta 0xf3d98eb0, **el-sıkışma
   0x042bb869 @#141,307,707 (v403s öngörüsü birebir)**, NtRaiseHardError HİÇ
   OLMADI; post-el-sıkışma SEH-devamı 1,67M talimat → tavan SING için de kanıtlı.
5. **İz format düzeltmesi:** sütunlar ...EDI, ESP, EBP (v413_6a tersdi) →
   EBP=VIP. Determinizm 5. kez. Joe 5. kez 403.

## Kanıt Zinciri (yeni dersler Y281-Y286)
- Y281 yürüyüş-formülü yeniden-oynatım kanıtı
- Y282 güvenli-pencere bypass kanıtı
- Y283 post-el-sıkışma NULL-yorumu (ret hedefi + sıfır-kayma)
- Y284 sabit-program tanısı (giriş-durumu özdeşliği)
- Y285 sabit-ofset olay-zincirlemesi (+20.697, 196/196)
- Y286 iz sütun etiketlerinin kaynak-doğrulaması

## Tamamlanma (V413 → V414)
- MOB %74,6 → **%78,2** · SING %65,1 → **%67,1** · GENEL %70,0 → **%73,8**
- Katman-1 (koruma): MOB ~%100 · SING ~%99,5 — DLL-taraflı RE tavanına ulaşıldı.
- En büyük kalan: post-OEP payload (~%18 etkin) — YAPISAL: host EXE + oyun
  süreci gerekli (k4 NULL-dönüş kanıtı + Y157).

## V415 Önerisi
1. Δk bayt-atfüzyonu — tam-bilgili MITM (v414_1b'nin 361 delta kaydıyla).
2. Geçiş programının 80 kayıt tam devirtü + parametre üretim makinesi.
4. Host EXE / orijinal dosya insan-oturumu (Joe 1413717).
5. v413_6a sütun düzeltmesinin türev analizlere uygulanması.

---

# V415 — Δk BAYT-ATFÜZYONU (MOTOR SERTİFİKALI) + GEÇİŞ PROGRAMI DEVİRTÜ + MİKROSKOPİK MAKİNE ANATOMİSİ

**Tarih:** 6 Aralık 2026 · **Önceki:** V414 (GitHub 7c45fb7..91697ec)

## Turun Ana Bulguları

### Görev 1 — Δk bayt-atfüzyonu: motor kuruldu, sertifikalandı, uzay daraldı, 1-2 bayt sınıfları HARİCİ tutuldu
1. **İz-doğrulamalı geri-dilim replay motoru** (v415_1a): 361 adımlık anahtar
   yürüyüşünün her adımı fetch→boru→yazar olarak modellendi; her yazmaç yazımı
   izle birebir (360/360 adım temiz; 14 iz-geçişi talimatı soy-dışı); 361 delta
   keylog birebir; k=0xf3faa6e0 birebir. Soy-duyarlılık analizi: 360/360 adım
   KESİN (yamalı replay exact).
2. **Öz-eşitleme keşfi:** yürüyüş KENDİ-KENDİNE-EŞİTLENEN takvim — 9 REKEY
   adımı (90…329); son rekey (329) öncesi akış baytları k'yı etkilemez
   (yamalar 90 adımda 'unutulur'). Atfüzyon uzayı 1.149 → **100 bayt**
   ([0x10615b67, 0x10615bca] — son 31 fetch).
3. **Emülatör-MEMPATCH üçlü sertifikası:** m1 uçtan-uca k=0xf3faa488 BİREBİR;
   m2 adım-1 EBX BİREBİR; m3 343/343 adım yörüngesi BİREBİR. Motor kanıtlandı.
4. **Dispatch-eşleşmesi keşfi:** her adımın deltası hem anahtara hem VIP'e
   gider (`xor ebx,ecx; add ebp,ecx; jmp ebp`) — akış baytları aynı zamanda
   dispatch programı; yama → kontrol kaybı (m2/m3 çöküşleri). Çatlak yeniden-
   imza modelini destekler.
5. **Taramalar (kesin):** tek-bayt 25.500 aday **0 hit** (şans 5,9e-6); aynı-
   fetch 2-bayt 9.043.968 aday **0 hit** (şans 0,0021); çapraz-fetch 2-bayt
   kesin tarama 319.379.346 aday **0 hit** (şans 0,0744). HÜKÜM: Δk=0x8a231d78
   anahtar-akışı VERİ yamasıyla ≥3 bayt veya yapısal fark — 2-bayt düzeyine
   kadar HARİCİ tutuldu (Y103/Y147 mirasının kapanışı). Orijinal dosya
   geldiğinde doğrudan sınanacak aday ailesi KALMADI (≤2 bayt sınıfı boş);
   ≥3 bayt sınıfı şans-gürültüsünde (beklenti ~626) yalnız orijinal dosya ayırt eder.

### Görev 2 — Geçiş programı devirtü: SABİT FONKSİYON kanıtlandı
- 199/199 geçiş yürüyüşü üç katmanda özdeş: okuma dizisi (135 okuma), giriş
  (EBX=0x10741184, ESI=0x10753097), sonuç (EBX=0xd2b25e32, ESI=0x10bf925b).
- Mikroskopik tam iz koşusu (v415t1, 1M bütçe, ~120 sn): yürüyüş-1'in 3.777
  talimatı + kayıt kataloğu (134 fetch, 78 VIP dispatch) iz-doğrulamalı
  replay ile SON DURUM BİREBİR üretildi.
- Yürüyüş-sonrası makine (16.901 talimat): saf YIĞIN makinesi (imaj erişimi
  yok) — bölge-1 parametreleri (bas/son/boyut/crc) burada DEĞİL, bölge kodu
  yürütme fazında (#551k-556k) yuvalarda görünür; +20.697 kadansı yerinde
  doğrulandı (crc_write@840.757 → yürüyüş@861.454). V414'ün "makinede
  hesaplanıyor" hipotezi daraltıldı: makine durum-hazırlayıcı, param
  üretimi faz-içi.

### Görev 4 — Av: hedef kimlikleri DLL içinden çıktı
- MOB = GF resmi istemcisi ~2022-2023 (GF harita adları + 08-02-2023 font);
  SING = RODNIA sunucusu (d:/rodnia_pack_dump_py + HEADER_CG_CLIENT_VERSION).
- Joe 1413717: 6. kez 403/login. UC (mobware-metin2.dll id=40993) + elitepvpers
  (5149223/5248669) + metin2hub + metin2.download: oturum duvarları.
  archive.org metin2-clients koleksiyonu VAR (111 istemci) ama sandbox ağı
  reddi — operator alışveriş listesi hazırlandı (v415_4a).

### Görev 5 — Sütun düzeltmesi türev denetimi: nicel sonuçlar AYAKTA
- Etkilenen: v413_6a/1f/1g/6c + v412 keşif çıktıları (etiket düzeyi).
  Etkisiz: v414_1b (360 fetch'in tamamı ESI-tabanlı), v414_1a (değerler yerinde
  doğrulandı: EBP=0x10bca97f, iniş 0x106da258). Yalnız anlatı etiketleri düzeltildi.

## Tamamlanma (V414 → V415)
- MOB %78,2 → **%79,3** · SING %67,1 → **%69,6** · GENEL %73,8 → **%75,4**
  (atfüzyon motoru + 2-bayt kapanışı + geçiş devirt + makine anatomisi;
  V416'da otoriter JSON ile hizalandı — taslak sayıları düzeltildi)
- Kalan: payload (host EXE) · orijinal dosya oturumu · ≥3-bayt sınıf (orijinal
  dosya gerekli) · makinenin bölge-fazına tam devirt.

## V416 Önerisi
1. Orijinal dosya operasyonu (operator alışveriş listesi + ≥3-bayt sınama).
2. SING yürüyüş modeli — v415 motorunun transferi (Δk_sing).
3. Makine bölge-fazı devirtü (#551k-556k param üretim zinciri).
4. 3-bayt sınıfına yapısal kısıtlar (dispatch-tutarlılık).
5. Geçiş kataloğunun SING aynası (Y291).

---

# V416 — SING YÜRÜŞÜ MOTORU (ÇİFT MEMPATCH SERTİFİKALI) + İNİŞ MODELİ + 3-BAYT POZİTİF-KONTROLLÜ TARAMASI + BÖLGE-FAZ İKİ-DİYALEKT ANATOMİSİ

**Tarih:** 6 Aralık 2026 · **Önceki:** V415 (GitHub 91697ec..925d7a8)
**Not:** Tur ortam geri-dönüşümüyle kesildi; GitHub arşivinden geri yüklenip
baştan tamamlandı (DLL'ler PARTIAL_REVERSED'den; yörünçe kanıtı bağımsız
yeniden üretildi; tam tarama yeniden koşuldu).

## Turun Ana Bulguları

### Görev 2 — SING yürüyüşü: motor transferi TAMAM + çift MEMPATCH sertifikası
1. **Yürüyüş çıkarımı (v416_2a):** 820 adım — reset MOB aynası (mov ebx,esi
   @0x10babed6 #141.198.249, EBX←0x1070e1ff) → hüküm k=0x8128c1fc
   @#141.307.683; 819 fetch'in tamamı akış-içi [0x1070e1ff, 0x1070ec38];
   XOR(deltalar)=0x91582003=reset⊕k birebir — saf XOR zinciri.
2. **Motor (v416_2b):** delta 819/819 keylog birebir; k uçtan-uca birebir;
   697/819 adım sıfır-yazmaç-hatası (kalan 8/16-bit şerit farkları — delta
   etkisiz; 36 iz-geçişi talimatı: shld/adc/sbb/rcr/shrd).
3. **Takvim diyalekti (v416_2c, Y295):** 819/819 adım etkili (MOB 31/360);
   REKEY 0 (MOB 9) — tam-geçmişli takvim, hiçbir yama unutulmaz; uzay
   **2606 bayt** (MOB 100) — aynı aile, zıt gramer.
4. **Çift MEMPATCH sertifikası (v416s1/s2 + v416_2d):** s1 (0x1070ec23:
   78→5A) yörünge **19/19 birebir** — çöküş FETCH-UNMAPPED @0x32ae14b6
   (kontrol kaybı); s2 (0x1070ec00: 3c→5A) **7/7 birebir** + çöküşsüz
   kontrol-saptırma (EBX donması 0x7e9bb9b6, doğal son #142.980.345);
   k-uzantıları 0x031244e6/0xd2de0f0d. Bağımsız yeniden doğrulama yapıldı.
   MEMPATCH semantiği düzeltildi: direktif = XOR maskesi (Y296).

### Görev 4 — İniş modeli (Y293) + 3-bayt sınıfı budamalı taraması
- **İniş modeli:** EBP_fark_j = delta_(j-1) (adım kümesi yapısal, izden) —
  orijinal 360/360 + m3 343/343 + çöküş ADIM-344 @0x105bda2a öngörüsü;
  güçlü denetim: iniş ∈ 3.683 gözlenen site. Bit profili: dword adımlar
  tam-32-bit, bayt adımları yalnız BL (330..358 arası 8 adım).
- **3-bayt tarayıcı (v416_4b):** iniş-budası + DFS önek paylaşımı + numpy
  ızgara; derleyici↔skalar 0 uyumsuzluk; **pozitif kontrol m1 TEK hit**
  (0x10615b67→0xe3). İlk tarama boru-kayması hatasıyla geçersizdi (0 hit,
  26,8 sn) — pozitif kontrol yakaladı (Y294), düzeltildi, yeniden koşuldu.
- - **Kesin tarama (4b) sürüyor** — sınıf-B/C genişleme maliyeti beklenenden yüksek. Kısıtlı tarama (4c — gözlenen-site budaı, süper-set DEĞİL, ön sinyal): **0 hit** · 5,129,600,525 şerit-adım.

### Görev 3 — Bölge-faz iki-diyalekt anatomisi
- **MOB üretim makinesi:** iki-yuvalı yığın ([ebp]/[ebp+4]; NOR/ADD);
  boyut=0x4559=~(0xa08f1a82)&~(0x5f70a024); crc=0xba42e463=
  ~(0x45ad0808)&~(0x00101394); bas=0x5d9984+0x10000000; son=bas+boyut
  @#840.745; üretim penceresi %100 yığın (imaj okuması yok) — **paramlar
  HESAPLANIR**; derinlik-24 dilim: junk-op gürültüsü — kapalı formül yok,
  üretim = VM programının kendisi.
- **SING:** sweep paramları yürüyüş-içi üretilir (bas=0x10bee415
  @#141.216.716, boyut=0x1014 @#141.216.163); CRC-32 döngüsü: 21 EIP,
  4.116 iterasyon, tablo 0x10b51098, maske 0x35d10606; süpürülen alan
  büyük bölge [0x10be32d7, +76.421) içinde alt-süpürme; boşluk yürüyüş
  ortasında (araya giren bölge fazı).

### Görev 5 — Geçiş aynası: determinizm + ortak kayıt grameri
- s3-s4 çapraz-koşu **753/753** tam-satır birebir; bypass tasarım anahtarı
  **0x0702c7c1** @#141.307.685 teyit.
- Kayıt grameri ailesi ortak: MOB tablo (400B, 80×5B, 199 yürüyüş) ≡ SING
  akış (2623B, ~524×5B, 820 adım); fark: MOB ayrık fazlı · SING yürüyüş-içe;
  ikisinde de paramlar hesaplanır.

### Görev 1 — Arşiv: 2023 TAM SET keşfi (metadata API)
- archive.org metin2-clients: **128 dosya** (metadata API). KEŞİF:
  **BR/Metin2_Brasil_v23/ = 2023-12-26 GF istemcisi TAM SET** — stub
  586.362 B + **8 doğrudan parça** (~2,29 GB, MD5/SHA1'li). Önceki tur
  yalnız stub görmüştü. GF 2015.07: 16 dil gflive (~1,3 GB).
- İkili indirme sandbox'ta engelli (HTTP:000 iki tur teyit); UC id=40993
  7. kez duvar. Operatör listesi checksum'lı doğrudan URL'lere yükseltildi
  (hedef #1: 2023 set — 0x42bb869 statik analizi için en yakın dönem).

## Tamamlanma (V415 → V416)
- MOB %79,3 → **%79,5** · SING %69,6 → **%70,4** · GENEL %75,4 → **%75,9**
  (SING yürüyüş motoru + çift MEMPATCH + iniş modeli + üretim ISA + ayna)
- Düzeltme: V415 bölüm taslak sayıları otoriter JSON ile hizalandı.
- Kalan: payload (host EXE) · orijinal dosya (2023 set operatör hazır) ·
  SING Δk_sing taraması (uzay 2606B) · bölge formülü (VM emülasyonu).

---

# V417 — SING İNİŞ MODELİ + SINIF KAPANIŞLARI + ÜRETİM EMÜLASYONU

## Görev 3 — SING iniş-modeli aynası (Y298): TAM BAŞARI
- **EBP_j = EBP_{j-1} + delta_{j-1}·[j ∈ iniş]** — 818/818, sıfır ihlal.
  MOB formülüyle (360/360) BİREBİR AYNI — iniş grameri aile-yasası.
- 517 iniş adımı; iniş noktaları 820/820 imaj-içi; bölge-faz süpürme
  penceresinden (adım 793→795) sürekl.
- **Dağıtım anatomisi:** `add ebp, <delta>; jmp ebp` (veya `push ebp; ret`)
  — göreli zıplama; delta HEM anahtar HEM iniş besler (çift-besleme).
- Sütun dersi: iz p[9]=EBP (p[7]=EDI) — eşleme `add edi,4` ile sabitlendi.

## Görev 2 — SING sınıf kapanışları (Δk_sing=0x862a063d)
- **1-bayt (tam): 0 hit / 664.530** — budasız ve iniş-budalı; kontroller
  s1 0x031244e6 ✓ s2 0xd2de0f0d ✓ derleyici↔skalar 0 uyumsuzluk.
- **2-bayt (iniş-budalı, tam): 0 hit** — 2,08e9 fork şeridi, 3,65e9 sonek
  adımı, 927 sn; pozitif kontrol: s1+s2 bileşik TEK hit (k=0x8704a541).
- İniş-budası gücü: ilk inişte ~%95,4 ölüm → seviye-2 ömür ~2 adım.
- Kalan: budsız cebirsel 2-bayt (~5,8e11 şerit-adım, ~50 beklenen çözüm,
  tamamı gerçekleşemez — V418); ≥3-bayt fizibilitesi.
- **Run A kanıtı:** erken yama gerçek yürüyüşü ilk adımda saptırdı —
  motor k'sı karşıolgusal; iniş-budası = fiziksel geçerlilik filtresi.

## Görev 4 — Bölge-faz üretim emülasyonu (Y302): İCRA DOĞRULAMASI
- İz-güdümlü replay (IV + 84-bayt tohum): **10.301 talimat, 10.300
  birebir, sıfır sapma** (#547k-557k, v415t1 izi).
- **3/3 param üretim düzeyinde:** boyut 0x4559 @#551.260 · crc 0xba42e463
  @#552.959 · bas 0x105d9984 @#556.432.
- İki-yuvalı yığın girdileri V416 geriye-dilimle birebir (0xa08f1a82 /
  0x45ad0808 / 0x5d9984+0x10000000). ISA: 330 MOV-yuva + 334 NOT.
- **v380 motoruna 7 iz-pinli/ölçüm-pinli düzeltme** (ROL/ROR CF, CWD
  DX-korumalı, 16-bit SHLD/SHRD yön-çevirmeli ölçümlü, LAHF bit-5, RCL
  CF, CBW) — pencere 144→10.300 birebir.

## Görev 5 — MOB 3-bayt kesin taraması (4b sürüyor)
- Survivor-chunk + kontrol-noktası + 2 shard: **5,85e7 şerit-adım/sn**
  (17×). m1 kontrolü ✓. Sınıf-A tamam (0 hit); sınıf-B/C kontrol-noktalı
  sürüyor (~1,3e10 şerit-adımı, 0 hit).

## Görev 1 — Arşiv: üçüncü turda da engelli
- Ana sunucu: bağlantı reddi (000 — politika, 3 tur). ia-sunucuları:
  429 (IP kısıtlaması). Metadata API çalışıyor: 8 parça + stub MD5'li
  (sunucu=ia801605, dizin=/15/items). Liste indirilemeye hazır.
- work/v378 ham verisi kayboldu (ders: ham koşu çıktıları da arşive — Y304).

## Tamamlanma (V416 → V417)
- MOB %79,5 → **%79,9** · SING %70,4 → **%70,9** · GENEL %75,9 → **%76,3**
  (iniş modeli aile-yasası + üretim icra-doğrulaması + kapanışlar)
- Kalan: payload (orijinal dosya) · 4b sınıf-B/C bitişi · SING cebirsel
  2-bayt + ≥3-bayt fizibilite · bölge LİSTESİ üretim döngüsü.

---

# V418 — MOB 3-BAYT KAPANIŞI · BÖLGE LİSTESİ DÖNGÜSÜ · MOTOR 9 DÜZELTME · SING 3-BAYT KAMPANYASI

**Önceki:** V417 (GitHub c53c692..6826235 + ba59fa9) · **Talimat:** "full devam".

## Turun Kanıtlanmış Sonuçları
- **MOB 3-bayt sınıfı KAPANDI (Y309):** 4b kesin taraması 330/330 birim ·
  ~9.68e10 şerit-adımı · **0 hit** — Δk=0x8a231d78'in atfüzyon-içi yürüyüş-yasal
  ≤3-bayt açıklaması YOK; sınıf ≥4-bayta kaydı.
- **V417 fizibilite düzeltmesi (Y306):** budsız 2-bayt maliyeti budalı profille
  tahmin edilmişti — gerçek **5.9337e13 şerit-adım (102×)**; cebirsel kapanış
  pratik-erişilmez (~12 gün kesintisiz optimize); '~40 CPU-saat' geri alındı.
- **S(d) sağkalım eğrisi (Y307):** çığ-sonrası-DENGE fiziği — S(20)=S(50)=
  0.0029 düz kuyruk; P(denge)=imaj/2^32=0.292% teori-ölçüm birebir; ort. ömür
  2.62 adım; kohort yapısı ℓ=0/1.
- **Ağaç modeli teorem-düzeyi (Y308):** F_2 kesin = 2.077e9 = ölçüm (oran
  1.000); 3-bayt: W₃≈7-9.5e12 · C₃=1.30e10 · **beklenen k-hit 3.03** (ilk kez
  pozitif-beklenen tarama); 4-bayt erişilmez.
- **SING 3-bayt kampanyası BAŞLADI (Y313):** v418_2c (survivor-chunk +
  profil-güdümlü 1.4× optimizasyon + checkpoint + 2 shard); pozitif kontrol
  TEK hit skalar ✓ (yasal taban + yasal uzantı + geç 3. yama → k=0x8128c102);
  c1/c2 çapraz 0.
- **Bölge LİSTESİ döngüsü (Y312):** 426.143 talimat · 426.142 birebir · SIFIR
  sapma (#546.900→#973.042 — 41× genişleme); bölge 2/3/4 crc+bas üretim anında
  ✓; boyut yazımları aynı 4 yazıcı EIP ile (döngü kanıtı); **5.657/5.657 yazım
  %100 doğrulandı**; ISA patlamaları bölge başına yineleniyor.
- **Motor düzeltmeleri #8-#9 (Y310/Y311):** inc/dec CF koruması (yorum-kod
  uyumsuzluğu) + BSF/BSR CF temizleme (unicorn tanımsız-bölge ölçümü).
- **Çalışma-zamanı kod farkı (Y312):** statik döküm ≠ koşu @0x10be804f —
  32-değerli no-op sınıfı izle tam eşleşme (deterministik) → overlay mekanizması.
- **Ham arşiv (Y314):** 415 dosya · 188MB → GitHub e71d81b (v378 dersinin
  uygulanması). Ağ 4. tur: ana+yansı reddi, ia 429 — indirme döngüsü arka planda.

## Tamamlanma (V417 → V418)
- MOB %79,9 → **%80,3** (Atıf 96 — 3-bayt kapandı; Statik üretim 85 — liste
  döngüsü; VM 91 — 9 düzeltme + overlay)
- SING %70,9 → **%71,5** (Atıf 95 — kampanya başladı; SVM 97 — S(d) + teorem)
- GENEL %76,3 → **%76,6**
- Kalan: 3-bayt kampanyası (sürüyor) · MOB 4-bayt fizibilite · iki-DLL çapraz
  emülasyon · orijinal dosya (ağ) · iz-ufku uzantısı (bölge 5-8).

### V420 (2026-12-06) — MOTOR #11/#12 DÖRTLÜSÜ + MOB TAM-İZ KAPANIŞI + İSİM ZİNCİRİ + BÖLGE 5-16

- **Motor #11 (Y324):** BSF/BSR bayrakları çözüldü — QEMU MANTIK-modeli
  kaynak üzerinden: PF=çift-parite(kaynak&0xFF) · SF=kaynak-MSB ·
  ZF=(kaynak==0) · CF=OF=AF=0 · kaynak=0→hedef korunur. 24 unicorn noktası +
  10 iz-pini (3 PF + 7 SF). Y321'in kökü: V418-#9 eksik örneklenmişti ve
  kaynak değeri yanlış okunmuştu (0x6da8→doğrusu 0x6b36). PF-pin oracle
  mekanizması emekli.
- **Motor #12/#12b/#12c (Y327):** sayı-kenarı semantiği — ROL/ROR sayı≠0 &
  efektif-0'da CF yazılır (ROR→MSB · ROL→bit0); SHL sayı=genişlikte
  CF=kaynak-bit0; SHR sayı>1'de OF=0. Üç iz-pini (#123.339 · #161.892 ·
  #164.758) — her biri bir sapma sınıfını kapattı.
- **İsim zinciri (Y325):** 22-senaryo müdahale deneyi — harf DEĞERLERİ ölü
  (14 konum × +1, 0xFFFF, tüm-harfler büyük: EIP/anahtar/CRC aynı); NUL
  her konumda +4.529 talimat sonraki dağıtım bölgesinden sapıyor (hedef hep
  0x1077609a). DLL kendi modül adını C-dizgisi gibi DOLAŞIYOR — bölge
  üretimi ad UZUNLUĞUNU tüketir, içeriğini değil.
- **MOB TAM-İZ KAPALI (Y326):** 1M talimat çözümsüz-sapma-0 — baş
  546.899/546.899 · orta 426.142/426.142 · kuyruk 26.958/26.958.
  Mekanizmalar: 4 API kapısı · 30 rdtsc · 3 fs-TEB · rep-movsb iz-modeli
  (N+1 satır) · IAT + NTDLL/KERNEL32/USER32 imaj tohumu (harness inşası
  iz-pinleriyle doğrulandı). **KOD-FARK ENVANTERİ TAMAM: 0x10be804f TEK**
  (0x10623e4a adayı #12b'nin yanlış-pozitifiydi).
- **4M iz-ufku (Y328):** v420t2 — 4M talimat 144 sn, çökme yok; ilk 1M
  v415t1 ile 0 fark. **Bölge 5-16 bulundu** (crc+taban+commit tablosu;
  bölge-6 crc=-1 özel; bölge-8 taban=PE başlık; bölge-12 crc=bölge-2 —
  yeniden-doğrulama). Okuma-olay ufku 973k→3.33M; 1M+ API/rdtsc yok.
- **Kampanya (Y329):** 98 birim · 1,43e11 şerit · %1,72 · hit=0 (beklenti
  ~3) · temiz hız 2,2e7 lane/sn (canavar birim 6,2e10 lane/58 dk). 2 shard.
- **Ağ:** 6. tur — 5 deneme 429.
- MOB %80,7 → **%82,1** (VM-emülasyon 92→97 · atıf 95→96 · statik üretim
  87→88)
- SING %73,3 → **%74,2** (atıf 96→97 · çapraz emülasyon 85→87)
- GENEL %77,4 → **%78,9**
- Kalan: kampanya (ilk hit) · MOB 1M-4M emülasyonu · bölge tablosu
  derinleştirme (boyutlar + bölge-12 mimarisi) · SING iz-ufku aynası ·
  orijinal dosya (ağ) · iz-ufku 8M+ (bölge 17+).

### V421 (2026-12-06) — MOB 1M-4M KAPANIŞI + BÖLGE TABLOSU 1-28 + M1 MOTOR ANATOMİSİ + SING POST-KAPI

- **MOB 1M-4M emülasyonu (Y330):** 3.000.000/3.000.000 birebir (%100) —
  çözümsüz sapma 0, kod-fark adayı 0. YAZMA-TEKRARI tohumu (24.279 yazma
  sırada tekrar → #1M yığını HASSAS; 512+4 bayt) + 83 boşluk-doldurma
  (TÜMÜ deterministik PE-başlık baytı — img_read bölüm-eşlemesi başlığı
  kapsamıyor). Bölge 4-16 commit'leri 13/13 DEĞER+TALİMAT düzeyinde
  (harness sayaç geleneği: yazma-günlüğü insn = emülasyon insn + 1).
- **Bölge boyut tablosu 1-16 (Y331):** CRC yürüyüşaraması (bölge-1
  tek-eşleşme doğrulaması) + tam-sayı zamanlama yasası **aralık = 39.499 +
  16×boyut** (15/15). Bölge-6 = 8 bayt all-zero (crc 0xffffffff = sıfırın
  DOĞAL CRC'si — sentinel değil). Bölge-2/12 gizemi ÇÖZÜLDÜ: iki 1-baytlık
  bölge aynı 0xea işaretçi baytını doğruluyor (farklı konum) — yeniden-imza
  mimarisi YOK. Toplam 134.054 bayt.
- **M1 motor anatomisi (Y332):** öğütme fazı = bölge-17 CRC yürüyüşü (16
  EIP × 41.250 çevrim). Döngü-A/B söküldü; tablo 0x1075d7e0 = **standart
  CRC-32 XOR 0x23824eda** (256/256 girdi) — döngü-içi xor maskeyi çözer;
  clc/stc/test şase. V410 master^maske mimarisi döngü-düzeyinde kanıtlandı.
- **SING post-kapı KAPALI (Y333):** OEP YOK — istisna kaskadı
  (0xC0000008→0xC0000026) → SEH 0x101d51a0 → kontrol kaybı (PE-başlık
  yürütme + 6.046 talimat sıfır-sayfa kızak + 12 çılgın-işaretçi
  otomatik-harita) → FETCH-UNMAPPED çöke. Hüküm TERMİNAL (MOB k4 aynası).
- **8M iz-ufku (Y334):** v421t7 (8M talimat, 397.6 sn, çökme yok) —
  **bölge-17 öngörüsü DOĞRULANDI** (crc 0x84b1e915 birebir, insn +6);
  bölge 18-28 KEŞFİ (12 yeni, yasa +6 sabit 12/12, CRC değer-kanıtı 12/12);
  toplam döngü iterasyonu 261.484 = yürünen bayt ✓. Bölge-29 öngörüsü
  kayıtlı (0x1069f65f · 8.906 B · crc 0x3032dad5 @~#8.133.785 — V422).
- **Kampanya + çevre (Y335):** 98 birim · hit 0 (beklenti ~3) · 2 shard
  stabil; ağ 429 7. tur; sandbox geri-dönüşümü GitHub arşivinden
  kurtarıldı (132 script + 2 orijinal DLL + 4M iz).
- MOB %82,1 → **%83,0** (VM-emülasyon 97→98 · atıf 96→98 · statik üretim
  88→89)
- SING %74,2 → **%74,6** (atıf 97→98)
- GENEL %78,9 → **%79,6**
- Kalan: kampanya (ilk hit) · bölge 29+ (iz-ufku 16M adayı) · meşru-yol
  payload (orijinal dosya — ağ) · MOB 4M-8M emülasyonu (8M iz hazır).

---

## V422 — MOB 0-8M UÇTAN UCA + BÖLGE 1-66 + SING AYNASI KAPANIŞI

**Girdi:** V421 arşivi doğrulandı (1e266a0 · 14/14). Sandbox İKİ kez geri
döndü — pip envanteri + 8M iz arşivden SHA-256 ile geri yüklendi (Y342
sigorta kanıtı); kampanya ckpt'den kayıpsız.

- **MOB 4M-8M emülasyonu KAPALI (Y337):** 3.999.999/3.999.999 birebir ·
  sapma 0 · API/rdtsc/fs/boşluk 0/0/0/0 · bölge 17-28 commit 12/12 değer
  VE talimat. **MOB 0-8M UÇTAN UCA** (0-1M V420-4a + 1M-4M V421-3a +
  4M-8M V422-1b).
- **Fetch-kanalı deşifremesi (Y337):** 0x10be804f üç kanal — statik 0xc8 ·
  fetch 0x09 · veri 0xc8. V418-#9 'kod-fark' değil fetch-deşifre
  artifact'ı; overlay fetch-only → sapma 0. Bölge CRC'leri HAM imaj
  üzerinden.
- **M1 motor semantiği (Y338):** maskeli faza kesilen 545. iterasyon
  ECX=0x952f3d06 = crc_raw[0:545]^0x23824eda; 544. tam değer birebir;
  commit = ~ECX (init=0 final=^FF; zlib.crc32 yasak — farklı init).
- **16M iz-ufku (Y339/Y340):** 15.999.999 satır · ilk 7.999.999 satır 8M
  iziyle BİREBİR (determinizm). YAZRING 60.000 kayıt — 16M'de döndü,
  0-8.36M yazmaları kayboldu; telafi: izden previous-line deseni.
  **Bölge-29 öngörüsü GEÇTİ** (0x3032dad5 @#8.133.784 birebir). **Bölge
  30-65 keşfi 36/36 değer-kanıtlı** (b30 2.050 B · b63 PE-başlık 32 B ·
  üç yeni 0xea 1-bayt). Bölge 1-65: 778.687 bayt. **Bölge-66 öngörüsü:**
  0x105e644b · 30.610 B · crc 0x9d6e2a6d @~#16.073.007 (V423).
- **SING bölge-faz aynası KAPALI (Y341):** MOB bölge-CRC mimarisi
  SING'de YOK (0 yazma); SING'in üretim penceresi #139.66-141.31M: 683
  girdilik işaretçi-listesi (0x2f6de8 · 10.135 yazma) + 0x43→0xffbc→0x82
  durum imzaları; kesişim %9 — kapsamlar ayrık.
- **Tiling:** sıfır örtüşme · +4 bayt kuralı (5 çift) · b6/b27 imaj içi
  (bölüm-4 kuyruk sıfır-dolgusu; 0x10bf8200 sabiti düzeltildi).
- **Kampanya:** s0 50 · s1 48 · hit 0 (beklenti ~3) · iki gerçek
  geri-dönüşümde ckpt kayıpsız. Ağ: 429 8. tur.
- MOB %83,0 → **%84,5** (VM-emülasyon 98→99 · atıf 98→99 · statik üretim
  89→90)
- SING %74,6 → **%75,2** (atıf 98→99)
- GENEL %79,6 → **%80,8**
- Kalan: kampanya (ilk hit) · MOB 8M-16M emülasyonu (bölge-66 testi) ·
  iz-ufku 32M (bölge sonlanma: 4M→16 · 8M→28 · 16M→65) · SING 683-liste
  semantiği · orijinal dosya (ağ).

## V423 (2026-12-07)
- MOB 0-16M EMÜLASYONU UÇTAN UCA: 8M-16M 7.999.999/7.999.999 birebir
  (sapma 0) — dört parça zinciri tamamlandı (0-1M/1M-4M/4M-8M/8M-16M).
- BÖLGE-66 ÜÇLÜ TAM İSABET: öngörü = serbest-koşu = zemin (crc
  0x9d6e2a6d @#16.073.007, insn farkı 0).
- SERBEST-KOŞU EŞDEĞERLİĞİ: 16M→32M izsiz — b66-83 commit'leri izle
  insn+crc birebir (18/18); @#31.999.984 yazmaç anlık görüntüsü tam.
- 32M İZ-UFKU: determinizm bayt-bayt (1,43 GB cmp) · b66-83 18/18
  kanıtlı · zamanlama 18/18 fark-0 · sonlanma 16/28/65/83 (yavaşlıyor).
- DEV BÖLGE-84 (3,9 MB) + İZ-ÖTESİ b85-100: serbest-koşu 16M→95M —
  35/35 statik kanıt; bölge envanteri 65→100 (b87 = yürüyüş döngüsünün
  kendi kodu — öz-checksum). ECX-inversion aracı: izden 164.889 bayt, 0
  fark.
- SING 683-LİSTE = VM DISPATCH: 662/662 .UzA2 kod-girişi (disasm), statik
  tablo yok, monotone 0.487 — fonksiyon tablosu hipotezi çürütüldü.
- DERSLER: Y343-Y351 (Y340 teşhis düzeltmesi: dump-cap [-60000:] — halka
  değil döküm kısılıyormuş, v373 yamalandı; oku() kopyala-yapıştır hatası
  — kanıt-çelişkisi yakaladı, 'runtime değişikliği' bulgusu geri
  çekildi).
- MOB %84,5 → **%86,0** · SING %75,2 → **%76,0** · GENEL %80,8 → **%82,0**
- Kalan: 96M iz-ufku (b84-100 zemin testi + dump-cap yaması doğrulaması)
  · MOB 16M-32M emülasyonu · kampanya (ilk hit) · SING rdtsc'li 2 blok ·
  orijinal dosya (ağ 429).

## V424 (2026-12-07)
- 96M İZ-UFKU (bütçe 97,1M · iz #1'den · 61.547.846 satır / 5,2 GB):
  determinizm ilk 32M satır bayt-bayt (cmp rc=0, v423u1 iziyle) ·
  yazma günlüğü İLK kayıttan TAM (210.031; Y349 yaması sahada) ·
  okuma 156.628/156.628 · rdtsc 30/30.
- ZEMİN 72/72 TÜMÜ EŞLEŞTİ: b29-b100 commit konumu+crc sıfır fark —
  b84-b100 (yalnız serbest-koşu statik kanıtlıydı) artık İZ ZEMİNLİ.
- KOORDİNAT DERSİ (Y352): iz = 32-bit taraf; HG 64-bit talimatlar
  (35.552.153, tamamı b84 aralığında) h.insn'de var, satır yok.
  Konumlar izin 1. alanından (h.insn) alınır.
- b101+ KEŞFİ: 10 yeni bölge (b101-b110) — b101 @#95.061.984 (Y346
  öngörüsü ~#95.06M TAM İSABET); 10/10 statik öz-checksum ✓.
  Sonlanma serisi: 4M→16 · 8M→28 · 16M→65 · 32M→83 · 97M→110.
- BİRLEŞİK YASA (Y354): b1-b110 = 110/110 öz-checksum — öncül faz
  b1-b28 dahil (V424-1c 28/28); 'M1-öncesi ayrı faz' commit
  semantiğinde çöktü. b1-b28 haritası: #840.756-#7.951.789.
- YÜRÜYÜŞ HIZI YASASI (Y355): ~16,1 talimat/bayt → b111 ÖNGÖRÜSÜ:
  @#97.338.939, crc 0x87dc6c02 (taban 0x10ba5fbf, 44.553 bayt) —
  bütçe 238.939 talimat kısa kaldı (kesilme nedeni nicelleşti).
- MOB 16M-32M İZ-SÜRÜLÜ EMÜLASYON: 15.999.999/15.999.999 birebir (sapma 0 · #16.000.001-#31.999.999)
  (sapma 0 · 2013 sn) · commit 18/18 · ffbc ✓ · v423_1e çapraz ✓ ·
  FAZ-1 SON = 32M izinin son satırıyla birebir (ecx 0xdae64229).
- SING rdtsc İŞLEVSEL SINIFLANDIRMASI: 4 blok — 2 işlevsel (TSC→ bellek
  yazması, anahtar/veri akışına girer), 1 yazmaçta taşınır, 1 ölü
  yem (junk-karıştırıcı). Üretim penceresi iz-kanıtı @#141.214.332:
  TSC-hi=0 → VM yığına 0 yazıldı (deterministik). Delta deseni
  [1494,1197,848,1846]×7. Dispatch envanteri: 589 yazıcı / 10.135
  yazma (baş 0x1053b70b: 945).
- DERSLER: Y352-Y356.
- MOB %86,0 → **%87,4** · SING %76,0 → **%76,5** · GENEL %82,0 → **%83,0**
  (ağırlık MOB %60 + SING %40)
- Kalan: b111 öngörü testi (bütçe ≥97.44M) · kampanya ilk hit (beklenti
  ~3) · SING 662-aile işlev derinliği · orijinal dosya (ağ 429 sürüyor).

## V425 (2026-12-07) — b111 CRC TAM İSABET, YASA 113/113, İZ-SIRRI ÇÖZÜLDÜ
- b111 TESTİ (v425u1, bütçe 97,6M, iz #40,5M'den — 57.100.000 satır
  baştan sona 1:1, Δ≠1=0): commit @#97.334.622 crc 0x87dc6c02 — CRC
  öngörüsü SIFIR FARK (yasa 111/111); konum −4.317 (hız-bandı sapması,
  44.553×0,097=4.322 tam açıklandı).
- b112 @#97.374.313 (12 bayt) + b113 @#97.414.260 (taban 0x10000000 = PE
  başlığı, 28 bayt) statik eşleşti → YASA 113/113 — paket kendi PE
  başlığını da checksumlıyor. b114 öngörüsü hazırlandı.
- İZ-BÜTÜNLÜĞÜ SIRRI (Y357): v424u1'in '35,55M HG 64-bit talimat'
  boşluğu DOSYA-DÜZEYİ VERİ KAYBIYMIŞ — p8'de TEK sıçrama
  (#55.691.331→#91.243.485, Δ=+35.552.154 tek adımda); kök neden disk
  baskını (eşzamanlı /tmp geri-yüklemesi); Y352'nin HG yorumu GERİ
  ÇEKİLDİ — yürüyüş saf 32-bit, TAM 16 talimat/bayt, h.insn hiç
  yanılmadı. Kanıt: p6+p7 ↔ v425u1 13.354.361 satır bayt-bayt birebir.
- Y361: YÜRÜYÜŞ SEMANTİĞİ ÇÖZÜLDÜ — XOR-kamufle CRC32 (T[i]=MASTER[i]^
  0x23824eda, 256/256; döngü K'yı geri-xorlar + 3 ölü yem) = standart
  CRC32. Öz-checksum yasasının mikro-temeli.
- Y360: SING dispatch derinliği — 0x1053b70b: 945 yazma/70 hedef;
  bağlı-liste değil (%0,7); düz dağılım; 250 saf röle.
- Çapalar: 27/27 commit (b84-b110, konum+crc sıfır fark) + 4 günlük
  birebir. MOB 87,4→89,0 · SING 76,5→77,0 · GENEL 83,0→**84,2** ·
  çatlak yok. Arşiv: 50c0be6 (ham) · 241d5ec (ana) · 5b46540 (kapanış) ·
  4105c18 — bağımsız doğrulama 29/29.

## V426 (2026-12-07) — TAM KONUM DENKLEMİ, YASA 115/115, İZ-PROVA 3,49M ADIM
- MOTOR-SOYU (Y367): sandbox geri-dönüşümü unicorn/capstone + 253 modül
  + v414s3 izini sildi → yeniden kurulum + arşivden sha-doğrulamalı
  geri yükleme + v414s3 birebir regen (7/7 günlük + olay imzası özdeş)
  + 3M determinizm sondası (4/4 birebir) — koşular güvenle açıldı.
- b114 TESTİ (v426u1, bütçe 98,5M, iz #97,4M'den — 1.100.000 satır,
  Δ≠1=0, 4 çapa birebir): commit @#98.133.263 crc 0x19547699 — CRC
  SIFIR FARK (yasa 114/114), konum bant içi (+5).
- TAM KONUM DENKLEMİ (Y362): commit = yürüyüş-başı + 16×boyut + 5 —
  b84-b115 arası 33/33 + v426u1 3/33 → 35/35 SIFIR FARK. Y355 hız-bandı
  artık gereksiz: konum KESİN denklem. b115 aynı koşuda DOĞRULANDI:
  @#98.177.210 crc 0x0f7d04dd → YASA 115/115.
- b116 ÖRNEK-DIŞI SINAMA (v426u2, bütçe 99,6M): commit @#99.500.997
  denklem farkı +0 TAM · crc 0x2b4aa0bb SIFIR FARK → YASA 116/116 ·
  denklem 36/36. b117 keşfi: taban 0x1061a31c, 44.255 bayt, crc
  0xc47251fc, commit @#100.248.576 (V428).
- Y363: Y361 semantiği İZ-PROVA — v425u1 izinde HER DONGU_A satırında
  ECX zinciri doğrulandı: 3.494.659 adım EŞLEŞTİ · 0 uyumsuz (b84 ikinci
  yarısı + b85-b113 tam yürüyüşleri). Mikro-temel üç katmanlı kanıtlı.
- Y364: bölge-başı ECX=0 yasaası (30/30) — bölgeler ARASI zincir YOK;
  'cur→nxt ECX devri' MOB için kapandı.
- Y365: commit üretim mekanizması — 0x106141e9 final CRC'yi 0x2f7b58'e
  yazar (+53 talimatta 0x2f7a74'e ayna); ffbc her commit'ten +111.
  Bölge-yükleyici: (taban,boyut) VM yığınından obfuscasyon zinciriyle
  (xor/bts/cmc) çözülüyor; statik bölge tablosu YOK (0/30 arama).
- Y366: SING VM-PROGRAM HARİTASI — iç çevrim 21 handler × 12 tur, TAM
  2 kalıp SIKI A/B dönüşümlü; 6-handler dairesel kuyruk 2-pozisyon
  kayması; fetch movzx edx,[ebp], tur başına 2 bayt; dış gövde her
  uzunluk-sınıfında TEK kalıp (400/490/525/576), sabit 5-handler
  prolog. Katmanlı VM program yapısı çözüldü.
- MOB 89,0→**90,6** · SING 77,0→**78,0** · GENEL 84,2→**85,6** (MOB %60
  + SING %40) · çatlak yok.
- Kalan: b116 örnek-dışı test (+5 yasası, @#99.500.997) · kampanya
  (1303 birim, hit 0, beklenti ~3) · orijinal dosya (429 sürüyor) ·
  SING dış-gövde semantiği.

## V427 (2026-12-07) — b117 ÇİFT EKSEN KESİN, BÖLGE PROGRAMI KAYNAĞI ÇÖZÜLDÜ

- b117: denklem +0 · crc sıfır fark — YASA 117/117 · DENKLEM 37/37.
  İlk kez iki eksen de kesin formülle öngörüldü ve tuttu. b118 keşfi
  (@#100.288.070 · 0x107763e3 · 13.626 · crc 0x66daaff7 · commit
  @#100.506.091) — V428 iki-eksen-kesin öngörü hazır.
- Y369 BÖLGE PROGRAMI KAYNAĞI: tanımlayıcılar SAKLANMIYOR — SING VM
  bytecode çalıştırılıyor. Taban = RVA | 0x10000000 @0x105da89a
  (evrensel köken; b114/b116/b117/b118 dördü de). Yükleyici paylaşılan
  kod. Statik arama 0 (ham+3 maske × 2 imaj) · öz-referans 0 (5 desen)
  · anahtar yalnız VM yığın bandında. Boyut bile yazmaçta düzeltilli
  (0xacdf+0x10=0xacef).
- Y370 SING DIŞ-GÖVDE: prolog = 5×(fetch+EBP+++xor dl,bl), poz2
  deşifresiz istisna; açıklık 5 bayt (278/278 %100); BL anahtar kümesi
  {70,181,57,18,76} segment-başı; poz5 [esi] = .UzA2 işaretçi akışı
  (0x105d7709 ↔ 0x10ac227c dönüşümlü) — segment seçici.
- Y368 kurtarma #2: 102 modül + dinamik-import zinciri + 2 UNPACKED
  ikili (blob sha) + token; özyinelemeli çözücü v427_0b. Motor 4/4;
  SING soyu v427u2 ile v421s5'e 4 çapa birebir üredi (kapı/crash/
  keylog/olay-son-ek).
- MOB 90,6→**92,0** · SING 78,0→**79,0** · GENEL 85,6→**86,8** (MOB
  %60 + SING %40) · çatlak yok.
- Kalan: b118 testi (@#100.506.091) · tanımlayıcı ÜRETİCİ programın
  tam türetimi (0x105da89a zincirinin bytecode karşılığı) · kampanya
  (shard-0 ~%14, hit 0, beklenti ~3) · SING iç-çevrim faz handler
  semantiği · orijinal dosya (13. tur sürüyor).

## V428 (2026-12-07) — b118 ÇİFT EKSEN #2, ÜRETİCİ TAM TÜRETİM, SING HESAPLANMIŞ DISPATCH
- Koşu: v428u1 (bütçe 100,6M, iz #100,2M'den 400.000 satır Δ≠1=0) —
  b117 commit sonu + ÜRETİCİ GAP-1 + b118 yürüyüşü + commit + GAP-2 +
  b119 yürüyüş-başı tek pencerede.
- b118 ÇİFT EKSEN KESİN (V428-1): commit @#100.506.091 denklem farkı
  +0 · crc 0x66daaff7 sıfır fark → YASA 118/118 · DENKLEM 38/38 ·
  gövde 16.0000 talimat/bayt (218.016/13.626).
- ZİNCİR DENKLEMİ (Y372): yürüyüş[n+1] = yürüyüş[n] + 16×boyut[n] + 5
  + 39.494 — üç ardışık boşluk tam (+39.494 × 3); bölge konumları
  kapalı zincir.
- İKİLİ-KATMAN ÇAPA: 4 olay-günlüğü çapası + ham-iz örtüşmesi
  200.000/200.000 satır birebir (v427u1.gz öneki ⊂ v428u1).
- ÜRETİCİ TAM TÜRETİMİ (V428-2 / Y373): iki boşluk satır-satır —
  EIP/EDI/EBX/ESI/ESP/EBP %100 özdeş, tek girdi commit crc (adım 0
  ECX), veri yolu EAX/ECX/EDX 126 pencere, VM-yığını makinesi
  ([EBP]=EDX · [EBP+4]=ECX · EDX=[ESP+EAX] · EAX=[EDI]), 1.418 sabit
  akış konumu, 7-olay materializasyon + [ESP+0x3c] yükleyici, b118
  bileşenleri GAP-2'de görünür (zincirleme kanıt).
- SING HESAPLANMIŞ DISPATCH (V428-4 / Y374): add edi,ecx; push edi;
  ret — %100 talimat-seviyesi kanıt; kuyruk semantiği tam (çift
  yuvarlanan anahtar BL/EBX + [ESP+AL] malzemeleştirici + 0x4fea55aa
  sabitli dword boru hattı); Y366 kuyruk-yorumu düzeltildi (emergent).
- b119 keşfi: @#100.545.585 · 0x105bf081 · 31.040 · crc 0x1de9e7e4 ·
  commit @#101.042.230 (V429 iki-eksen-kesin).
- Tamamlanma: MOB 92,0→93,0 · SING 79,0→80,5 · GENEL 86,8→%88,0 ·
  çatlak yok.

## V429 (2026-12-07/08) — b119 ÜÇ EKSEN KESİN, ÜRETİCİ F GİRDİ KANALI, SING DIŞ-GÖVDE KAPALI FORM
- Kurtarma #3 (Y380): pip modülleri + paketli DLL + izler silindi →
  modül zinciri + blob indirme + v414k1 deterministik yeniden üretim
  (MessageBoxW @#128.141.565 birebir) · motor probu 4/4.
- Koşu v429u1 (bütçe 101,15M, iz #100,5M'den 650.000 satır Δ≠1=0).
- b119 ÜÇ EKSEN KESİN (Y376): denklem +0 · crc sıfır fark · zincir +0
  → YASA 119/119 · DENKLEM 39/39 · ZİNCİR 4/4. Üçüncü ikili-katman
  çapa: 100.000/100.000 ham-iz satırı birebir.
- b120 KEŞFİ: @#101.081.724 · 0x10595fb2 · 42.737 bayt · crc
  0x13668c46 · commit @#101.765.521 — denklem + zincir + yasa üçlüsü
  (V430 testi).
- ÜRETİCİ F (Y377): girdi kanalı (ECX=crc[n], EAX=taban[n]+boyut[n]
  4/4) · REGPIN ampirik kanalı (kontrol koşusu b118'i birebir üretti)
  · statik/dinamik ayrışım (boyut+crc girdi-bağımsız, TABAN dinamik
  çekirdek; yanlış crc → taban malzemeleşmiyor, 38 yazmalık erken
  sapma) · bellek izomorfizmi 1.736/1.736.
- SING DIŞ-GÖVDE (Y378): çapraz değişmez 680/680 (EBX^ΔEDI) · A1
  varyantı 0x4fea55aa−fetched (7 site/552) · X2 varyantı
  (ror17(−f)−1)^0x271E77E2 (2 site/128) · bayt borusu
  ((raw^BL)^0x48)−1 · dışsallaştırılmış model modülü 4/4 öz-doğrulama.
- MOB 3-bayt kampanyası KAPANDI: 2×165 birim, hit 0 (negatif sonuç).
  SING kampanyası 206→211+/1303, hit 0.
- Tamamlanma: MOB 93,0→94,0 · SING 80,5→82,0 · GENEL 88,0→%89,2 ·
  çatlak yok.

## V430 (2026-12-08) — b120 ÜÇ EKSEN #4, ÜRETİCİ SEÇİCİ+KELLEBEK, İÇ-ÇEVRİM TAM SEMANTİK
- Koşu v430u1 (bütçe 101,85M, iz #101,0M'den 850.000 satır Δ≠1=0).
- b120 ÜÇ EKSEN KESİN (Y381): denklem +0 · crc sıfır fark · zincir +0
  → YASA 120/120 · DENKLEM 40/40 · ZİNCİR 5/5. Dördüncü ikili-katman
  çapa: 150.000/150.000 ham-iz satırı birebir.
- b121 KEŞFİ: @#101.805.015 · 0x105c69c5 · 24.359 bayt · crc
  0x7e61bb61 · commit @#102.194.764 — zincir 6. boşluk +0 (V431 testi).
- ÜRETİCİ YAPISAL AYRIŞIM (Y382): geçerlilik SEÇİCİSİ (0x106f141c sabit
  konum; crc eşleştirir, yanlışta 0x106f1367 decoy'a sapar — anti-
  tamper) · bağlı-liste RED (36 arama negatif) · RVA KELLEBEĞİ 4/4
  (RVA = ECX_pre ^ EAX_final; tohum 0xfffaec0a · indeks 0x34 · ofset
  30.558) · EAX ölü girdi (yazma dizisi TAM özdeş).
- SING İÇ-ÇEVRİM TAM SEMANTİK (Y383): 132 imzalı envanter · 41-talimat
  basit gövde tam çözüm (baharat ((x−1)^0x48)−1 · A1 = 0x4fea55aa−f
  talimat-kanıtlı · EBX-rulo · [ESP+AL] malzemeleştirici · push-ret
  dispatch) · model v2 5/5 öz-doğrulama.
- Y384 DÜZELTME DİSİPLİNİ: V429-3a çapraz-değişmez totolojiymiş
  (yanlış sütun) — gerçek kanıtla 680/680 yeniden kuruldu; iddia doğru,
  kanıt hatalıydı; sütun-eşleme + totoloji-test dersi kataloğa sabit.
- Tamamlanma: MOB 94,0→95,0 · SING 82,0→83,5 · GENEL 89,2→%90,4 ·
  çatlak yok.

## V431 (2026-12-08) — b121+b122 ÇİFT ÜÇ-EKSEN, ÜRETİCİ ZİNCİRİ KOMUT-SEVİYESİ, İŞÇİ GÖVDE EVRENSEL YAPI
- Koşu v431u1 (bütçe 102,26M, iz #101,0M'den 1.260.000 satır Δ≠1=0) —
  sandbox geri-dönüşümünde kaybolan venv paketleri (unicorn/capstone)
  ve emulator modülleri (v367_kzincir, v367b_fake_modules — GitHub
  arşivinden) geri kuruldu.
- b121 ÜÇ EKSEN KESİN #5 (Y385): denklem +0 (41/41) · crc 0x7e61bb61
  sıfır fark → YASA 121/121 · zincir +0 → 6/6 · gövde 16.0000
  (389.744/24.359).
- b122 ÜÇ EKSEN BONUS — bir tur erken: bütçe payı b122 yürüyüş-başı
  (@#102.234.258 · 0x106b3d0c · 67 bayt) + commitini (@#102.235.335)
  yakaladı: denklem +0 (42/42) · crc 0xf75a5a4e == statik → YASA
  122/122 · zincir +0 → 7/7. b123 öngörüsü: @#102.274.829.
- BEŞİNCİ ikili-katman çapa: 850.000/850.000 TAM-BAND birebir
  ([101,0M,101,85M]) + 4 olay çapası — şimdiye kadarki en geniş
  determinizm kanıtı.
- ÜRETİCİ ÜRETİM ZİNCİRİ (Y386-Y388): GAP-4 bandında kelebek 5/5
  (RVA=0x5c69c5 ✓ b121) + 16 adımlık GERÇEK komut zinciri (f=[EDI]
  baytkod → xor EBX ROLLING KEY → add anlık → rol1/inc/not/ror1 →
  EBX-rulo + ESI ilerleme → fetch zinciri → [EBP] yazması → NOT/NOT/XOR
  → RVA) — yazma dökümü @#101.795.986 ile birebir. TOHUM DÜZELTMESİ:
  0xfffaec0a sabit değil, HESAPLANIYOR (ror1(not(inc(rol1(g+C))))).
  ROLLING-KEY BİRLEŞİMİ: üretici = SING iç-çevrimi VM ailesi.
- SING İŞÇİ GÖVDELER EVRENSEL YAPI (Y386-Y387): EBX rolling-key
  keşfi — dword borusu ECX = 0x4fea55aa − (f ^ EBX) [A1] / ror(−(f ^
  EBX),17)−1 ^ 0x271E77E2 [X2] — kapalı form 1228/1228 (imza-temelli
  tespitle) · bayt borusu 746/746 · BL-rulo 720/721 · terminal
  dispatch 634/634 (satır-kayması düzeltmesi Y389) · EBX kapanışı
  634/634 · ESI+4 ≈ bayt borusu (757/746) · 120 kanuni aile · 74 aile
  uçtan-uca %100.
- Tamamlanma: MOB 95,0→96,0 · SING 83,5→85,0 · GENEL 90,4→%91,6 ·
  çatlak yok.

---

# V432 — ON DÖNGÜ TEK KOŞUDA + ÜRETİCİ YAŞAMDÖNGÜSÜ + MODEL v3

## V432-1 — b123 ÜÇ EKSEN #6 + b124-b132 BONUS (Y390)
- Koşu v432u1 (bütçe 103,70M — Y385 üst-seviyesi: hedef + en kötü durum
  gövdesi + sonraki zincir + onun gövdesi; iz #101,0M'den 2.700.000
  satır Δ≠1=0; ortam v431u1 ile hizalı: V372_UZA0=0; pefile yeniden
  kuruldu).
- b123: yürüyüş @#102.274.829 (zincir +0 → 8/8) · taban 0x10779921 ·
  4.904 bayt · commit @#102.353.298 — denklem +0 (43/43) · crc
  0xd919b69b == statik → YASA 123/123 · gövde 16.0 talimat/bayt.
- BONUS: aynı iz b124-b132 — hepsi ÜÇ-EKSEN TAM (yasa 132/132 · denklem
  52/52 · zincir 17/17). Boyutlar 1 bayt (b125) → 31.712 (b124); b131
  tabanı PE başlığında (0x100000dc) — yasa bölge seçmiyor.
- ALTINCI çapa: 1.260.000/1.260.000 tam-band birebir [101,0M-102,26M) +
  4 olay çapası önek birebir — tarihin en genişi (önceki izin TAMAMI).
- b133 öngörüsü: @#103.712.491 (V433).

## V432-2 — ÜRETİCİ YAŞAMDÖNGÜSÜ YASASI (Y391-Y392)
- 5-İMZA (14/14): [EBP+4] akümülatörüne her döngüde: EAX_kolu
  (@0x10bbb5fa) → ECX_kolu (@0x10b6bd91) → RVA=NOT(ECX)^EAX
  (@0x10556666) → CRC (@0x106db47f) → TABAN=0x10000000|RVA
  (@0x105da89a) → yürüyüş bu tabanla başlar. GAP-4 [EBP]-bölgesi 251
  yazma çözüldü; crc yürüyüşten ÖNCE yazılıyor (öz-checksum yasasının
  KÖKÜ — 132/132'nin açıklaması).
- KOL-AND (14/14): ECX_kolu = NOT([EBP]_eski) & NOT([EBP+4]_eski) —
  gerçek komut zinciri 0x1059459c→0x10b6bd91 (mov/mov/not/not/and/mov).
- M=0x0605aa20 ÇÖZÜLDÜ (Y392): sabit değil — M_k = ECX_kolu_k −
  tohum_k; 0x0605aa20 yalnız GAP-4 aritmetiğiydi (0x0600962a −
  0xfffaec0a); izde hiçbir yazmaçta görünmedi (39.495 satır tam-band);
  V431-2d 0x106a0e62 etiketi junk-okumaydı (test bh,0xfa).
- KALAN (V433): EAX_kolu üretim zinciri (0x10bbb5fa kaynağı) +
  kol-değerlerin fetch akışından kapalı formu.

## V432-3 — İŞÇİ MODEL v3 (Y393-Y394)
- 120 aile: 59 TAM + 46 İMZA-KAÇAĞI + 15 YAPISAL-BAYTSIZ.
- Varyant avı (467 aday): 263 std 0x48 + 87 dec + 28 dec2 + 16 not →
  %84 dört dönüşüm sınıfıyla; kalan ~73 aday veri-bağımlı (V433).
- BL-rulo tek istisna: @#141.193.016 — BL 0xc0→0xc1 (+1, XOR değil).
- Betik disiplini (Y393): j+=1 eksikliği → aşama-zamanlama + iz pickle
  önbelleği (60 sn → 5 sn).

## Canlı + Arşiv
- Kampanya SING shard-0: 211/1303 · hit 0 (ağır birim + CPU paylaşımı).
- İndirme 18. tur: üç şema da 429; GitHub token'lı derin tarama (kod+
  repo+release) ayna YOK; GF CDN askıda; archive.org ana/web.archive.org
  000 (politika); download.gameforge.com 2023 desenleri 404.
- Tamamlanma: MOB 96,0→97,0 · SING 85,0→86,5 · GENEL 91,6→%92,8 ·
  çatlak yok.

## V433 — TUR ÖZETİ
### V433-1 — b133 ÜÇ EKSEN KESİN #7 + bonus (Y395)
- b133: @#103.712.491 (zincir 18/18 +0) · taban 0x106c435b · 18.708 B ·
  commit @#104.011.824 (denklem +0 53/53 · YASA 133/133 · crc 0x3c8fbf45
  == statik) · gövde 16.0 t/b.
- b134 (@104.051.318 · 29.717 B) + b135 (@104.566.289 · 843 B) üç-eksen
  TAM; b136 yürüyüş+zincir 21/21 (YENİ REKOR gövde 45.024 B — komit
  bütçe dışı, 189.665 insn fark).
- YEDİNCİ çapa: 2.700.000/2.700.000 tam-band (önceki izin TAMAMI —
  üst üste ikinci kez) + 4 olay çapası + Δ≠1=0 (4,15M satır).

### V433-2 — ÜRETİCİ ÜÇLÜ KOL YASASI: KAPALI FORM (Y396)
- EAX_kolu zinciri: not ecx/not eax/and ecx,eax (0x10bb16ff→0x10bbb5fa)
  — KOL-AND'in NOT'suz ikizi.
- ÜÇLÜ YASA: EAX_kolu=A&B · ECX_kolu=~A&~B · RVA=A⊕B ·
  TABAN=0x10000000|(A⊕B) — 18 benzersiz bant TAM (14 eski + 17/17 yeni).
- A = V431 dword borusu çıktısı (parmak izi 10/10, taze); B = OR-pay
  (önceki döngüden, yürüyüş−1.104, 8 komutluk röle) → zincirli-ikili-pay.
- Fetch köprüsü 28/28 — üretici durum makinesi fetch akışından beslenir.

### V433-3 — İŞÇİ MİNİMAL GRAMER: AİLE-DÜZEYİNDE KAPANIŞ (Y397)
- 46/46 kaçak imza ≤3 sabitle KAPALI (|G|=1:6 · 2:31 · 3:9) — veri-
  bağımlı imza YOK; sabit sözlüğü 25 değer (0x48/0x03/0x01/0x00 → 67/95; kuyruk 21 tekil).
- Sabitler kod-anlık-değeri değil (4/95) → fetch dword akışından.
- BL-hipotezi reddedildi (94/504 < %31 taban). '~73 veri-bağımlı aday'
  → çok-sabitli ailelermiş. İşçi v4: 59+46(100%)+15.

## Canlı + Arşiv (V433)
- Kampanya SING shard-0: 212/1303 · hit 0. İndirme 19. tur: 429 (devam).
- v414s3 bağımlılıkları v427u2'den deterministik geri-kuruldu (sha
  kayıtlı; kampanya iç assert'leri doğruladı — 819/819).
- Tamamlanma: MOB 97,0→98,0 · SING 86,5→88,0 · GENEL 92,8→%94,0 ·
  çatlak yok.

## V434 — TUR ÖZETİ
### V434-1 — b136 komit + b137-b141: tek koşuda 5 üç-eksen (Y398-Y399)
- b136: @#104.619.276 (zincir 22/22) · 45.024 B (rekor) · commit
  @#105.339.665 (denklem +0 56/56 · YASA 136/136 · crc 0x5845ff67).
- b137/b139/b140 üç-eksen TAM · b138 denklem+zincir TAM, crc alan sınırı
  (PE başlığı; üretici imzası 0x9f90bc71 == komit — öz-checksum runtime
  düzeyde TAM) · b141 zincir 27/27 (komit bütçe dışı, 34.648 kısa).
- Yasa 140/140 (kök düzey; statik alan 139/141 + b138 sınır) · denklem
  60/60 · zincir 27/27. SEKİZİNCİ çapa: 4.150.000/4.150.000 tam-band.

### V434-2 — A-ÇİZELGESİ + işçi sabit kökeni (Y400)
- A_k = img32[0x1074848f + 12×(k−120)] — .retard1 bölümü; b120-b141
  22/22 (b137-b141 ÖNCÜL). Çizelge: geri 97 girdi (b23'e dek), ileri
  300+ (b419+). B-payı X/Y dword'larından (kesin formül V435).
- İşçi sabitleri: bellek-yüklemeleri (lodsb [ESI]) — yığın çizik bölgesi
  0x2f6e8a-98, imza-başına %100 kararlı; kod-imm ve BL-türevi çürütüldü.

## Canlı + Arşiv (V434)
- Kampanya: 213/1303 · hit 0. İndirme 19. tur: 429 (6 deneme).
- Arşiv: a418100 → 8a/8b/8c/8d (v434u1 iz sha kanıtlı 5,12M satır).
- Tamamlanma: MOB 98,0→98,5 · SING 88,0→88,5 · GENEL 94,0→%94,5.
