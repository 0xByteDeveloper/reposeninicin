# DEV PROJECT GUIDE — vmp394 Monorepo Ana Rehber

**Sürüm:** 1.7 (V477, 2026-12-11) · **Sahip:** Yönetim → araç ekibi (ben) · **Dil:** Türkçe
**Kapsam:** MOB + SING çift-hedefinin %100 çözümünden çıkan 467 sürümlük bilgiyi,
hiçbir boşluk bırakmadan, katmanlı ve makine-denetlenebilir bir projeye dönüştürmek.
**V471 genelleme kanıtı:** ilk aile-DIŞI canlı örnek (IMGUIM çifti) uçtan-uca çözüldü —
tespit 3/5 (doğru davranış) · 7 akış decode · profil sınıflaması · EXE-OEP yolu ·
çift-doğrulama (veri bölümleri bayt-özdeş, CRT 32/32).
**V473 Aşama H kapanışı:** IMGUIM import-koçanları referanslı geri-yazımla
752128/752128 bayt-özdeş kapandı (408 ff-koçanı + 12 IAT-erişim + 1 EP-thunk);
SING2 (Singularity.vmp.dll, .fyb ailesi) 5. örnek olarak matriste — tespit 5/5,
iç-tutarlılık kanıtı (özgün çift YOK).
**V474 Aşama H adım-3 ilk dilim:** REFERANSSIZ devirt araçta — e8→VM envanteri
(IMGUIM 437 ⊇ 411 · SING2 1.166), stub anatomisi (decoy-yama · aile parmak
izi · derin-imm kopya-başına benzersiz → kimlik aritmetik zincirde, Ö59),
dinamik isim kayıtları (18/21 DLL referanssız kurtarıldı); V473-2b anatomi
okuma hatası düzeltildi (Ö60 — dürüst rapor).
**V477 H4-2b KAPANIŞI (bu sürüm):** import korumasının isim şifresi
referanssız kırıldı — kayıt dizisi (.]9M, 12-bayt [dll][isim][T]) +
konumsal-XOR anahtar-akışı (Y463) + çapa-oylamalı K önyüklemesi (Y464,
özgün dosya YOK): koçan↔API **ad** bağlaması %94,5 referanssız /
%99,5 tam-K · 266 girdilik import tablosu · FULLUNPACK v2 .text
2284→53 bayt. K-kuyruğu (33+) ve çalıştırılabilirlik H4-2c'de.
Strateji belgesi: download/GOD_SSS_TIER_REHBERI.md (yeni).

> **İlke 1 — Kayıp yok:** Her formül, kanıt ve yöntem ya `doc/` (insan-okur), ya
> `knowledge/` (makine-okur), ya `vmp394/` (çalışan kod) içinde yaşar. Üçü
> çapraz-denetlenir; tek gerçeğin üç yüzü.
> **İlke 2 — Kanıt izi:** Araç hiçbir sayıyı "inanıyorum" diye yazmaz; her çıktı
> alanı `kanit:` referansı taşır (Y-numarası + V-raporu + ham ofset).
> **İlke 3 — Salt-okur:** Girdi dosyasına tek bayt dokunulmaz; her çıktı
> `out/<sha256>/` kum havuzına yazılır.
> **İlke 4 — Altın standart:** Her aşamanın kabul testi, gerçek ikililer üzerinde
> bayt-özdeşlik (sha256) veya tam-sayı eşitliğidir.

---

## 1. PROJE ÖZETİ — NEDEN BURADAYIZ

**Hedef ailesi:** VMProtect 3.9.4 (motor 3.5.1 kaynağından türetilmiş), 32-bit DLL,
yapılandırma profilleri: MOB (.retard* bölümleri, çağrı-başına IAT) ve SING
(.UzA* bölümleri, .UzA1 IAT + isim-KDF SEED).

**Çözülmüş 12 bileşen** (KAPASITE_ENVANTERI.md A-tablosu): packer kimliği · LZMA ·
import/IAT · OEP · section mimarisi · virtualization · mutation · ULTRA (V+M) ·
mesaj makinesi · bütünlük kapıları · isim-KDF · kapalı döngü. **Kalan bilinmeyen
yok** (seriler: yasa 197/197, denklem 117/117, oracle 5.901/5.901, kanal 17/17).

**Bu projenin işi:** Bu bilgiyi (a) arşivlemek değil — (b) **çalışan, testli,
kanıt-izli tek-komut araca** dönüştürmek ve (c) yeni dosyalar için katmanlı
çözüm hattı (saniyeler: teşhis → dakikalar: statik unpack → saatler: VM devirt
tohumu) kurmak.

**V468 bugünkü canlı doğrulama (yeni ölçümler, bu rehberin teknik çekirdeği):**

