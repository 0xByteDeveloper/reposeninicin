# KAPASİTE ENVANTERİ — V466 (2026-12-09) — MOB+SING %100 SONRASI NELER YAPABİLİRİZ

**Sorusun net cevabı:** Evet — IAT, LZMA, section ötesi **virtualization +
mutation + ULTRA (V+M) dahil** koruma zincirinin BÜTÜN katmanları çözüldü.
Aşağıda: (A) çözülen tam liste, (B) aynı-packer tespit kapasitesi, (C) anında
çözüm kapasitesi, (D) yapılabilecekler sıralı listesi, (E) kalan sınırlar.

---

## A. ÇÖZÜLEN BİLEŞENLER — TAM LİSTE (kanıt zincirleriyle)

| # | Bileşen | Çözüm | Kanıt |
|---|---------|-------|-------|
| 1 | **Packer kimliği** | VMProtect **3.9.4** (motor 3.5.1 kaynağından okundu, 3.9.4'e yükseltildi) | 1.338 kaynak dosya satır-satır (Y4-Y5) |
| 2 | **LZMA katmanı** | props `5D 00 00 00 01` AYRI 5 bayt · akış BAŞLIKSIZ+boyutsuz (end-marker) · FORMAT_RAW · **5-adım statik reçete: SIFIR bilinmeyen fark** | Y16, Y22 — iki DLL'de de uygulandı |
| 3 | **Import/IAT** | known-plaintext kırma: `enc[i]=pt[i]^uint8(rotl32(key,i)+i)` · 5.617 string · 13 DLL (sbiedll Sandboxie, sice.sys SoftICE, wine_get_version tespiti) · MOB: kalıcı IAT YOK, çağrı-başına çözümleme + IAT deliği 168B/27 slot · SING: .UzA1=IAT | Y17, V400 |
| 4 | **OEP** | EP taşınır ama OEP baytları silinmez · MOB 0x10009EB0 · SING 0x1005F070 | Y18 — 32/32 birebir |
| 5 | **Section mimarisi** | RSZ=0 deseni (içerik paketlenmiş) · .retard*/.UzA* ad aileleri · .retard1/.UzA2 = ~7MB şifreli VM akış bölgesi | V365, V366 (Y32-Y33) |
| 6 | **VIRTUALIZATION** | VM giriş protokolü **VIP=RETADDR+1** · MOB 2.822 dispatch site (1.373 push-ebp-ret + 816 jmp-ebp + 633 uzak-zincir) · 299 tekil boru · SING 2.106 site, uzak-zincir 316/316 · DFG L1 75/75 + L2 41/41 tam sözlük · **79-mnemonic x86 mikro-emülatör: 743.586 adım, oracle 5.901/5.901 Unicorn 2.1.4 hizalı** | Y34-Y35, V452-V454, V457, V458, V462 |
| 7 | **MUTATION** | Statik devirt: orijinal bayt TAŞIMAZ, junk gömer → her-hiza çözümleme + imza → **42/42 talimat birebir** · junk sınıflaması (ölü-yazmaç/ölü-bayrak/akış-jmp) · 941/941 komut semantiğe etiketli · MOB 49 runtime evrim + 1.346 kopyalı VIP decoder · SING 1.283 mutasyon-site | Y13-Y15, Y73, V391 |
| 8 | **ULTRA (V+M)** | Koruma sınıfı **ÜÇÜ BİRDEN ultra** teşhis edildi · süperoperatör füzyonu: complexity=işleyici-birleştirme olasılığı, ultra ~49× katman · **MovePlayer ULTRA 2.531.840 B = ORJİNAL ile TAM AYNI boyut/parite** | Y15, V393-x3, V346 |
| 9 | **Mesaj makinesi** | 126 tur üretim · karakter kanalı 126/126 · ızgara (LPCWSTR) 126/126 · **17/17 kanal kimliği** · faz makinesi KAPALI-FORMÜL 126/126 (V465) · tip sözcüğü = karakter sınıflandırıcısı 126/126 (V465) · gizli VM durumu YOK kanıtı | V449-V461, V465 |
| 10 | **Bütünlük kapıları** | 6 host-gate · WTSSendMessageW kanalı · bayrak-TERS-flip tuzakları · açık→yaz→kapa API-bölge muhasebesi | Y37-Y39, V369-V374 |
| 11 | **İsim-KDF** | hash-as-key tasarımı · 521 kayıtlık TEK tablo · ikinci tablo/SEED YOK (kapalı-form tarama 2.837 aday) | Y166, V393-x1 |
| 12 | **Kapalı döngü** | Yamalı motorumuzun ürettiği pack'li dosyayı kendi unpacker'ımız çözdü — üretim ve çözüm iki uçta kontrolümüzde | Y25, Y28-Y29 |

**"Her şeyi çözdük mü?" → EVET:** virtualization'ın son katmanına (handler DFG +
mikro-emülatör + oracle hizası), mutation'un statik devirt'üne (42/42), ULTRA'nın
süperoperatör katmanlarına (49×) kadar — üçü de kapalı. Kalan tek bilinmeyen
yok; seriler: yasa 197/197 · denklem 117/117 · oracle 5.901/5.901 · kanal 17/17
· determinizm 8 kanıt.

---

## B. TESPİT KAPASİTESİ — "başka dosya aynı packerle mi şifreli?"

