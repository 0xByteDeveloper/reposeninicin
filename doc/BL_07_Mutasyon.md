# BL_07 — MUTATION (statik devirt: junk-ayıklama + birebir geri kazanım)

**Bileşen:** 07/12 · **Durum:** yöntem-kataloğu → Aşama H (araç-dışı, kanıtlanmış) ·
**Kaynak yöntemler:** Y13, Y14, Y15, Y73 (V324, V327-V328, V377, V391)

## 1. Problem tanımı

VMProtect **mutasyonu** orijinal talimat dizisini TAŞIMAZ; arasına **junk**
gömer. Sonuç: orijinal dizinin tamamı gövde içinde mevcuttur — tek koşulla:
junk hizayı bozduğu için **doğrusal disassembler orijinali göremez**. Amaç,
mutasyon gövdesinden özgün talimat dizisini, junk haritasıyla birlikte ve
birebir (kanıtla) geri kazanmaktır.

Ölçülmüş yoğunluk: junk ~%55 (~35 ölü blok) — tamamı **sonuç-etkisiz**
kanıtlı (ölü-yazmaç/ölü-bayrak sınıfları).

## 2. Yöntem üçlüleri (girdi / algoritma / çıktı)

### Y13 — Mutasyon gövdesinden birebir statik çıkarma [V324]

| | |
|---|---|
| **Girdi** | mutasyon gövdesi baytları (bölüm + ofset aralığı); özgün talimatların İMZA seti (opkod + çözülmüş hedef) |
| **Algoritma** | (aşağıda, 5 adım) |
| **Çıktı** | özgün talimat dizisi (birebir) + junk haritası (konum/sınıf) + dal-hedef doğrulama tablosu |
| **Kanıt** | 42/42 talimat + 3/3 dal + 11/11 RIP-hedef birebir (kullanıcının 42 satırlık listesine karşı) |

**Algoritma (5 adım):**

1. **İmza = opkod + RIP-göreli hedefin ÇÖZÜLMÜŞ ADRESİ.** Disp baytları
   DEĞİL: `lea rcx,[dx]` için `48 8D 0D` + hedef `0x140003230`. Mutasyon
   talimatı uzasa/yer değiştirse bile **hedef sembol aynı kalır** — imza
   bayt-dizisi değil sembol-çiftidir.
2. **Her-hiza çözümleme:** gövde boyunca HER bayt ofsetinden 1 talimat
   çözülür (capstone veya x86mini). Junk hizayı bozar → doğrusal akış
   yetersiz; O(n) aday-talimat havuzu kurulur.
3. **Derleyici eşdeğerlik sınıfları:** `add rcx,rdx` ≡ `lea rcx,[rcx+rdx]`
   (`48 01 D1` / `48 8D 0C 11` / `48 8D 0C 91` / `48 8D 0C 13` ailesi).
   Eşleşme **bayt-birebir değil SEMANTİK-birebir** yapılır.
4. **Dal hedefi doğrulaması:** göreli dallar (+2C, +92 örnekleri) gövde
   içinde hedef VA'ya çözülür; imza zinciri dallarla kapanır.
5. **Junk sınıflandırma:** ölü-yazmaç (yazdığı yazmaç sonraki talimatla
   eziliyor) · ölü-bayrak (`clc/stc/cmc/cdq/setl/sahf` — hiçbir dal
   tüketmiyor) · akış-jmp (`e9 00000000`) · diğer. Her junk bloğu
   sonuç-etkisizliğiyle KANITLANIR (varsayılmaz).

### Y14 — Komut→tip semantik etiketleme [V327-V328]

| | |
|---|---|
| **Girdi** | VM komut izleri (dispatch-arası): yazmaç deltaları + bellek olayları + WrapPos giriş/çıkış kanıtları |
| **Algoritma** | her komut, delta-imzasıyla 42-tip sınıfına bağlanır: LOAD/STORE/RMW/CALL/PROLOG/EPILOG/ARITH-FUSE/VM-İÇ |
| **Çıktı** | komut başına semantik tip etiketi + tip dağılım tablosu |
| **Kanıt** | 941/941 komut; 4/4 varyant C++↔Python birebir: VARSAYILAN 51 · c100 8 · ultra 859 · ultra_c100 23 (dağılımlar dahil) |