| # | Ölçüm | Sonuç | Kaynak |
|---|-------|-------|--------|
| Ö1 | Tespitçi S1-S5, 4 ikili + 3 negatif | 7/7 (2 TP 5/5, 2 ACILMIS, 3 negatif) | V467, bugün tekrar |
| Ö2 | PACKER_INFO tablo keşfi: `<props_RVA><00000005>` deseni | MOB tablo@0x22f86c · SING@0x255789 — **Src alanı RVA uzayında** | V468-0b |
| Ö3 | Tablo yapısı | 5 girdi: [0]=props(Dst=5) + 4 akış; sonrası rastgele (şifreli bölge) → girdi dizisi ilk geçersiz src'de biter | V468-0b |
| Ö4 | LZMA FORMAT_RAW decode | MOB 4 akış: .text 1.088.512 · .rdata 161.792 · .data 125.440 · .retard0 4.177.920 B — dördü de altın bölüm RSZ ile tam eş | V468-0b |
| Ö5 | SING decode | .text 544.768 · .rdata 862.720 · .data 375.296 · .UzA0 3.467.776 B — dördü tam eş | V468-0b |
| Ö6 | Tam akış eşitliği (bayt-bayt, tüm uzunluk) | **8/8 TRUE** (kod: v468_0d) | V468-0d |
| Ö7 | Başlık difi (packed→altın) | YALNIZCA 8 alan: 4 bölümün RSZ+PointerToRawData — EP ve diğer tüm başlıklar değişmez | V468-0d |
| Ö8 | Malzemeleştirme kuralı | RSZ=len(akış) (0x200 hizalı) · ham ofset = son mevcut ham uçtan sıralı append | V468-0d |
| Ö9 | OEP 32/32 | MOB @RVA 0x9EB0 · SING @0x5F070 — decoded vs altın birebir; **maskeli prolog imzası `55 8B EC 83 ?? 0C 01 75`** (DllMain: push ebp; mov ebp,esp; sub\|cmp [ebp+0Ch],1; jne — 6D/7D iki varyant, bkz. Ö13) | V468-0c |
| Ö10 | Import dizilimi | Akış-içi DÜZMETİN (MOB .rdata: ntdll/python27/shcore/user32/xinput×6 · .retard0: sbiedll!) — Y17 rotl32 şifresi bu iki dosyada KAPALI, fallback olarak kalır | V468-0c |
| Ö11 | SING .UzA1 = IAT işaretçi tablosu | ham 0x400, 0x800 B, 89 sıfır-olmayan bayt; dword'lar geçerli RVA'lar (0x569c48, 0x764700...) | V468-0c |
| Ö12 | OEP dword packed içinde | YOK (ne VA ne RVA biçiminde) → OEP keşfi prolog-taraması + aile-bilinen-değer + 32/32 doğrulama ile | V468-0b |
| Ö13 | DllMain prolog İKİ varyant | MOB `83 6D` (sub) · SING `83 7D` (cmp) → desen MASKELİ: `55 8B EC 83 ?? 0C 01 75`; MOB taramasında 2 aday çıkar (0x9EB0✓ + 0xCF901) → çoklu-aday protokolü gerekli ve çalışıyor | V468-A6 |
| Ö14 | Y17 çapa dersi | şifreli metin düz-metin baytıyla ÇAPALANAMAZ (enc[0]=pt[0]^key[0]) — tam ofset taraması zorunlu; pt[0]-çapalı ilk tarama yanlış negatif üretti (keşif turundaki 'ham dosyada bulunamadı' sonucunun gerçek nedeni) | V468-A6 |
| Ö15 | Y17 kısa-kayıt belirsizliği | tüm kayıtlar <24 B ise key[1] altı biti YAPISAL OLARAK belirsiz (rotl32 LSB penceresi j=24'e ulaşamaz) — eşdeğer key sınıfı tabloyu özdeş çözer; ≥25 B tek kayıt belirsizliği kaldırır; zincir-filtre (V334) 3-dilimde ZORUNLU | V468-A6 testi |
| Ö16 | Tohum site envanteri (statik, izsiz) | MOB .retard1 **2.970** (+%5,2 / hedef 2.822) · SING .UzA0 **1.997** (−%5,2 / hedef 2.106) — kilitlenen kurallar: ret-C2/C3 geçiş + lodsd aday + lods-evrim-eax akış filtresi + evrim-pencere 6 + jcc yalnız işaretsiz (ja/jae/jb/jbe) | V469-0a..0d |
| Ö17 | Tramplen kataloğu (statik keşif) | MOB 4 tramplen: 0x70aab2·0xbc5cd8 (Y161 bilinen ✓) + 0x6db84c·0x613cd9 (yeni) · SING 0x45dd13 (Y167 bilinen ✓) + 2 yeni — yakınsama ~320/site dengeli | V469 canlı |
| Ö18 | x86mini ↔ capstone paritesi | küme-paritesi **%99,3 (MOB) / %99,5 (SING)** — 4,1 M talimat; farklar birkaç baytta iyileşen desync; capstone'dan türetilen gömülü tablolar: FPU mod=3 (364/512), FPU-bellek geçersiz (4 satır), grup /reg, 67-öneki | V469-1..2 |
| Ö19 | Y158 süpürme alfabesi dersi | lodsd aday kümede DEĞİLSE SING −%8'de takılır (Y167'nin 'TÜM [esi/edi] yükleme' sözcüğü harfiyen doğru) · ret-iptal katı kuralı −%16 maliyetler (junk-ret geçişi doğru) | V469-0 |
| Ö20 | Yükleme-sınır dersi (test) | yürüyüş sınırı son_rva HARİÇ tutar — tramplen bölüm son hizada olursa site kaybolur (sentetik fikstürde yakalandı: 2≠3 → tramplen +2 bayt kuyrukla çözüldü) | V469 test |
| Ö21 | Kapalı döngü bağımsız-paritesi | V468-0d malzemeleştirme kuralı İKİ bağımsız kodlamada (uretici._altin_kur ↔ asama_bolum) **5/5 ayarda bayt-özdeş** — kural metni belirsiz değil | V470 |
| Ö22 | Kapsülün ilk koşuşta yakaladığı İKİ ölü-yol hatası | (a) Mod B fallback KB yolu yanlıştı (`import.bilinen_metin_listesi` → doğru: `import.mod_b_sifreli_y17.bilinen_metin_listesi`) — V468'in 27 testi bu yolu hiç koşmamıştı; (b) x86mini tampon-ucu: işlenenleri bölüm sonunu aşan talimat (son baytta jcc disp8) IndexError üretirdi → `j>n` → 1-bayt skipdata koruması — 66 yeşil testin gizlediği iki hata, kapsül ilk koşuşta buldu | V470 |
| Ö23 | Akışsız rsz=0 bölüm dokunulmazlığı (canlı) | 5 sanal bölümden biri PACKER_INFO'da karşılıksız bırakıldı → çıktıda rsz=0 olarak KALDI; tespit yine 5/5 — kural §5.3 adım-2'nin ilk uçtan-uca kanıtı | V470 Ayar E |
| Ö24 | Hizasız akış yolu (canlı) | akış uzunluğu 0x1234 (0x200 hizası dışı) → rsz 0x1400 + 0xCC bayt sıfır-dolgu — risk tablosundaki 'düşük olasılık' yolu artık kalıcı regresyon testi | V470 Ayar D |
| Ö25 | Çoklu-aday + insan-onayı protokolü (canlı) | yem aday 0xCF901 (gerçek MOB'daki ikinci adayın RVA'sı) ile 2 aday → `--oep-duzurt` REDDEDİLDİ (yanlış-EP koruması B6), unpack kendisi TAM; doğrulanmış adayda (Ayar A) EP yazımı çalıştı | V470 Ayar A/D |
| Ö26 | İsim-yapışması dersi (üretici) | düzmetin isim bloğu öncesinde rastgele bayt varsa regex uzar ('ud3d9.dll' yanılsaması) — üretici öncü NUL yazar; gerçek dosyalarda NUL-sonlu kayıt düzeni sorunu doğal çözer | V470 test 06 |
| Ö27 | IMGUIM bölüm mimarisi (aile-dışı) | 6 özgün bölüm rsz=0 akış + .Okv (10,4 MB VM bölümü, O DA sikıştırılmış!) + .]9M (EP bölümü, ham 0x1205E00) + .rsrc korunmuş (0x600→0x200 yeniden-inşa) + .reloc YOK — 10 bölüm vs özgün 8 | V471-0a |
| Ö28 | IMGUIM akış↔özgün eşitliği | .data/.tls/.00cfg BAYT-ÖZDEŞ; .text %99,5 özdeş; .rdata 809 B / .idata %62,8 fark — veri bölümü kanıtı: decode doğruluğu bölüm tipine bakmaksızın | V471-0b |
| Ö29 | IMGUIM PACKER_INFO | 8 girdi (props + 7 akış) · tablo ham 0x26bb5c · Src=RVA uzayı — aile formatı BİREBİR (girdi sayısı değişken: 4→7) | V471-0a |
| Ö30 | props tekil konum | IMGUIM 0xbd6cae (.]9M içinde) — üç gerçek örnekte de TEK aday; motor çekirdeği (3.5.1-türevi hat) örnekler-arası özdeş | V471-0a |
| Ö31 | EXE girişinde DllMain YOK | IMGUIM OEP taraması aile imzasıyla BOŞ çıktı — DLL_PROCESS_ATTACH sınaması DLL'e özgü; EXE yolu için CRT imzası gerekli (Ö41) | V471-0a |
| Ö32 | Sürüm dizesi YOK | '3.6/3.7/3.8' bulguları şifreli bölgede rastgele baytlar — dosya-içi güvenilir sürüm göstergesi yok; sürüm ekseni yalnız external örnek kümesiyle (universalAllver) | V471-0a |
| Ö33 | IMGUIM .x' = kalıcı IAT | 256 dword · 19'u VM bölümüne işaret · 236 sıfır — SING .UzA1 ile aynı yapısal rol | V471-0c |
| Ö34 | .rsrc yeniden-inşa | özgün rsz 0x600 → paketli 0x200; içerik FARKLI — VMProtect kaynakları yeniden kurar (beklenen davranış, hata değil) | V471-0a |
| Ö35 | Sanallaştırma ayak izi | .text 752.128 B → ham fark 2.284 B (%0,30) · 162 işlev bölgesi (3.667 B) — KOYU tahmin değil ÖLÇÜM: ilk kez özgün çift eldesiyle | V471-0b |
| Ö36 | Koçan desenleri | 153/162 saf import-koçanı: 4× ff25 + 149× ff15 → push-reg/e8-call VM'ye — koruma sınıfı: PAKETLEYİCİ + IMPORT-KORUMA (kod sanallaştırması değil!) | V471-0c |
| Ö37 | .Okv akışı başı | özgün .rsrc/.reloc içermez — saf VM verisi; kaynak/reloc ayrı işlenmiş | V471-0b |
| Ö38 | .rdata/.idata difi | .rdata 809 B/8 bölge (IAT-vari tablolar) · .idata 5.147 B/%62,8/146 bölge — import dizini YOK EDİLMİŞ (runtime'da VM çözücude yeniden kurulur) | V471-0b |
| Ö39 | OEP statik kurtarımı (bu profil) | EP thunk 0x1a9b çözülmüş .text'te DURUYOR ama rel32 VM'ye yöneldi (0x27efd7 .Okv); CRT başlangıcı 0xb1dcd bayt-özdeş sağlam | V471-0c |
| Ö40 | EXE-CRT imzası | e8????????e9????????cccc → 3 aday (gerçek 0xb1dcd listede); MOB/SING çözülmüş .text'inde 0 aday — yanlış-pozitif yok | V471-0c canlı |
| Ö41 | IMGUIM OEP doğrulaması | sha-anahtarlı bilinen-dosya + CRT 32/32 birebir + thunk raporu (hedef_crt=yanlış, dürüst) — DOĞRULANDI; EP yazımı özgün başlık değeri 0x1a9b | V471-0c |
| Ö42 | Tohum IMGUIM'de | 825 site (.Okv) + 771 (.]9M) = 1.596 — aile ölçeğiyle uyumlu; VM çözücü bayt kodu gerçek | V471 canlı |
| Ö43 | Profil parmak izi | MOB/SING/IMGUIM üç profili YAPISAL alanlarla kesin ayrılır (dll/akis_sayisi/ad_ailesi/kalıcı_iat/idata/reloc) — matris 4 örnek × tamam, 0 uyumsuz | V471 matris |
| Ö44 | SING2 tespiti (4. gerçek örnek) | Singularity.vmp.dll (.fyb ailesi) tespit 5/5 — .fyb KB ad-ailelerine eklendi; bölüm mimarisi SING'in birebir paraleli (.text/.rdata/.data rsz0 + .fyb0 VM + .fyb1 kalıcı-IAT + .fyb2 EP-bölümü + .reloc + .rsrc) | V473-0 |
| Ö45 | SING2 OEP | 0xc81a0 TEK aday — DllMain maskeli imza (83 7D 0C 01 75, SING cmp varyantı); aile-bilinen değerle eşleşme yok (sha KB'de değil) → insan onayı bekler (B6) | V473-0 |
| Ö46 | SING2 kalıcı-IAT rol paraleli | .fyb1: 640 dword, 35 nonzero, 32 geçerli-RVA ve 32'nin 32'si .fyb2'ye (EP bölümü) işaret ediyor — eski .UzA1→.UzA2 30/31 ile birebir aynı yapısal rol | V473-1 |
| Ö47 | SING2 reloc KORUNMUŞ | 122 blok · 185 tip-3 HIGHLOW — eski SING ile ÖZDEŞ sayı; 0x1337 tek tip-1 işaretleyici (temizlik değil) — ilk okuma yanılgısı ham-veri çözümlemesiyle düzeltildi | V473-1 |
| Ö48 | SING2 .rsrc | paketli-yeni vs paketli-eski 3/512 bayt farklı — aynı yazılım soyu; Ö34 paraleli (kaynaklar yeniden kurulur) | V473-1 |
| Ö49 | SING2 kimlik dizileri | decode .rdata: xinput1_1..1_4+xinput9_1_0 (MOB paraleli) + [Singularity]+Metins+metin2_map_c1 · decode .fyb0: sbiedll.dll (MOB .retard0 paraleli) · CRT dizileri (TLOSS/SING/DOMAIN) | V473-1 |
| Ö50 | SING2 farklı-bina kanıtı | decode .text ↔ eski UNPACKED .text 4K-blok örtüşmesi 0/204 — aynı yazılımın FARKLI (daha büyük) binası; .text %54 · .data 16× büyümüş; dürüst rapor: özgün çift YOK | V473-1 |
| Ö51 | Matris 5 örnek | MOB+SING+SING2+IMGUIM×2: 4 tamam, 0 uyumsuz; motor sabiti dört örnekte özdeş (props MOB 0x1978c3 · SING 0x202ed9 · IMGUIM 0xbd6cae · SING2 0x72c68e) — universalAllver 2/12 | V473 matris |
| Ö52 | IMGUIM koçan ölçeği (düzeltme) | özgün .text'te 1179 ff25/ff15; 1097'si geçerli IAT-slotlu; 408'i VM'ye yönlenmiş (e8±push-reg), 689'u BAYT-AYNI kalmış — VMP seçici koruma; V471'in "162 bölge" kümeleşmiş sayımdı, gerçek değişim noktası 421 | V473-2 |
| Ö53 | IAT dizini kurtarma (referans) | özgün EXE'de DataDirectory.ImportTable RVA=0 — descriptor'lar .idata içinde NameRVA→ASCII-dll işaretleriyle GERİ bulundu; OFT+IAT 336 slot; ff25/ff15 operandları VA'dır (ImageBase düş) | V473-2 |
| Ö54 | IAT geri-yazım kapanışı | 408/408 ff-koçanı özgün baytlarla geri yazıldı → birebir; ikinci tur 13 bölge (12 mov reg,[IAT] 8b/a1 + 1 EP-thunk Ö39) → .text 752128/752128 BAYT-ÖZDEŞ | V473-3 |
| Ö55 | IMGUIM koruma sınıfı KESİNLEŞTİ | .text'in %100'ü geri-yazılabilir import-koçanı+IAT-erişimi — kod sanallaştırması YOK (V471 hipotezi ölçümle kesinleşti); VM girişleri (411) mutasyon-şifreli, doğrusal çözümlemeye dirençli (ULTRA sınıf) | V473-2/3 |
| Ö56 | Decoy-yama yapısı | stub'ta ilk e8'den sonraki kod DECOY — sev-1 bloğu `9c 81 44 24 04 <imm32>` (pushfd; add [esp+4],imm32) dönüş adresini yamar, gerçek akış derine gömülür (canlı: CreateWindowExW stub 0x42dc7c→0x46fd82, ret 0x42dc82→0x3C7545) — doğrusal serim yanlış negatif üretir | V474-1 |
| Ö57 | Import yeniden-kurulum verisi (referanssız) | paketli-ham bölümlerde hint/name kayıtları + DLL adları: IMGUIM 18 DLL (özgün setin TAMAMI) + 19-23 isim — .x' kalıcı-IAT'nin işaret ettiği DİNAMİK küme; STATİK küme isimsiz → hash-çözücü; decode .idata 0/168 ad (16-bayt şifreli kümeler — orijinal yapı YOK) | V474 |
| Ö58 | Referanssız envanter | decode .text'te e8→VM-bölümü taraması: IMGUIM 437 aday (referanslı 411'in TAMAMI + 26 aday-operand; testle kapsam kanıtlandı) · SING2 1.166 (697 koçan-tarzı) | V474 |
| Ö59 | Kimlik aritmetik zincirde | gömülü/derin imm32'ler kopya-başına benzersiz (IMGUIM 191/193 · SING2 560/581; çoklu kopyalarda kesişim YOK); basit hash aileleri EŞLEŞMEDİ (crc32 · rol/ror±add/xor · çarpma ×7 girdi biçimi) → çözüm EMÜLATÖR (Y73 handler çözümü) | V474-1..4 |
| Ö60 | Anatomi düzeltmesi (dürüst rapor) | VM bölümü rsz=0 → baytlar yalnız DECODE akıştan okunur; V473-2b/2c ham-yanlış-ofset okumuştu ("ilk-bayt düzgün-rastgele" geçersiz); doğrusu: IMGUIM push/e8-ağırlıklı · SING2 %99,6 NOP(0x90) öncüllü — aile parmak izi; VIP=RETADDR (Y34-Y35) SING2'de görünür | V474 |
| Ö61 | x86-32 alt-küme emülatörü | vmp394/emulatu.py (~1000 satır · 24 birim testi): tam bayrak semantiği · SIB/disp32 · seyrek sayfa + yumuşak mod + yazma günlüğü; canlı kanıt: `xchg esi,[esp+ebx+0x8e756a5e]` sabit iptali [esp+0x10] — V474'ün "hatalı erişim" sandığı yığın-içi gerçek erişim | V475-2 |
| Ö62 | Dönüş adresi tiyatrosu | stub retaddr'ı argüman yuvasına DEPOLAR (SIB-iptalli xchg) sonra geri koyar — kimlik kanalı SABİTLERDE; leke izi bellek-yuvalarından taşınır (yazmaç→yuva→yazmaç); sabit-tohumlu leke eklendi | V475-2 |
| Ö63 | Belirsizlik-izli ÇATAL arama | çağıran yazmaçları/argüman/sıfır-yük belirsiz; belirsiz dalda İKİ yön de aranır (geri-sarmalı DFS); kod-içi dolaylı call/jmp zincir halkası olarak İZLENİR; deterministik terminal (belirsizlik=0) = kimlik adayı — IMGUIM 14/80, ayrışma 14/14 tekil | V475-3/4 |
| Ö64 | Bağlama dürüst raporu | deterministik kimlikler koçan-başına tekil (ad yok) → ≥%90 ad-bağlama bu tur KARŞILANAMADI; küme-oylama/terminal-saflığı denemeleri tekil-küme yanılsaması gerekçesiyle REDDEDİLDİ; ad bağlama = çalışma-zamanı tablosu çözümü (H4 adım-2) | V475-4 |

---

## 2. KİLİTLİ MİMARİ KARARLAR (15/15 — yönetim devri, 2026-12-10)

| # | Karar | Seçim | Gerekçe |
|---|-------|-------|---------|
| K1 | Repo şekli | **Monorepo** — tek kök: `doc/ knowledge/ vmp394/ tests/` + mevcut `download/` (V-rapor arşivi), `scripts/` (V-betikleri), `work/` (ikili+kum havuzu) | Tek git deposu, tek doğruluk kaynağı; 402MB work/ taşınmaz |
| K2 | Rehber yapısı | **Ana+detay** — bu dosya (mimari+yol haritası) + `doc/BL_01..BL_12` bileşen dosyaları | 12 bileşenin her biri kendi dosyasında derinleşir; ana rehber okunabilir kalır |
| K3 | Bilgi tabanı | **MD+YAML** — `knowledge/*.yaml` makine-okur (mini-ayrıştırıcı, sıfır bağımlılık) + MD insan-okur; `tests/test_kb.py` çapraz-tutarlılık denetler | Drift imkânsız: test YAML↔MD↔kod üçlüsünü bağlar |
| K4 | V468 kapsamı | **Tohumlu** — D-2 çekirdeği (teşhis→LZMA→bölüm→import→OEP→PE) + unpack sonrası handler/dispatch taraması ve DFG tohum raporu | "Dakikalar" katmanı eksiksiz + "saatler" katmanına köprü |
| K5 | CLI | **Tek komut** — `python3 -m vmp394 unpack <dosya> [--stage ...] [--json]` | Tek giriş noktası; aşamalar `--stage` ile seçilir |
| K6 | Güvenlik | **Salt-okur** — girdi asla yazılmaz; çıktılar `out/<sha256>/` | Sistem zarar görmesin (kullanıcı şartı) |
| K7 | Testler | **Hepsi** — altın sha256 + aşama fikstürleri + 7/7 tespit paketi | Gerçek dosya regresyonu + izole birim testi |
| K8 | Kanıt izi | **Zincirli** — manifest.json her alanda `kanit:` referansı | "Herhangi bir hata veya boşluğa yer olmamalı" şartı |
| K9 | İzleme-6 | **Ayrı aksın** — kampanya mevcut planlı görev; araç yalnız tespit kütüphanesini paylaşır | Kampanya 402MB work/ bağımlı; araç saf |
| K10 | λ tetikleme | **Yarı-oto** — hit raporu + hazır komut satırı; tek insan onayı | Yanlış tetikleme riski sıfır |
| K11 | Dil/bağımlılık | **Stdlib saf** — Python 3, dış paket YOK | Offline/her makine; lzma+struct+hashlib yeter |
| K12 | Sürümleme | **Semver+V** — araç `v0.x.y` (CHANGELOG.md), raporlar V468+ akar | İki zaman çizgisi ayrık ve bağlanmış |
| K13 | Hata modu | **Karma** — teşhis yumuşak (parçalı parmak izi dökülür), unpack katı (dur + "ne aradım, nerede baktım, neden yok") | K8 ile uyumlu |
| K14 | Çıktı PE | **İkisi de** — koşulabilir `unpacked.exe` (altın-düzen malzemeleştirme) + `manifest.json` (tüm haritalar) | Altın bayt-özdeşlik testi + denetlenebilirlik |
| K15 | Teslim ritmi | **Aşamalı** — her aşama ayrı commit + kısa durum notu | Her durakta dur/devam denetlenebilir |

---

## 3. DEPO MİMARİSİ

```
/home/z/my-project/              ← monorepo kökü (git: main)
├── DEV_PROJECT_GUIDE.md         ← BU DOSYA (mimari + yol haritası + kararlar)
├── CHANGELOG.md                 ← araç semver günlüğü (v0.1.0'dan)
├── doc/                         ← insan-okur bileşen belgeleri (BL = Bileşen)
│   ├── BL_01_LZMA.md            ← 5-adım reçete + canlı ölçümler (V468)
│   ├── BL_02_Bolumler.md        ← RSZ=0 mimarisi + malzemeleştirme kuralı
│   ├── BL_03_Import_IAT.md      ← düzmetin mod + Y17 şifre kırma + IAT düzenleri
│   ├── BL_04_OEP.md             ← prolog imzası + 32/32 protokol + aile değerleri
│   ├── BL_05_Tespit.md          ← S1-S5 imzaları + parmak izi şeması
│   ├── BL_06_Devirt_Tohum.md    ← dispatch-site envanteri (V469)
│   ├── BL_07_Mutasyon.md        ← junk-ayıklama + birebir geri kazanım (V472)
│   ├── BL_08_ULTRA.md           ← süperoperatör füzyonu + iç-köprü (V472)
│   └── BL_12_Kapali_Dongu.md    ← karşı-üretim kapsülü (V470) · BL_09-11 arşiv+takip
├── knowledge/                   ← makine-okur bilgi tabanı (mini-YAML)
│   ├── imzalar.yaml             ← S1-S5 eşikleri
│   ├── lzma.yaml                ← props, filtreler, PACKER_INFO yapısı
│   ├── bolumler.yaml            ← malzemeleştirme kuralı + aile profilleri
│   ├── import.yaml              ← çift-mod + Y17 formülü + bilinen-metin listesi
│   ├── oep.yaml                 ← prolog imzası + bilinen OEP değerleri + EXE-CRT + bilinen-dosyalar (V471)
│   ├── altin.yaml               ← altın sha256 matrisi + akış→bölüm eşlemesi + IMGUIM çifti
│   ├── imzalar_v2.yaml          ← sürüm matrisi: profiller + parmak izi + universalAllver (V471)
│   ├── tohum.yaml               ← dispatch-site referansları + kalibrasyon (V469)
│   └── karsi_uretim.yaml        ← kapsül ayar kaydı + sha256'ler (V470)
├── vmp394/                      ← ÇALIŞAN ARAÇ (paket; python3 -m vmp394)
│   ├── __init__.py __main__.py cli.py
│   ├── pe32.py                  ← PE32 ayrıştırıcı (bölüm/EP/RVA↔ham)
│   ├── kb.py                    ← bilgi tabanı yükleme + doğrulama
│   ├── asama_tespit.py          ← Aşama 1: teşhis + parmak izi
│   ├── asama_lzma.py            ← Aşama 2: PACKER_INFO + decode
│   ├── asama_bolum.py           ← Aşama 3: malzemeleştirme + PE yeniden-inşa
│   ├── asama_import.py          ← Aşama 4: import/IAT raporu (çift-mod)
│   ├── asama_oep.py             ← Aşama 5: OEP adayları + 32/32 (DLL+EXE çift-yol)
│   ├── asama_surum.py           ← Aşama S: profil parmak izi + sürüm matrisi (V471)
│   ├── asama_tohum.py           ← Aşama 6: devirt tohum raporu (V469)
│   ├── x86mini.py               ← sıfır-bağımlılık x86-32 çözücü (V469)
│   ├── uretici.py               ← karşı-üretim kapsülü üreticisi (V470)
│   └── manifest.py              ← kanıt-izli çıktı birleştirici
├── tests/                       ← pytest-ssız saf testler (unittest; 72 test)
│   ├── test_altin.py            ← sha256 bayt-özdeşlik (2 dosya × yeniden-inşa)
│   ├── test_tespit.py           ← 7/7 tespit paketi (V467 devamlılığı)
│   ├── test_fikstur.py          ← sentetik PE roundtrip (LZMA+malzemeleştirme)
│   ├── test_kb.py               ← YAML↔MD↔kod çapraz-tutarlılık (BL_01-08+12)
│   ├── test_tohum.py            ← tohum 12 testi (V469)
│   ├── test_karsi_uretim.py     ← kapsül 16 testi — kapalı döngü (V470)
│   └── test_surum.py            ← sürüm matrisi 17 testi — IMGUIM çift doğrulama (V471)
├── download/                    ← V-rapor arşivi + kullanıcı teslimatları (DURUM_RAPORU_*.md, Yontemler.md, TotalGuided.md, KAPASITE_ENVANTERI.md, vmp394_tespitci.py, vmp394_aile.yar)
├── scripts/                     ← V-betikleri (v430..v470; idempotent, arşiv)
├── upload/                      ← kullanıcı girdileri (salt-okur)
└── work/                        ← ikililer + kum havuzu (binaries/, v393/, karsi_uretim/ orijinal/)
```

**Altın ikililer** (`work/binaries/` + `work/vmpliproje/`, test girdileri — ASLA değiştirilmez):

| Dosya | sha256 | Rol |
|-------|--------|-----|
| metin2-mobware-v3.dll | 60e54e0b…77e1aadd | TP girdi (MOB packed) |
| Singularity_final.dll | b978bcb6…95ace050 | TP girdi (SING packed) |
| metin2-mobware-v3.UNPACKED.dll | 4bbc8e5c…2169e7b8 | Altın çıktı (MOB) |
| Singularity_final.UNPACKED.dll | a5f7a7bf…1732a05f | Altın çıktı (SING) |
| ImguimDemo.vmp.exe | 3338c473…08e04f7 | TP girdi (IMGUIM packed — aile-dışı, V471) |
| ImguimDemo.exe | 042d0aff…08ac56f | Çift-doğrulama referansı (IMGUIM özgün) |
| Singularity.vmp.dll | ec54b642…352dc8832 | TP girdi (SING2 packed — 4. gerçek örnek, V473) |

---

## 4. KANIT ZİNCİRİ HARİTASI — 12 BİLEŞEN → NEREDE YAŞAR

| BL | Bileşen | Durum | KB | doc/ | Birincil kanıt |
|----|---------|-------|-----|------|----------------|
| 01 | LZMA statik unpack | **araçta (V468)** | lzma.yaml | BL_01 | Y16, Y22, V468-0b/0d canlı |
| 02 | Section mimarisi | **araçta (V468)** | bolumler.yaml | BL_02 | Y32-Y33, V365-V366, V468-0d |
| 03 | Import/IAT | **araçta (V468)** | import.yaml | BL_03 | Y17, V333, V400, V468-0c |
| 04 | OEP | **araçta (V468)** | oep.yaml | BL_04 | Y18, Y60, Y63, B6 |
| 05 | Tespit + parmak izi | **araçta (V468)** | imzalar.yaml | BL_05 | V466-1, V467 (7/7) |
| 06 | Virtualization (devirt tohum) | **tohum raporu araçta (V469)** | tohum.yaml | BL_06 | Y158-Y161, Y167, V469-0a..0d canlı |
| 07 | Mutation (statik devirt) | **referanslı geri-yazım + referanssız 4 halka ARAÇTA (V473-V475)** — IMGUIM .text 752128/752128 bayt-özdeş; referanssız: envanter + anatomı + isim + **EMÜLATÖR (Ö61-Ö63)**; kalan: API-ad bağlama (H4-2) | tohum.yaml + (BL_07) | BL_07 | Y13-Y15, Y73, V391, V473-V475 (Ö52-Ö64) |
| 08 | ULTRA (V+M) | **yöntem-kataloğu doc'da (V472 BL_08)** — füzyon/iç-köprü/sürüm-taşınmazlığı | (BL_08) | BL_08 | Y15, Y31, Y32, V325-V327, V393 |
| 09 | Mesaj makinesi | arşiv+takip (V449-V465 kapalı) | — | — | Y454, V457-V465 |
| 10 | Bütünlük kapıları | arşiv (6 gate envanteri) | — | — | Y37-Y39, V369-V374 |
| 11 | İsim-KDF | arşiv (tek tablo, SEED) | — | — | Y166, V393-x1 |
| 12 | Kapalı döngü | **fikstür üreticisi + regresyon havuzu araçta (V470)** | karsi_uretim.yaml | BL_12 | Y24, Y25, Y28-Y29, V470 kabul turu 5/5 |

Kaynak kataloğu: `download/Yontemler.md` (Y1-Y454+), `download/TotalGuided.md`
(FAZ 0-11), `download/KAPASITE_ENVANTERI.md`, `download/DURUM_RAPORU_V*.md` (436-467).

### 1b. TAMAMLANMA KARNESİ (V475 — M1-M12 metrik sistemi)

**Soru "rehberin yüzde kaçı kaldı?" için ölçülebilir cephe**
(V475'ten itibaren 12 metrik — her satır test/kanıt bağlı):

| # | Metrik (%100 koşulu) | Değer | Durum |
|---|---|---|---|
| M1 | Yöntem kataloğu Y indeksli + testli | **464/464** (V479) | ✅ %100 |
| M2 | Tespit paketi 7/7 | 7/7 | ✅ |
| M3 | Profil matrisi 5 örnek 0 uyumsuz | 5/5 | ✅ |
| M4 | Statik unpack altın + aile-dışı | 2/2 + 2 | ✅ |
| M5 | Çift-doğrulama (özgün çift varsa) | IMGUIM TAM | ✅ |
| M6 | Tohum 4 profil | 4/4 | ✅ |
| M7 | L4-referanslı .text bayt-özdeş | 752128/752128 | ✅ |
| M8 | L4-referanssız 6 halka: envanter→anatomi→isim→emülatör→kimlik→API-ad | 5,5/6 (V477; V479 eki: .idata inşası 163/168) | ◐ ~%92 |
| M9 | Kapsül 5 ayar × 7 halka | TAM | ✅ |
| M10 | universalAllver sürüm ekseni | 2/12 | ◐ dış girdi |
| M11 | Test paketi yeşil | **163/163** (V479) | ✅ |
| M12 | doc↔KB↔kod çapraz-tutarlılık | bağlı | ✅ |

**Ağırlıklı genel: ~%95 (V479; V475 %91 → V477 %94)** — kalan ana kütle:
M8 son halkası (tam fonksiyon-devirt) ve M10 (dış örnek). H4-2b (V477)
+ H4-2c dilim-1 (V479) kapandı.

**Soru "tüm V-raporları+yöntemler+toollar birleşince dev projesi yapılabilir
mi?" → EVET, kanıtlandı:** IMGUIM çifti (aile-dışı canlı örnek) uçtan-uca
açıldı — tespit→decode→profil→OEP→çift-doğrulama→koçan geri-yazım .text
bayt-özdeş. Rehber bu bilgiyi tek-komut araçta topluyor; kalan tek kütle
L4-referanssız (emülatör halkası).

**Soru "ImguimDemo.vmp.exe → ImguimDemo.exe dönüşü mümkün olacak mı?":**
**Referansla bugün bile %99+ mümkün** — .text 752128/752128 bayt-özdeş +
veri bölümleri bayt-özdeş (V471) + CRT 32/32 + OEP doğrulandı; kalan
marj: .rsrc yeniden-inşa farkı (Ö34 — VMP kaynakları yeniden kurar) ve EP
thunk yazımı (--oep-duzurt ile). **ReferansSIZ tam dönüş** = L4-referanssız
halkası (emülatör + kimlik çözümü) tamamlanınca aynı noktaya ulaşır —
planlı sonraki V'lerde.

---

## 5. DOĞRULANMIŞ TEKNİK ÇEKİRDEK (araç kodunun okuduğu formüller)

### 5.1 Tespit imzaları (Aşama 1; V466-1 ölçümü, V467 7/7)

```
S1  ≥3 bölüm vsz>0 & rsz=0            → içerik paketlenmiş (yapısal, içeriğe dirençli)
S2  LZMA props 5D 00 00 00 01 tek konum → başlıksız LZMA ailesi
S3  EP, dev ham-veri bölümü içinde      → VM girişi (.retard1/.UzA2)
S4  bölüm adı .retard*/.UzA*/.vmp*      → ad ailesi (derleme-başı rastgele ad)
S5  32-bit + IMAGE_FILE_DLL             → aile hedef sınıfı
skor≥4 & S1 → PACKED; skor≥3 & S1 → muhtemel; !S1 & S2 & VM&ad → ACILMIS
```
Stub baytları dosyadan dosyaya değişir (3/4033 ortak) → imza BAYT değil YAPI
üzerine. Yanlış-pozitif: sentetik temiz PE 1/5, ELF 0, rastgele bayt 0.

### 5.2 PACKER_INFO + LZMA (Aşama 2; Y16 + V468-0b düzeltmesi)

```
props            = 5D 00 00 00 01   (dosyada TEK aday; MOB@0x1978c3, SING@0x202ed9 ham)
props_RVA        = ham→RVA dönüşümü (bölüm tablosuyla)
tablo keşfi      = dosyada <uint32 props_RVA><uint32 0x00000005> 8-bayt desenini ara
                   (MOB: tablo ham 0x22f86c · SING: 0x255789)
girdi            = 8 bayt {uint32 Src; uint32 Dst}  — Src: RVA! (canlı ölçüm Ö2; Y16'daki
                   "Src" tanımı RVA uzayı olarak netleştirildi)
girdi[0]         = {props_RVA, 5}   (Dst=5 = props bayt sayısı)
girdi[1..N]      = {akış_src_RVA, hedef_RVA}; N=4 bu ailede (MOB: .text/.rdata/.data/.retard0
                   · SING: .text/.rdata/.data/.UzA0)
sonlandırma      = ilk src'si ham uzaya eşlenmeyen girdide dizinin sonu
                   (sonrası şifreli/rastgele bölge — Ö3)
decode           = lzma.LZMADecompressor(format=FORMAT_RAW,
                   filters=[{FILTER_LZMA1, dict_size=1<<24, lc=3, lp=0, pb=2}])
                   — başlıksız + boyutsuz (end-marker'lı); akış kaynağı = RVA→ham
                   dönüştürülmüş ofsetten dosya-sonuna (decompressor end-marker'da durur)
```
**img/ham dersi (V335):** akışlar ve tablolar HAM ofsette okunur; RVA-uzayı
görüntüsünden okursa sıfır döner ve hata SESSİZ olur → aşama, dönüşümü açık
yapar ve boş çıktıyı hata sayar (katı mod).

### 5.3 Malzemeleştirme + PE yeniden-inşa (Aşama 3; V468-0d kuralı)

```
for bölüm in rsz==0 bölümleri (tablo sırasıyla):
    akış = decode[hedef_RVA == bölüm.va]        # eşleşme yoksa bölüm dokunulmaz kalır
    yeni_rsz = len(akış)                        # zaten 0x200 hizalı (aile ölçümü);
                                                 # değilse hizaya yuvarla + sıfır-dolgu
    yeni_ham  = son_ham_uc;  son_ham_uc += yeni_rsz   # sıralı append (altın düzen)
pe yeniden-inşa:
    1. packed dosyanın TAMAMI kopyalanır (başlıklar dahil — yalnız 8 alan değişir)
    2. bölüm tablosunda rsz==0 olan 4 bölüme yeni rsz/ham yazılır
    3. akış içerikleri yeni ham ofsetlere yazılır
    4. EP DEĞİŞTİRİLMEZ (altın düzen; --oep-düzelt ile Aşama 5 değeri yazılabilir)
kabul: sha256(çıktı) == altin.yaml'daki değer   ← en güçlü regresyon testi
```

### 5.4 Import/IAT (Aşama 4; çift-mod — V468-0c + Y17)

```
MOD A (bu aile — MOB/SING canlı): çözülen akışlarda DÜZMETİN tarama
    DLL adı: [\w\-\.]{4,60}\.dll (büyük/küçük duyarsız)
    kanıt: MOB .rdata → ntdll, python27, shcore, user32, xinput1_1..1_4, xinput9_1_0
           MOB .data → imagehlp · MOB .retard0/SING .UzA0 → USER32, sbiedll (Sandboxie!)
MOD B (import koruması AÇIK yapılandırma — Y17 fallback):
    enc[i] = pt[i] XOR uint8(rotl32(key,i) + i);  key = rand32() dosya-başına
    4-dilim saldırı (bilinen metin ≥25 B, örn. api-ms-win-crt-runtime-l1-1-0.dll):
      b0=enc[0]^pt[0]; b8=(enc[8]^pt[8])-8; b16=(enc[16]^pt[16])-16; b24=(enc[24]^pt[24])-24
      key = b0 | b24<<8 | b16<<16 | b8<<24        (matematik: rotl32(key,8k) LSB = key bayt (4-k))
    doğrulama: kullanılmayan ≥25 bağımsız bayt + zincir-filtre (≥3 ardışık geçerli
    kayıt, min uzunluk 6 — V334 dersi)
    3-dilim + brute-force varyantı: bilinen metin ≥17 B → key[1] 256 adayla taranır
IAT düzeni teşhisi:
    SING tipi → küçük ham-verili bölüm (.UzA1: 0x800 ham, dword'lar geçerli RVA)
    MOB tipi  → kalıcı IAT YOK (çağrı-başına çözümleme; IAT deliği 168B/27 slot)
```

### 5.5 OEP (Aşama 5; Ö9/Ö12 + Y60/Y63/B6 + V471 Ö31/Ö40-41)

```
giriş tipi seçimi: pe.dll → DllMain imzası · EXE → CRT kuyruk-zincir imzası
DLL yolu:
  aday üretimi : çözülen .text içinde DllMain prolog imzası ara:
                 55 8B EC 83 7D 0C 01 75   (push ebp; mov ebp,esp; cmp [ebp+0Ch],1; jne)
                 → RVA listesi (MOB: 0x9EB0 tek güçlü aday; SING: 0x5F070)
EXE yolu (V471):
  aday üretimi : e8 ?? ?? ?? ?? e9 ?? ?? ?? ?? cc cc
                 (call security-init-cookie; jmp mainCRTStartup; cc dolgu)
                 → IMGUIM'de 3 aday, gerçek giriş listede; MOB/SING'de 0 (FP yok)
  aday = CRT KOD BAŞLANGICI; özgün başlık EP'si buna zıplayan thunk olabilir
aile-bilinen : knowledge/oep.yaml — MOB 0x9EB0 (Y60 çağıran-zinciri), SING 0x5F070
               (Y63 TLS-VA) → doğrudan karşılaştırma; sha-anahtarlı bilinen-dosyalar
               (V471): IMGUIM oep 0x1a9b · crt 0xb1dcd
32/32 doğrulama (B6): aday RVA'daki 32 bayt, altın/orijinal referansla birebir
               olmalı; EXE'de doğrulama CRT RVA'da yapılır (EP thunk rel32'si
               değişmiş olabilir — Ö39); referans yoksa "güçlü aday" raporu
EP yazımı    : yalnız --oep-duzurt bayrağıyla; varsayılan altın düzen (EP dokunmaz)
not          : OEP dword packed dosyada düz biçimde YOK (Ö12) — aile dışı yeni
               dosyada aday listesi + insan onayı protokolü uygulanır
```

### 5.6 Kanıt-izli manifest (her çıktı alanında)

```json
{"lzma": {"akislar": [{"dst": "0x1000", "uzunluk": 1088512,
   "kanit": "V468-0b ölçüm; Y22 reçete; tablo ham 0x22f86c girdi 1"}]}}
```

---

## 6. V468 YOL HARİTASI — AŞAMALI İCRA PLANI

| Aşama | İçerik | Çıkış | Kabul kriteri | Durum |
|-------|--------|-------|---------------|-------|
| **A0** | Bu rehber + karar kilidi + repo yapısı | DEV_PROJECT_GUIDE.md, dizinler | Kullanıcı onayı (verildi: "sana bırakıyorum") | ✅ bu tur |
| **A1** | Bilgi tabanı (6 YAML) + BL_01-05 belgeleri | knowledge/, doc/ | test_kb geçer | ✅ bu tur |
| **A2** | Çekirdek modüller: pe32 + kb + CLI iskelet | vmp394/ paketi | `python3 -m vmp394 --yardim` çalışır | ✅ bu tur |
| **A3** | Tespit aşaması (V467 devamlılığı) | asama_tespit.py | test_tespit 7/7 | ✅ bu tur |
| **A4** | LZMA aşaması | asama_lzma.py | 2 dosya × 4 akış; uzunluklar altınla tam eş | ✅ bu tur |
| **A5** | Malzemeleştirme + PE inşası | asama_bolum.py | **sha256 == altın (2/2)** | ✅ bu tur |
| **A6** | Import + OEP aşamaları | asama_import/oep.py | OEP 32/32 ×2; sbiedll tespiti; .UzA1 dword raporu | ✅ bu tur |
| **A7** | Altın + fikstür test paketi | tests/ | TÜM testler yeşil | ✅ bu tur |
| **A8** | V468 raporu + commit + CHANGELOG v0.1.0 | DURUM_RAPORU_V468.md | kullanıcı teslimi | ✅ bu tur |
| **B (V469)** | Devirt TOHUM raporu: dispatch-site taraması (Y158 süpürme+yürüyüş, x86mini sıfır-bağımlılık çözücüyle), tramplen kataloğu, L1/L2 adayları, VIP kanunu → "saatler" katmanına girdi listesi | asama_tohum.py + x86mini.py + BL_06 + tohum.yaml | MOB 2.970 (+%5,2) / SING 1.997 (−%5,2) — bant ±%6 (gerekçeli) · Y161/Y167 tramplen + L1/L2 üyelik doğrulandı | ✅ tamamlandı |
| **C (V470)** | Karşı-üretim kapsülü: motor-vekiliyle bilinen-ayarlı test dosyaları → tespitçi/unpacker regresyon havuzu (kapalı döngü Y25) | uretici.py + karsi_uretim.yaml + BL_12 + test_karsi_uretim (16) | yeni dosya × 5 ayar: teşhis doğru + unpack tam — **5/5 TAM + CLI rc=0**; İKİ ölü-yol hatası yakalandı ve düzeltildi (Ö22); 55/55 test yeşil | ✅ tamamlandı |
| **D (V471)** | Sürüm matrisi: profil parmak izi + sınıflama + dayanıklılık — universalAllver 12 örnek yerine kullanıcı teslimi IMGUIM çiftiyle ilk aile-dışı canlı doğrulama | asama_surum.py + imzalar_v2.yaml + test_surum (17) + BL_07-08 | matris 4 örnek: 3 tamam 0 uyumsuz · IMGUIM çift: veri bölümleri bayt-özdeş + .text dif sabitleri + CRT 32/32 + OEP EXE-yolu DOĞRULANDI · 72/72 test | ✅ tamamlandı (universalAllver ekseni bekliyor — 12 örnek dışsal girdi) |
| **H (V473)** | Aşama H adım-1/2: import-koçan envanteri + API çözümü + IAT geri-yazım — IMGUIM 408 koçan; SING2 (Singularity.vmp.dll, .fyb ailesi) 5. örnek olarak matriste | asama_devirt.py + CLI --referans + test_devirt (8) + test_surum (+8 → 25) | koçan 408/408 + ikinci tur 13 bölge → .text 752128/752128 BAYT-ÖZDEŞ · SING2: tespit 5/5 + 4 akış + iç-tutarlılık (Ö44-Ö51) · matris 5 örnek 0 uyumsuz · 88/88 test | ✅ tamamlandı |
| **H3 (V474)** | Aşama H adım-3 İLK DİLİM — referanssız devirt: e8→VM envanteri + stub anatomisi (decoy-yama · aile parmak izi · derin-imm ölçümü) + dinamik isim kayıtları + SING2 tam unpack çıktısı + V473-2b anatomi düzeltmesi (Ö60) | asama_devirt.py (referanssız blok) + CLI + test_devirt (8→18) + BL_07 §4c | IMGUIM 437 aday ⊇ 411 (testli) · SING2 1.166 giriş + 21 DLL · derin-imm 191/193 (kimlik aritmetik zincirde — Ö59) · 98/98 test | ✅ ilk dilim tamamlandı |
| **H4-1 (V475)** | Aşama H adım-1 — x86-32 emülatör (emulatu.py) + bellek-lekeli belirsizlik izi + ÇATAL arama + kod-içi zincir takibi + deterministik kimlik terminali + YÖNTEM KATALOĞU 445/445 + içine-bakma kampanyası | vmp394/emulatu.py + emulator_asamasi + knowledge/yontem_endeksi.yaml + test_emulatu (24) + test_yontem (7) + test_devirt (18→23) + BL_07 §4d | IMGUIM 14/80 stub deterministik dolaylı duruş · ayrışma 14/14 tekil (Ö61-Ö64) · katalog testli · **134/134 test** | ✅ adım-1 tamamlandı |
| **H4-2a (V476)** | Aşama H adım-2 KEŞİF dilimi — .idata yapı-haritası (IAT+OFT dizileri özgün yuvalarında şifreli akış; isim tabloları sıyrılmış; 5 yuva şifresiz) + anahtar-akışı aile testleri (Y17-rotl 16-bit ve doğrusal K+i·C EŞLEŞMEDİ) + kalıcı-18 (.]9M DD[1], .x' IAT) + stub erişim günlüğü (12 koçan: .idata/.x' OKUMAZ — çözümleyici tablo .Okv içinde) + kopyasız FULLUNPACK (Y458) + .rdata metadata-sıyırma (Y457) | scripts/v476_0..4 + BL_03 §5 + Y455-Y458 | IMGUIM: 168 yuva yapılandı · FULLUNPACK üretildi (EP=CRT 0xb1dcd) · .rdata 5 bölge kimliklendirildi · **≥%90 ad-bağlama H4-2b'de** | ◐ keşif tamam, tablo kırığı sıradaki |
| **H4-2b (V477 — KAPANDI)** | .Okv çözümleyici tablosunun statik kırığı TAMAMLANDI (Ö69-Ö78): deterministik okuma kestirimi (Y459) → koçan-tablo paylaşım kanunu (Y460: aynı API = aynı .Okv adresi + aynı V) → terminal-duyarlılık delta testi (Y461) → çözücü kayıt dizisi (Y462: .]9M içinde 12-bayt adımlı [dll-grup][isim-blob][.Okv-T] ~660 kayıt) → konumsal-XOR isim şifresi (Y463: blob = isim ⊕ K(i), dosya-başı sabit K) → çapa-oylamalı referanssız K önyüklemesi (Y464: .]9M düzmetin DLL adları + hint/name + .Okv CRT grubu → K[0..32] kanıtlı) → istatistiksel kuyruk (Y465) → e8-atıf pencere düzeltmesi (Y466: ±16 pencere 87/257 stub'ı yanlış atıyordu — hata ölçümdeymiş) | scripts/v477_0..14 + Y459-Y466 + GOD_SSS_TIER_REHBERI.md | **bağlama: %94,5 REFERANSSIZ (205/217, ≥%90 kabulü ✅) · %99,5 tam-K ile (216/217)** · referanssız import tablosu 266 dll!api · FULLUNPACK v2 .text farkı 2284→53 bayt (%0,007) · K evrensel DEĞİL (dosya-başına; önyükleme zinciri referanssız) | ✅ kapanış — kalan: K-kuyruğu konum 33+ (tek aile) + H4-2c çalıştırılabilirlik |
| **E (V472)** | BL_07 (mutasyon) + BL_08 (ULTRA) belgeleri — yöntem kataloğunun araç-laştırılabilir özetleri | doc/BL_07_Mutasyon.md + doc/BL_08_ULTRA.md | her Y-yöntem için girdi/çıktı/algoritma üçlüsü (Y13/Y14/Y15/Y73 · Y15/Y31/Y32) + Aşama H planı + kabul kriterleri | ✅ tamamlandı |
| **H4-2c (V479 dilim-1 ✅)** | FULLUNPACK çalıştırılabilirliği — DİLİM-1: .idata descriptor/hint-name/OFT/IAT yeniden-inşası (Y467 K-kuyruk sözlük-düzeltmesi: K 35→43 B · Y468 yuva keşfi çift-yolu: 168/168 çapraz-teyit · Y469 grup-dizi eşlemesi · Y470 boşluk-yerleştirme: 163/168 referanssız · Y471 TLS · Y472 çerez · Y473 taşma koruması) | vmp394/asama_idata.py + test_idata (17) + BL_03 §7 | kabul: yuva→isim 168/168 %100 (Y458 ölçüm) · descriptor zinciri bağımsız çözümleyicide hatasız · v2 bayt-özdeşliği korunur · 163/163 test | ◐ dilim-1 TAMAM — kalan: gerçek yükleyici testi (insan) · 5 boşluk ismi (.idata isim-tablosu şifresi) · dilim-2 (MOB/SING/SING2) · düz-e8 53 bayt |
| **İ6** | İzleme-6: kampanya s0 ağır-birim bitişi + s1 dağılım; λ=0,50 sürer | izleme betiği (mevcut akış) | kapsam ≥%40 kontrol noktası | 🔄 AKIŞTA (V471 turunda yönetim kararıyla restart: s0 ckpt 426/1303 birimden sürüyor, s1 sıfırdan; süreçler oturum-dönüşümünde durur → her tur restart ilerletir; betik: scripts/v460_b_kampanya_restart.sh) |
| **λ** | Hit gelirse: yarı-oto λ=3,0 (rapor + hazır komut + tek onay) | protokol dokümanı | — | ⬜ tetik-bekler |

**Aşama bağımlılıkları:** A0→A1→A2→(A3‖A4)→A5→A6→A7→A8; B, A8 sonrası;
C, B sonrası (tohum taraması üretilen dosyalarda da koşmalı); D bağımsız; E paralel.

## 7. TEST STRATEJİSİ (A7 detayı)

1. **Altın (test_altin.py):** packed → araç → unpacked.exe; `sha256 == altin.yaml`
   değeri. MOB ve SING için ayrı ayrı. Bu test geçerse statik unpack "dakikalar"
   katmanı KANITLANMIŞTIR (bayt-düzeyinde).
2. **Tespit (test_tespit.py):** V467'nin 7 senaryosu (2 TP + 2 ACILMIS + temiz
   PE + ELF + rastgele bayt). Prototip davranış kayması = hata.
