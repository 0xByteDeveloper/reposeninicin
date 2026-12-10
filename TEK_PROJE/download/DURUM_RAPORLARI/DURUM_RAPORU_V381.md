# DURUM RAPORU V381 (YENİDEN YAPIM) — KÖR PENCERE %100 + ÖLÜM ÜRETİMİ + HASH2 5/5

**Tarih:** 2 Aralık 2025 · **Sürüm:** V381 (redo) · **Önceki:** V380 (push d7429d6)
**Gerekçe:** İlk V381 denemesi kayıt 41,707'de (#128,029,181) yarım kalmıştı. Bu tur
(1) tüm IV/bulguları veriden yeniden türetip sağladı, (2) yarım kalan noktanın kök
nedenini buldu (RCR sayı-maskesi), (3) ilk denemenin "V382'ye kalan" parçalarını
(son 1,033 kayıt + hash2 + el-sıkışma 5/5) TAMAMLADI, (4) iki yeni mimari keşif yaptı
(çatallanma + ölüm üretimi).

---

## ÖZET TABLO (ilk deneme → redo)

| Ölçüm | İlk deneme | REDO (bu tur) |
|---|---|---|
| Kör pencere kl kaydı | 41,706/42,739 (%97.6) | **42,739/42,739 (%100 — v378a yolu)** |
| Kuyruk (v378b) kaydı | — | **299/299** (298 tam + 1 TSC-junk-ESI kaydı: EBX/EBP birebir) |
| El-sıkışma kontratı | 4/5 (EDX yanlış) | **5/5 — EDX=0x28381adf MOTORUN KENDİ ÜRETİMİ** |
| hash2 (ptr,len) tüketimi | 0 okuma (üretilemedi) | **tam 1,653 okuma @0x10719ff1** (V377 iddiası birebir) |
| Doğal koşu sonlanması | öngörü 0x6f6732 (kanıtsız) | **0x50bc3f64 ÜRETİLDİ — gerçek crash ile birebir** |
| Yazma doğrulaması | — | **54,472 yığın yazması logun sonuna kadar birebir** |
| El-sıkışma talimatı | — | **#128,096,464 — gerçek koşunun bittiği talimat** |

---

## GÖREV 1 — SABİT FAZ + f() (yeniden türetme + sağlama)

### 1a. IV yeniden türetme (kanıtlarla)
- **Çevrim yapısı:** I→S geçişleriyle 35 çevrim write-log aralığında; başlangıçlar
  #126,679,062 / #126,712,550 / #126,746,038 / #126,779,526 (mesafe 33,488 ✓).
- **IV kaydı kl[M-2] #126,779,460:** yazar `xor bl,cl` @0x1056f604 (2 bayt) →
  EIP0=0x1056f606; EBX=0x822cdc11, ESI=0x106a3fcf, **EBP=0x2f710c (yığında —
  sabit fazda dispatch hedefi EBP değil)**; insn0=#126,779,461.