**Üç hata düzeltmesi (V328 — yeniden üretilebilirlik için zorunlu):**
(1) dispatch YALNIZ `jmp rbx` (`FF E3`) — `jmp rbp` fazladan sayılmamalı;
(2) RSP-delta=0'da GPR-dalına düşülmeli (PROLOG sanılmamalı);
(3) ECX/EDX 32-bit okunmalı.

### Y73 — VIP decoder serimi (mutasyon ailesinin omurgası) [V377]

| | |
|---|---|
| **Girdi** | iz-günlüğünde EBX yazan talimatlar + yazmaç deltası sınıfları |
| **Algoritma** | C-sınıfı (büyük XOR-delta) yazarlar `xor ebx,edx; add edi,edx; jmp` deseniyle çözülür: decode edilen dword hem anahtara XOR'lanır hem VIP'ı (EDI) ilerletir — delta X = decode edilmiş dword'ün kendisi |
| **Çıktı** | VIP bağlantı yapısı (bağlı-liste — doğrusal akış YOK) + A-sınıf küçük deltalar (4-60, 4'ün katı = VIP ileri-atlamaları) |
| **Kanıt** | MOB: 49 runtime evrim + **1.346 benzersiz mutasyon kopyası** aynı semantiği taşıyor (eax/edx × esi/edi yazmaç varyasyonlu) |

**Ders (araç-laştırma anahtarı):** yazar EIP'lerini sayıp disassemble etmek
mutasyon ailesini tek hamlede çözer; decoder'ın
"ilerleme-ölçüsü=decode-edilen-değer" doğası VIP'in bağlı-liste yapısı
demektir. **SING ölçümü:** 1.283 mutasyon-site (V391).

## 3. Aşama H araç planı (devirt tohum → tam devirt köprüsü)

```
girdi  : tohum_siteleri.json (BL_06/L3 çıktısı) + bölüm baytları
          + (varsa) özgün referans imzaları
adım 1 : site başına her-hiza çözümleme (x86mini — mevcut, V469)
adım 2 : imza seti üret (opkod + çözülmüş hedef) — Y13 adım-1
adım 3 : semantik eşdeğerlik sınıflarıyla eşleştir (Y13 adım-3)
adım 4 : junk sınıfla + sonuç-etkisizlik KANITLA (Y13 adım-5)
adım 5 : VIP decoder serimi çıkar (Y73) → komut akışı bağlı-liste
adım 6 : komut→tip etiketle (Y14) → özgün mantık yeniden-inşa
çıktı  : devirt_raporu.json (özgün talimat dizisi + junk haritası
          + VIP bağlantı yapısı + tip etiketleri + kanıt referansları)
```

**Kabul kriteri:** özgün referans varsa talimat-birebirlik (42/42 ölçüsü);
referans yoksa junk-sonuç-etkisizlik kanıtı + semantik eşdeğerlik kapanışı.

## 4. V471 bağlantısı (IMGUIM profili)

İlk aile-dışı çiftte ölçülen **162 değişen .text bölgesinin 153'ü saf
import-koçanı** (`ff25/ff15` → `push/e8`) — bunlar L4 devirt hedefinin
somut girdisidir: koçan hedefleri (VM içi çözümleyici) Y73 serimiyle
izlenir, API adı çözülür, `call [IAT]` geri yazılır. Kalan 9 bölge
`8b/2d/a1` tek-talimat değişimleri — Y13 semantik eşdeğerlik sınıflarıyla
kapanır (BL_08 ile birlikte, ULTRA bileşeni).

## 5. Bilgi tabanı bağları

- `knowledge/tohum.yaml` — site envanteri + kalibrasyon (girdi üretimi)
- `knowledge/imzalar_v2.yaml` — profil sınıflaması (mutasyon yoğunluğu
  profil ekseninde: MOB/SING yüksek, IMGUIM import-koruma düşük)
- `doc/BL_06` — dispatch-site anatomisi (boru deseni; Y158 kuralları)
- Kaynak katalog: `download/Yontemler.md` Y13-Y15, Y73;
  `download/KAPASITE_ENVANTERI.md` satır-7