3. **Fikstür (test_fikstur.py):** sentetik mini-PE üret (4 rsz0 bölüm + gerçek
   LZMA akışı + props + PACKER_INFO) → unpack → içerik eşitliği. Amaç: aile
   dışına genelleme kabiliyeti +Offline hızlı test.
4. **KB (test_kb.py):** her YAML alanı MD'deki karşılığıyla eşit; imza eşikleri
   koddaki sabitlerle eşit; altın sha256'ler work/binaries gerçek dosyalarıyla
   eşit (dosya bozulması/swap tespiti).
5. **Tohum (test_tohum.py, V469):** altın bantlar (MOB/SING site sayıları) ·
   bilinen tramplen/L1L2 üyeliği · sentetik mini-VM 3 sınıf + reddedilenler ·
   x86mini semantik dumanı.
6. **Karşı-üretim (test_karsi_uretim.py, V470):** 5 ayar × 7 halkalı kabul
   zinciri (tespit 5/5 · akış↔altın birebir · unpack sha256 · import · OEP ·
   tohum koşusu · altın ACILMIS) + `--oep-duzurt` kabul/RED + KB sha256 çaprazı
   + havuz kararlılığı. **Kapsülün metrik değeri kanıtlandı: 66 yeşil testin
   gizlediği iki ölü-yol hatasını ilk koşuşta yakaladı (Ö22).**