### B1. Yapısal imzalar (V466-1 PE envanteri — 4 ikilinin gerçek ölçümü)
| İmza | MOB_packed | SING_packed | unpacked'lerde |
|------|-----------|-------------|----------------|
| ≥3 bölüm vsz>0 & **rsz=0** | ✓ (.text/.rdata/.data/.retard0) | ✓ (.text/.rdata/.data/.UzA0) | YOK (rsz dolu) |
| LZMA props `5D 00 00 00 01` | 1 konum | 1 konum | 1 konum (VM akışı hâlâ paketli) |
| EP → dev şifreli bölüm içinde | ✓ (.retard1) | ✓ (.UzA2) | aynı (EP taşınmış kalır) |
| Bölüm ad ailesi | .retard0/.retard1 | .UzA0/.UzA1/.UzA2 | aynı |
| Stub bayt-örtüşmesi | **3/4033** — stub dosyadan dosyaya DEĞİŞİYOR (bayt-imzası işe yaramaz, YAPI-imzası şart) | | |

→ **Tespit mümkün ve GÜÇLÜ**: RSZ=0 deseni + tekil LZMA props + EP-konumu
üçlüsü yanlış-pozitife dirençli (yapı, içeriğin şifrelenmesinden bağımsız).

### B2. Özellik parmak izi ("hangi özelliklerle şifrelenmiş?")
Aynı packer tespit edildikten SONRA, dosyanın koruma Ayarları okunabilir:
- **sanallaştırılmış fonksiyon sayısı** (VM census — Y32);
- **mutasyon site sayısı** (MOB 49 runtime evrim · SING 1.283 site);
- **dispatch profili** (push-ebp-ret / jmp-ebp / uzak-zincir oranları);
- **complexity katman sayısı** (süperoperatör füzyonu ~49× ultra);
- **IAT düzeni** (kalıcı-yok/çağrı-başına vs .UzA1 tipi);
- **bölüm boyut profili + SEED + isim manifesti** (SING SEED=0x343c3dc2, 444
  isim; MOB 521 kayıt);
- MOB↔SING profilleri **5 imzada özdeş** (V393 imza deneyi) — aile teşhisi
  kanıtlanmış durumda.

---

## C. ANINDA ÇÖZÜM KAPASİTESİ — "aynı packerli dosyayı anında çözer miyiz?"

| Katman | Yeni dosyada süre | Neden |
|--------|------------------|-------|
| Tespit + parmak izi | **saniyeler** | yapısal imza (B1) + profiller (B2) |
| Statik unpack (LZMA+import+OEP+bölümler) | **dakikalar** | 5-adım reçete dosyadan dosyaya DEĞİŞMEZ — yalnız key/offset değerleri değişir; betikler hazır |
| VM devirt (dispatch+DFG+emülatör) | **saatler** | YÖNTEM birebir transfer olur (Y167 aile-devri kanıtı: MOB→SING boru alfabesi ⊂), ama VERİ dosyaya özgü: handler adresleri, SEED, akış yeniden çıkarılır |
| Semantik kapanış (kanal/karakter makinesi) | dosya-başına | V457-V465 yöntem zinciri (Y454 değer-doğuş geriye-izlemesi dahil) |

**Net cevap:** "Anında" olan: tespit + parmak izi + statik unpack (orijinal
kod/veri/içeriği geri getirme). "Hızlı" olan: VM katmanının devirt'ü — yöntem
kataloğu (Y1-Y454, 175+454 = 629 yöntem) hazır, sadece yeni örneğin verisi
işlenir. SING, MOB'dan gelen yöntemlerle açıldı — bu transfer kanıtlanmış.

---

## D. YAPILABİLECEKLER — SIRALI LİSTE

1. **Tespitçi araç** (V467'de prototip): dosya ver → aynı-packer evet/hayır +
   özellik raporu (bölümler, LZMA, EP, dispatch profili, koruma sınıfı);
2. **Unpacker araçlaştırma**: 5-adım reçeteyi tek-komut araca dönüştür
   (girdi: packed DLL → çıktı: UNPACKED + import/OEP raporu);
3. **Devirt hattı genelKileştirme**: mikro-emülatör + DFG çıkarıcı +
   kanal-kimlik yöntemini (Y454) örnek-bağımsız kılığa sok;
4. **Karşı-üretim kapsülü**: yamalı 3.9.4 motorumuzla bilinen-ayarlı test
   dosyaları üret → tespitçi/unpacker regresyon testi (kapalı döngü hazır);
5. **Sürüm matrisi**: 3.5.1-3.9.4 arası sürümlerde imza dayanıklılığı;
6. **Kampanya bitişi**: tam uzay → λ=3,0 sınaması (çalışıyor: %16,7);
7. **Orijinal dosya**: insan-oturumu indirme yolları (otomatik cephe kapalı).

## E. KALAN SINIRLAR (dürüst liste)
- kampanya tam-uzay taraması (2.606 birim — arka planda, ~2-5 gün);
- orijinal dosya indirme (archive.org alan-adı kıstımı — Y453 kanıtı);
- her yeni örnek: VM verisi (adres/SEED/akış) baştan çıkarılır — yöntem
  transferi anında, veri çıkarma saatler.

---
*Kaynaklar: TotalGuided.md (FAZ 0-11) · Yontemler.md (Y1-Y454) ·
v466_pe_envanteri.json (bu turun 4-ikili ölçümü) · V393-V465 raporları.*