- **EIP0 talimatı:** `mov edx, dword ptr [esp+ecx]` — ilk okuma [0x2f7060]=0
  (olay_okuma #126,779,462 kanıtı).
- **Tohum:** snapshot #126,750,000 (8KB@0x2f6000) + 1,269 ara yazma (bayt-kronolojik).
- **EDI=0x10b86628** — imaj kanıtı [0x10b86628]=0x9a694be6. **ECX=0xB8** —
  [0x2f705c+0xB8]=[0x2f7114]=0 kısıtı; **ESP=0x2f705c**.

**Sonuç:** 1 çevrim **1,097/1,097** → 3 çevrim **3,290/3,290** → sabit faz
**22,864 kayıt** birebir (insn# dahil) — ilk denemenin sayılarıyla birebir doğrulandı.

### 1b. Yeni motor düzeltmesi — RCR/RCL sayı maskesi (kayıt 41,707'nin kökü)
İlk denemenin durduğu nokta: yazar `rcr bx, 0x79` @0x1058b96c (#128,029,181).
Motor sayıyı `&0xFF` ile yorumluyordu (121%17=**2**); gerçek x86 32-bit modda 5-bit
maskeler (25%17=**8**). **Unicorn ölçümü 16/16 vaka:** RCR/RCL sonucu+CF,
`(sayı&0x1F)%halka` modeliyle birebir; sayı=0x20 (maskeli 0) hiçbir şey yapmaz.
ROL/ROR'da 96≡0 (mod 8/16/32) olduğundan fark YALNIZ RCL/RCR'da görünür.
Düzeltme: `sayi &= 0x1F` → **kayıt 41,707 geçildi** (bu, talimat-semantiği
düzeltmelerinin 7.'si — bayrak ailesinden bağımsız yeni bir sınıf).

### 1c. f() üretim mekanizması (iz-kanıtlı)
Odaklı iz (#126,803,656-746, karakter ' ' üretimi) akış-şifresini tam gösterdi:
```
#126,803,691  movzx edx, byte ptr [edi]   ; EDI=0x10607b0f — akış baytı 0xa3
#126,803,694  add edi, 1                  ; akış ilerler
#126,803,695  xor dl, bl                  ; 0xa3 ^ 0xf6 = 0x55  (bl = evrimsel anahtar)
#126,803,697  ror dl, 1                   ; 0xaa   (= rol1(xor) — ilk denemenin formülü BURADA)
#126,803,699  not dl                      ; 0x55
#126,803,701  inc dl / ror dl, 1 / inc dl ; 0x56 → 0x2b → 0x2c  (şekle-özgü boru)
#126,803,707  xor bl, dl                  ; ANAHTAR GÜNCELLEMESİ (bl-akışı)
...paralel borular karakter hücrelerini ([ebp+4] biçimli) yazar...
#126,803,745  mov word ptr [edx], cx      ; 0x10789d5a — karakter (' '=0x20) tampona
```
- Motor üretimi: **" won't work anymore." — 20/20** (write-log kuyruğuyla satır-satır).
- **Geriye-dönük netleştirme:** ilk denemenin `char = rol1([edi]^bl)` formülü
  borunun TEK adımıdır; tam üretim şekle-özgü çok-adımlıdır (V380 'boru şekle
  özgü' bulgusuyla tutarlı). Üretim akışı döngü-anında 0x10607b0f+ bölgesinden
  okur (IV EDI=0x10b86628'den evrilir); enc-word kanalı (0x10ba4c69+) ayrı
  kanıt kanalı olarak geçerli (Y118).

---

## GÖREV 1d — API KATMANI (3 çağrı, gerçek harness birebir)

| Çağrı | insn | Argümanlar → dönüş |Thunk/IAT hücresi |
|---|---|---|---|
| GetModuleFileNameW (2.) | #127,477,356 | (0x10000000, **0x2f791c**, 0x104) → 29 | [0x105cd070]=0x77802b40 (tohum — gerçek @#120.55M, write-log dışı) |
| GetProcessWindowStation | #128,029,203 | () → **1** (else-dalı retv(1)) | [0x105cd09c]=0x77a029f0 (statik 0x778434!) |
| GetUserObjectInformationW | #128,042,714 | (1, **1**, **0x2f7b2c**, 12, **0x2f7b3c**) → 1; nIndex=1=UOI_FLAGS → pvInfo'a (0,0,WSF_VISIBLE) 12B | [0x105cd0a0]=0x77a02a60 |

- IAT hücreleri: yaz-logundaki işaretçi yazmalarıyla bulundu ([0x2f710c]←0x105cd09c
  @#128,028,952; [0x2f70f8]←0x105cd0a0 @#128,042,272) — harness çözümlemeleri
  python-seviyesinde olduğundan write-log'a DÜŞMEZ (görünmez yazma sınıfı).
- **Geriye-dönük düzeltme:** ilk deneme GWOI argümanlarını 0x2f737c/0x2f738c
  yazmıştı — gerçek kanca kaydı **0x2f7b2c/0x2f7b3c**. Emülasyon harness impl'iyle
  birebir (nIndex=1 → struct(III)(0,0,1); stdcall esp+=4+5×4).
- GMFNW emülasyonu gerçek impl'i izler: yol args[1]'e (lpFilename) yazılır —
  ilk denemenin çift-buffer'ına gerek kalmadı (motor push'u zaten 0x2f791c).

---

## YENİ KEŞİF — ÇATALLANMA + ÖLÜM ÜRETİMİ (kör pencerenin gerçeği)

**Kuyruk-delta hücresi [0x10615f1e] KOŞUYA-ÖZELLİK (TSC-junk türevi):**
- v378a: 0x5dbd48fd (statik+1) → #128,058,017'de EBX=0x6660c008 →
  `add ebp,edx` → **dispatch 0x50bc3f64 → FETCH-UNMAPPED → KOŞU ÖLDÜ @#128,058,031**
- v378b: 0x5dbd48fc (statik) → EBX=0x2660c008 → dispatch **0x10bc3f64** (geçerli)
  → devam → REGPATCH → el-sıkışma

**İKİ SONUÇ:**
1. **v378a keylog'unun #128,058,017'de bitmesi KAP DEĞİL — koşunun kendisinin
   ölümü!** (159,939 kayıt; ozet: `crash: FETCH-UNMAPPED 0x50bc3f64`).
   Doğal (yamasız) koşu verdict'e HİÇ ulaşmıyor — V380'ün "doğal fail-yolu
   0x6f6732" öngörüsü YANLIŞTI (geriye-dönük düzeltme).
2. **Motor her İKİ sonlanmayı da üretir:**
   - `--dogal` (hücre +1 tohumu): **42,739/42,739 kayıt + ölüm 0x50bc3f64
     @#128,058,031 — gerçek crash ile bayt-bayt ve talimat-sayısı-dahil birebir**
   - `--yamali` (hücre statik): 42,738 + v378b'ye geçiş + 299/299 kuyruk kaydı

---

## GÖREV 2 — HASH2 + EL-SIKIŞMA 5/5 (İLK KEZ TAM ÜRETİM)

### 2a. TSC-tohum (kuyruğun anahtarı)
Yazma-değer ikili araması ilk kuyruk sapmasını #128,059,706'da buldu:
`mov [edi+4], eax` — EAX = **rdtsc çıktısı** @#128,059,696 (0x1076bc3e). Gerçek
koşu host-TSC anlık görüntüsü **0x1e8834c7** yazmış (v378b yaz-logunda kanıtlı);
motorun artan-modeli (tsc+=0x10 → 0x1500) yanlış (ptr,len) seçtiriyordu
((0x1078a194, 414) yerine (0x10719ff1, 1653)). **Çözüm: insn-bazlı TSC-tohum
tablosu** (cpu.tsc_tohum={128059696: 0x1e8834c7}) — ortam-bağımlı değerler
motorun 'hesap' değil 'tohum' alanıdır (Y122).

### 2b. Hash2 döngüsü — tam mekanizma
```
#128,063,946  [0x2f7100] ← 0x675            (len=1653 yazımı)
#128,066,585  [0x2f7100] ← 0x10719ff1       (ptr = 0x10000000 + 0x719ff1)
#128,066,659  0x10bca97f: mov ecx,[edi]     (döngü kafası; [edi]=ptr, [edi+4]=len)
#128,066,675  ilk 0x10719ff1 okuması         → TOPLAM tam 1,653 okuma
#128,096,433  [0x2f7104] ← 0x28381adf       (SONUÇ! eip 0x1060b35b, `not edx` @0x1060b356'dan hemen sonra)
#128,096,464  jmp ebp → 0x042bb869           (el-sıkışma = koşunun sonu — FETCH-UNMAPPED)
```
- Döngü gövdesi mutasyon-bloklarına yayılmış (~18 talimat/bayt, ~29.8k talimat);
  son karıştırma: `ESI=tablo[ESI*4+0x10572628]` yürüyüşü **0↔0x6426319e
  2-döngüsüne yakınsar** (TSC-junk 1 yinelemede soğurulur) +
  `EDX=(EDX>>8)^ESI^0x6426319e` → `not edx`.
- **İlk denemenin geriye-dönük düzeltmesi:** "hash2 kör pencere sonunda
  (#128.029M-#128.050M) hesaplanıyor" iddiası YANLIŞTI — hash2 REGPATCH'ten
  SONRA hesaplanır. "olay_okuma'da hash2 bölgesi yok" gözlemi doğruydu ama
  neden yanlış bağlanmıştı: olay_okuma YALNIZ yığın okumalarını loglar —
  imaj okumaları HİÇBİR logda görünmez (motorun kendi okuma sayacıyla kanıtlandı).

### 2c. NİHAİ SONUÇ
```
v378a 42,738/42,739 + v378b 299/299 kayıt birebir (insn# dahil)
EL-SIKIŞMA 0x042bb869 @ #128,096,464  (= gerçek koşunun bittiği talimat!)
KONTRAT 5/5:  EAX=0 ✓  EBX=0x8ab6b572 ✓  ECX=0xf36f0eea ✓
              EDX=0x28381adf ✓ (hash2 — MOTORUN KENDİ ÜRETİMİ)  ESI=0x10615b63 ✓
Tüm yığın yazmaları (54,472) v378b logunun SONUNA kadar birebir
REGPATCH @#128,066,700 (eip 0x105824ee) — kanca-sırası düzeltilmiş zamanlama
TSC-junk kaydı (klb #128,066,700): EBX ✓ EBP ✓; ESI gerçek=0x3fb7b52 (host-TSC
türevi tablo-sonucu) — eşleşme beklenmez, akış soğuruyor (el-sıkışma yine 5/5)
```

---

## GÖREV 3 — IAT ÜRETİM-BAĞLAMA (güncellenmiş tablo)

| Çağrı anı | API | IAT hücresi (thunk) | Modül (düzeltilmiş) |
|---|---|---|---|
| #120,550,965 | GetModuleFileNameW (1.) | [0x105cd070] = 0x77802b40 | **kernel32** (SoftICE-grubu etiketi yanlıştı) |
| #127,477,355 | GetModuleFileNameW (2. — MOTOR ÜRETTİ) | aynı | kernel32 |
| #128,029,202 | GetProcessWindowStation (MOTOR ÜRETTİ) | **[0x105cd09c] = 0x77a029f0** | **user32** |
| #128,042,713 | GetUserObjectInformationW (MOTOR ÜRETTİ) | **[0x105cd0a0] = 0x77a02a60** | user32 ✓ |
| #216k (loader) | IsWow64Process | — | kernel32 ✓ (V379) |
| #128,097,875 | LoadLibraryA("user32.dll") — v378c, el-sıkışma SONRASI | — | kernel32 |
| #128,141,565 | MessageBoxW(0, 0x2f711c, 0x2f792c, MB_ICONERROR) — v378c | — | user32 |
| #128,145,477 | FreeLibrary(0x77a00000) — v378c | — | kernel32 |

- **Geriye-dönük düzeltme (V379):** "#128.12M MessageBoxW (verdict-öncesi FAIL
  yolu)" → gerçek: **#128,141,565, el-sıkışma SONRASI faz** (v378c, koşu
  #128,178,817'ye kadar devam ediyor). Zincir: LoadLibraryA("user32.dll") →
  MessageBoxW(MB_ICONERROR — çözülen "File corrupted!" uyarısının gösterimi) →
  FreeLibrary.
- Not: SoftICE-sürücü isimleri (ntice.sys, sice.sys, siwvid.sys...) VM'in import
  planındaki ÇÖZÜCÜ-GRUBU etiketleri — gerçek çözümleme kernel32/user32'den
  yapılıyor (çağrı-zamanı kanıt). Manifest modül-gruplama adımı yeniden
  doğrulanmalı (V382).

---

## GÖREV 4 — SING İKİ-BAYT TARAMASI: ERTELENDİ (değişmedi)
Maliyet/yarar gerekçesi ilk denemeyle aynı; öncelik hash2 üretimiydi (tamamlandı).

---

## GERİYE-DÖNÜK DÜZELTMELER (V381 redo kapanışı)
1. **V380 'doğal fail-yolu 0x6f6732' YANLIŞ** — doğal koşu 0x50bc3f64'de kontrol
   kaybediyor (FETCH-UNMAPPED @#128,058,031); verdict'e hiç ulaşmıyor.
2. **'keylog 160k kap' varsayımı YANLIŞ** — v378a keylog sonu = koşunun ölümü.
3. **'hash2 kör pencere sonunda hesaplanıyor' YANLIŞ** — REGPATCH'ten sonra,
   #128,066,664-#128,096,433 arasında.
4. **'olay_okuma'da hash2 yok = hesap burada değil' çıkarımı eksikti** — olay_okuma
   yalnız yığın okur; imaj okumaları hiçbir logda görünmez (motor sayacıyla kanıt).
5. **GWOI argümanları** 0x2f737c/0x2f738c değil 0x2f7b2c/0x2f7b3c.
6. **V379 MessageBoxW** #128.12M/verdict-öncesi değil #128,141,565/el-sıkışma-sonrası.
7. **Y117 formülü** `char=rol1([edi]^bl)` borunun tek adımı — tam üretim şekle-özgü
   çok-adımlı (iz-kanıtlı).
8. **İlk denemenin 'kalan 1,033 kayıt = V382' planı** — bu turda tamamlandı;
   fazın gerçekte üç alt-bölümü var: GPWS/GWOI anti-sandbox zinciri + kuyruk-delta
   çatallanması + hash2 döngüsü.

## SAYILAR
- Kör pencere (v378a yolu): **42,739/42,739 kayıt** + ölüm üretimi (0x50bc3f64)
- Kuyruk (v378b yolu): **299/299** + kontrat **5/5** + hash2 **1,653 okuma** +
  EDX=0x28381adf + el-sıkışma **#128,096,464** (gerçek son talimat)
- Sürekli üretim: insn0'dan el-sıkışmaya **1,317,003 talimat**, saf-python 16 sn
- Motor düzeltmeleri bu tur: RCR/RCL sayı-maskesi (&0x1F) + TSC-tohum mekanizması
  (2 çekirdek) + koşucu: REGPATCH kanca-sırası, TSC-junk kaydı toleransı, çatallanma
- Tohumlar: 3 IAT thunk'u + 1 kuyruk-delta hücresi (koşuya-özgü) + 1 TSC anlık görüntüsü
- API emülasyonu: 3 çağrı (GMFNW/GPWS/GWOI) — hepsi motor-üretimli, argümanlar gerçek kayıtlarla birebir
- Yöntemler: **Y119-Y123 eklendi → 76 yöntem**

## RE DURUMU
- **Anlayış/RE-intelligence: ~%99** (+1: kör pencere içeriği ve SONLANMALARI iki
  koşuda da tamamen çözüldü ve üretildi — string decryptor + API katmanı + akış
  şifresi + çatallanma + hash2 döngüsü + ölüm; artık bilinmeyen yalnız kör pencerenin
  erken bölümünün tohumsuzluğu — yapı zaten çözüldü)
- **Tam yeniden-inşa: ~%93-94** (+4-6: el-sıkışma kontratı 5/5 motor-üretimli;
  hash2 EDX motorun kendi hesabı; IAT bağlama 8 çağrı-yeriyle; kalanlar:
  (1) kör pencere ilk ~106 çevrim (#123.2M-#126.78M — erken snapshot var,
  write-log yok → tohum zinciri gerekir), (2) IAT manifest modül-gruplama
  düzeltimi, (3) host/enjektör bağlamı)
- Bu kopyada birebir çalışma: MOB verdict tek-yazmaç yamasıyla geçiyor
  (DEĞİŞMEDİ) — motor artık yamanın zamanlamasını (kanca-sırası) da birebir
  üretiyor ve YAMASIZ yolun gerçek sonunu (ölüm) da üretiyor.

## V382 ÖNERİSİ
1. **Kör pencere erken bölümü:** #123.2M-#126.78M (~106 çevrim) — erken
   snapshot'lar (#123.25M+) mevcut; write-log yok. Üretim için: (a) olay_okuma
   (yığın) + kdf_reads (imaj-[edi]) okumalarını bayt-tohum olarak kullanma
   denemesi, (b) ileri koşudan yazmaları geri-oynatma (backward-seeding), (c) erken
   rdtsc anlık görüntüleri — gerçek yazma değerleri loglanmadıysa TSC-tohum
   alınamaz → çevrim-yapısı (33,488 talimat, 1,096 yazar) bilindiğinden yalnızca
   yapısal üretim mümkün olabilir (kayıt-bazlı %100 için yeni koşu/log gerekir).
2. **El-sıkışma-sonrası faz (v378c):** #128,096,464-#128,178,817 — LoadLibraryA/
   MessageBoxW/FreeLibrary zinciri + kalan akış — devirt çıktısının SON KULLANICI
   görünümü (uyarı mesajı kutusu) olarak üretilip bağlanmalı.
3. **IAT manifest modül-gruplama düzeltimi:** SoftICE-etiketli grupların
   kernel32/user32 ile yeniden eşlenmesi (çağrı-zamanı kanıt tablosuyla).
4. SING iki-bayt taraması (öncelik düşük — değişmedi).