**Test matematiği:** 4-dilim key türetmesinin yanlış-pozitif olasılığı =
256^(-25) < 10^-60 (25 bağımsız doğrulama baytı); 3-dilim = 256^(-14)×256^-1…
brute-force dahil < 10^-36. Zincir-filtre (≥3 ardışık, min 6 uzunluk) üstüne
binince pratikte sıfır.

## 8. HATA MODU VE GÜVENLİK POLİTİKALARI

- **Teşhis yumuşak:** imza puanı kaç olursa olsun parmak izi dökülür; yanlış
  teşhis engellenmez ama `guven` skoruyla işaretlenir.
- **Unpack katı:** props bulunamazsa / tablo deseni yoksa / decode boşsa / akış
  hedefi bölüm tablosuna eşlenmezse → DUR + `hata_raporu`: aranan desen, bakılan
  aralık, bulunan aday sayısı, neden reddedildiği (K8 kanıt iziyle).
- **Salt-okur:** girdi `open(rb)` dışında hiçbir modda açılmaz; çıktı dizini
  `out/<girdi-sha256>/`; `--force` YOKtur (orijinal üstüne yazma seçeneği bilinçli
  olarak var edilmedi).
- **Bellek güvenliği:** decode üst sınırı 512MB (max_length) — bozuk akışta RAM
  patlaması engellenir; tüm struct erişimleri uzunluk denetimli.

## 9. RİSK KAYDI

| Risk | Olasılık | Etki | Azaltıcı |
|------|----------|------|----------|
| Aile dışı dosyada Src=ham ofset çıkar (yapı varyasyonu) | orta | Aşama 2 durur | keşif deseni İKİ yorumu da dener (RVA önce, ham yedek); kanıt: Ö2 |
| Akış uzunluğu 0x200 hizasız | düşük | PE inşası sapar | yuvarla+sıfır-dolgu; **V470 Ayar D'de canlı kanıtlandı** (0x1234→0x1400 + sıfır-dolgu; kalıcı test) |
| Yeni dosyada düzmetin import YOK (Mod B gerekir) | orta | Aşama 4 zayıflar | Y17 fallback hazır; bilinen-metin listesi genişletilebilir (KB) |
| OEP aile dışı dosyada çok-adaylı | yüksek | EP yazımı gecikir | aday listesi + insan onayı; aile-bilinen değerler KB'de |
| work/ recycle kaybı | orta | testler koşamaz | Y24 idempotent kural; altın sha256'ler KB+repo'da; ikililer git-LFS dışı ama raporlarda parmak izi var |
| Kampanya kaynak çakışması | düşük | yavaşlama | K9: ayrı aksın; araç CPU'suz saniyeler |
| Yanlış-pozitif tespit (yeni packer varyantı) | düşük | yanlış teşhis | yapısal imza + skor; ACILMIS/TEMIZ ayrımı; D aşamasında sürüm matrisi |

## 10. İZLEME-6 + λ PROTOKOLÜ (K9/K10)

- Kampanya mevcut betiklerle akar (s0 427/1303 birim tamam @V464; ETA 2,2-5,2
  gün; λ=0,50; P(0)=%60,5). Araç tespit kütüphanesini paylaşır, başka müdahale
  etmez. İzleme-6 raporu: s0 ağır birim bitince + s1 dağılım netleşince.
- **Hit gelirse (yarı-oto):** rapor → hazır komut (λ=3,0 restart satırı) → tek
  insan onayı → çalıştır. Otomatik restart YOKTUR.

## 11. SÜRÜMLEME VE TESLİM RİTMİ (K12/K15)

- Araç: `v0.1.0` (V468 = A0-A8) → `v0.2.0` (V469 tohum) → `v0.3.0` (V470
  karşı-üretim kapsülü) → `v0.4.0` (V471 sürüm matrisi + EXE-OEP yolu +
  IMGUIM çift-doğrulama) → … CHANGELOG.md'de her sürüm: eklenen aşama + test
  sayısı + kanıt referansları.
- Her aşama ayrı commit; commit mesajı `V468-A5: malzemeleştirme + altın sha256 2/2`.
- Rapor akışı V468, V469… download/DURUM_RAPORU_*.md olarak sürer.

## 12. "HER ŞEYİ ÇÖZEBİLEN SİSTEM" VİZYONU — KATMAN MATRİSİ

| Katman | Soru | Süre (yeni dosya) | Araç durumu |
|--------|------|-------------------|-------------|
| L0 tespit | aynı aile mi? | saniyeler | ✅ araçta |
| L0.5 profil | hangi koruma profili? | saniyeler | ✅ araçta (V471 — MOB/SING/IMGUIM parmak iziyle kesin ayrım) |
| L1 parmak izi | hangi özelliklerle? | saniyeler | ✅ araçta (yapısal) |
| L2 statik unpack | orijinal kod/veri geri gelir mi? | dakikalar | ✅ araçta (bayt-özdeş kanıtlı) — V471: aile-dışı dosyada da (IMGUIM veri bölümleri bayt-özdeş + .text %99,5) |
| L2.5 çift-doğrulama | özgün referansla fark ne? | dakikalar | ✅ araçta (V471 — dif sabitleri + koçan sınıflaması; özgün çift varsa) |
| L3 devirt tohum | VM katmanı girdileri listelenir | dakikalar→saatler | ✅ araçta (V469 — MOB 2.970 / SING 1.997 / IMGUIM 1.596 site) |
| L4 tam devirt | orijinal kaynak mantık | saatler | ◐ referansLI KAPANDI (V473); referansSIZ 4/6 halka (V474+V475 — envanter+anatomi+isim+emülatör/deterministik kimlik Ö61-Ö63); API-ad bağlama H4-2 sıradaki |
| L5 karşı-üretim | kapalı döngü test kapsülü | saniyeler (üretim) | ✅ araçta (V470 — 5 ayar × 7 halka TAM) |
| Sürüm ekseni | hangi VMProtect sürümü? | saniyeler | ◐ iskelet araçta (V471 matris + motor değişmezleri); universalAllver 12 örnek bekliyor (dışsal girdi) |

---
*Bu rehber V468'de yazıldı; her V-raporu yeni bulguyu ilgili BL/KB dosyasına
işler ve rehberin aşama tablosunu günceller. Tek gerçeğin üç yüzü: doc/ (neden),
knowledge/ (ne), vmp394/ (nasıl). Sürüm 1.2 = V471 (Ö27-Ö43, Aşama D — sürüm
matrisi, IMGUIM çift-doğrulama, EXE-OEP yolu) + V472 (Aşama E — BL_07/BL_08)
güncellemeleri · Sürüm 1.3 = V473 (Ö44-Ö55, Aşama H adım-1/2 + SING2) ·
Sürüm 1.4 = V474 (Ö56-Ö60, referanssız devirt ilk dilim) · **Sürüm 1.5 =
V475 (Ö61-Ö64, H4 adım-1 — x86 emülatör + çoklu-yol izleme + yöntem kataloğu
kapanışı 445/445 + içine-bakma + M1-M12 metrik sistemi).***
