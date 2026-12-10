# DURUM RAPORU V399 — STATİK ŞİFRE ENVANTERİ AÇILDI + ÖZET-SÜPÜRMESİ ÇÖZÜLDÜ + REZERV COĞRAFYASI DÜZELTİLDİ + VMP394 ÇİFTLİĞİ SINIFLANDI

**Tarih:** 4 Aralık 2026 · **Önceki:** V398 (tohum/P kökeni + VMP394 iki-yarım haritası + MOB rezerv ters profili + başarı-yolu sınırı)
**Hedef (kullanıcı talimatı):** (1) VMP394 mutasyon-kod çiftliğinin sistematik
çözümlemesi (sağlık-hizalı yeniden-hizalama; handler şablon sınıflaması; x64↔x86
aile karşılıkları); (2) MOB .retard0 4 MB hiç-dokunulmamış bölge; (3) MOB 3.824 KB
rezervinin faz-eşleşme tablosu; (4) SING şablon komşuluğu (0x10ae1000 statik tarama).

---

## ÖZET

Dört görev tamamlandı — V399'un başlığı **statik çözümleme devrimi**: V398-1'in
aile kapalı formu (K[j]=NOT((ROL(SEED,j+1)&0xFFFF)+(j+1))) koşuya ihtiyaç
duymadan TÜM şifreli envanteri açtı. **(1) AİLE MESAJ SETİ TAM OLARAK ÇÖZÜLDÜ:**
SING .UzA2'de **6 statik şifreli mesaj bloğu** (5'i YENİ: 'The procedure entry
point %c could not be located...' · 'The ordinal %d...' · 'Initialization error
%d' · 'A debugger has been found running in your system...' · 'Sorry, this
application cannot run under a Virtual Machine.') — hepsi j0=0 (blok-başına K
yeniden-başlar), ilk karakter tohum'dan; **MOB .retard1'de de AYNI 6 mesaj**
statik bulundu (3'ü TEK parite — çift-parite taraması olmadan kaçırılıyordu);
SING↔MOB metinler 6/6 BİREBİR (yalnız SEED farklı). Her blokun öncesinde
**taban|mesaj-ID işaretleyicisi** (SING 0x3d80+ID · MOB 0x3a20+ID · Δtaban=0x360;
ID: 3=debugger 4=file-corrupted 11=init 17=vm 22=procedure/ordinal) — mesaj
tablosu girişi. **(2) MOB ÖZET-SÜPÜRMESİ ÇÖZÜLDÜ (V399'un ikinci başlığı):**
yeni çift-bölge-filtreli img-ring + SAYFA-HARİTA kanallarıyla (v399a/b —
determinizm 5/5 kanal birebir) V398-3'ün "3.824 KB hiç-okunmayan rezervi"nin
**kuyruğu aslında tam-koşuda bir kez bayt-bayt okunuyormuş** (529.780 tekil
okuma #83,4-91,8M, 16 talimat/bayt). Okuyucu: **0x10721d6d `movzx esi,byte[eax]`
→ `xor esi,ecx` → S[·]@0x1075d7e0 → `(ecx>>8)^esi^0x23824eda`** — zincirli
S-box **dosya-bütünlük özeti**; kapsam = PE-başlık 632 B + .retard1 7.077.888 B
+ .reloc 1.484 B + .rsrc 233 B (korunan yükün TAMAMI; .retard0/.text/.rdata/.data
HARİÇ) — **koşunun ~%88'i bu geçiş**; en sıcak sayfanın (0x1075d000, 7.016.057
okuma) kimliği de çözüldü (S-box tablosu). **(3) REZERV COĞRAFYASI DÜZELTİLDİ:**
V398-3'ün "tek-çiftlik, ikiz yok" hükmü ve "3.824 KB gerçek akış" sayısı yanlış
yerdeydi: **.retard0 = uyku ikiz-katmanı** (TÜM .retard1 kaynaklı Y191 testi:
860 ikiz blok = 3.440 KB, %84 + GERÇEK REZERV 134 blok = **536 KB** + 25
yapısal; tam koşu dokunuş: 1×4B #50,110 @0x1017cf20, değer 0) — **SING .UzA0 ↔
.UzA2 ile AYNI mimari** (SING: 748 ikiz + 73 gerçek = 292 KB; V397-4'ün 308
KB'siyle uzlaşır). Faz-eşleşme tablosu 8 fazla kuruldu: **.retard0 gerçek
rezervi HİÇBİR fazda okunmuyor** (özет kapsam-dışı + uyku katmanı). **(4) VMP394
ÇİFTLİĞİ SINIFLANDI:** ada envanteri birebir yeniden-üretildi (964 ada ·
8.093.440 bayt — yöntem determinizmi); giriş-tohumlu yeniden-hizalama: 1.578
giriş, gerçek sınırlar grid'den bağımsız (yalnız 5'i grid-0), akış sağlığı
**%85,2** (pencere eşiği %70); imza sınıflaması: **1.578 girişten 1.551 tekil
imza (1.541 singleton) — çiftlik tamamen yer-başına mutasyonlu**; yapısal aile:
pushfq'lu 353 handler (%22, 0x630984 tarzı); x86 yazıcı-şekli x64'te YOK (dürüst
negatif — aile bağlantısı yazıcı-düzeyine uzanmıyor); junk sözlükleri farklı
(x86: cmc/clc/stc %6-12,5 · x64: yığın/aritmetik çöpü) amaç aynı; 0x7178fc →
0x630984 (pushfq + dönüş-adres karıştırma + sabit-çözme) → 0x6be635 (bağlam
yürüyüşleri + 3 çağrı) zinciri tam gövdeyle çözüldü. Yöntem kataloğu **Y200'e**
ulaştı (Y196-Y200 eklendi).

---

## GÖREV 1 (V399-1) — VMP394 MUTASYON-KOD ÇİFTLİĞİ: SİSTEMATİK SINIFLAMA

### 1a. Ada envanteri yeniden-üretimi — yöntem sağlaması

Y192 kalibresi birebir tekrar edildi: **964 ada · 8.093.440 bayt (%52,5 bölge)** —
v398_2 çıktısıyla TAM aynı (pencere sınıfları, boyut dağılımı, en büyük adalar).
Ölçüm yöntemi deterministik; harita güvenilir.

### 1b. Sağlık-hizalı yeniden-hizalama (giriş-tohumlu)

1.578 doğrulanmış giriş (prolog taraması, yine birebir) gerçek talimat
sınırlarından ileri çözüldü:

| Ölçüm | Sonuç |
|---|---|
| giriş & 0xFF dağılımı | en çok 220/210/223 (13'er) · grid-0'da yalnız **5** · %16 hizalı 104 |
| giriş-akışı ort sağlık | **%85,2** (pencere-taraması eşiği ≥%70 — gerçek sınırlar daha sağlıklı) |
| akış uzunluğu (ret/dış-atlamaya kadar) | ort ~31 talimat — çiftlik KÜÇÜK handler'ların çağrı-grafı |
| doğrudan akış kaplaması | ada baytlarının %0,6'sı (akışlar kısa — çağrı kenarlarıyla devam eder) |
| ort talimat uzunluğu | **4,93 bayt** (motor kütüphanesi referansı 4-5 ✓) |

### 1c. Handler şablon sınıflaması — ÇİFTLİK TAMAMEN MUTASYON-TEKİL

Junk-ayıklı imza (mnemonic + operand-şekli, ilk 12): **1.551 tekil imza / 1.578
giriş — 1.541 singleton.** En büyük aile 14 üye (`push_r, call_i` genel thunk);
≥2 üyeli yalnız 10 aile. Mutasyon imzayı da çeşitlendiriyor — tam-imza eşleşmesi
beklenemez (Y200 dersi). **Yapısal aile: pushfq'lu 353 handler (%22)** — 0x630984
tarzı bayrak-kaydı ailesi çiftliğin en büyük yapısal sınıfı.

### 1d. x64↔x86 aile karşılıkları

- **x86 yazıcı-handler x64 karşılığı: 0** (`mov r,[r]; mov r16,[r+4]; add r,6;
  mov [r],r16` şekli giriş-akışlarında da yok; tablo-tüketici 3'lüsü de 0) —
  V396-2'nin {adres,u16} yaz-kaydı aile-ortaklığı yazıcı-ŞEKLİ düzeyine
  uzanmıyor; dürüst negatif (desen yokluğu = mimari fark kanıtı).
- **Junk sözlükleri farklı:** x86 aile (MOB/SING) bayrak-çöpü kullanıyor (cmc/clc/stc
  %6-12,5: yazıcı %12,5 · süpürücü %6,2 · özet-devam %12,5); VMP394 x64
  bayrak-çöpü ≈%0 — onun yerine **yığın/aritmetik çöpü** (`shl byte[rsp],0xb6`
  · `shr si,0x81` · `mov bpl,0xb5` · `xchg [rsp+rdi-imm],rax`). Amaç aynı
  (anlamsız-op ekleme), sözlük farklı — iki farklı mutasyon motoru.
- **Karşılık pozitif olan tek yapı: bayrak-kaydı** — x86 pushfd ↔ x64 pushfq
  (353 handler) + dönüş-adres karıştırma.

### 1e. 0x7178fc zinciri — üç katman tam gövde

```
0x7178fc (BAĞLAYICI):  push rcx; push rbp; push rsi; push rdi;
                       call 0x630984; call 0x45f405; push rcx; call 0x43d3ff;
                       call 0x5f3c7b ... + aritmetik çöp (neg r14w; or ebp,imm)
0x630984 (HANDLER):    pushfq                    ← bayrak-kaydı (aile: x64 pushfq)
                       add [rsp+8], 0x1adc9b     ← DÖNÜŞ-ADRESİ KARIŞTIRMA
                       push r15; movabs rbp, 0x3c81719b9f26cc8f
                       mov rsi,rbp; push rbp; shl byte[rsp],0xb6 (çöp)
                       mov rcx,[rsp+0x18]; mov rcx,[rcx]   ← BAĞLAM çift-yönlendirme
                       mov rdi,[rsp]; xor edi, 0xc73e179c  ← SABİT-ÇÖZME
                       call 0x6be635
0x6be635 (İŞÇİ):       lea rcx,[rcx-0x26d3c759]; mov r15,rdi; cmp rdi,[rsp+8];
                       call 0x5c0322; call 0x65d451; call 0x5ceac6
                       mov rdx,[rsp+rbp-imm]; mov rdx,[rdx+rsi-imm]  ← veri yürüyüşü
                       lea rsp,[rsp+8]; ret
```

Çiftlik mimarisi: **bağlayıcı → bayrak-kaydı/sabit-çözme handler'ı → bağlam
yürüyücü işçi** — her katman yer-başına mutasyonlu, çağrı-grafı örülmüş.

---

## GÖREV 2 (V399-2) — MOB .retard0 (4 MB): UYKU İKİZ-KATMANI

### 2a. Tam-koşu dokunuş kanıtı (v399a ring1 — .retard0 filtreli)

**TAM KOŞUDA TEK OKUMA:** `#50.110 @0x1017cf20 (4 bayt) · değer 0x00000000 ·
okuyucu EIP 0x105873e0` (genel dword-yükleme handler'ı — `mov ecx,[edx]`;
özel bir .retard0 okuyucusu değil). V398-3'ün ".retard0 img kanalında 0 okuma"
bulgusu #118,5M+ PENCERESİNE göreydi — tam koşuda 1×4B'ye düzeltildi.
Çalışma-zamanı belleği statik dosyayla **4.177.421 bayt birebir** — içerik
tamamen mevcut, yalnız uyuyor. Özet-süpürmesi de kapsamına ALMIYOR (Görev 3).

### 2b. İçerik profili ve ikiz testi (düzeltici ölçümle)

1.019 blok: 664 yüksek-ent akış-benzeri · 334 geçiş · 21 kod-benzeri · 9
düşük-ent yapısal (0x10173000-0x10179000 bölgesi; dokunulan tek sayfa 0x1017c000
bu bölgede, ent 2,82). **Karar verici sınıflayıcı Y191 (TÜM .retard1 kaynağı,
içerik-bazlı birleşik 32-mer sözlüğü):**

| | SING .UzA0 (↔ TÜM .UzA2) | MOB .retard0 (↔ TÜM .retard1) |
|---|---|---|
| uyku katmanı boyutu | 3.468 KB | 4.064 KB |
| İKİZ (canlı bölümün kopyası) | 748 blok = 2.992 KB (%86) | **860 blok = 3.440 KB (%84)** |
| GERÇEK REZERV (0 eşleşme ∧ ent>7,5) | 73 blok = **292 KB** | 134 blok = **536 KB** |
| yapısal | 25 blok | 25 blok |
| tam-koşu dokunuş | (V396-4: img-okuma 0) | 1×4B |

**V398-3'ün "tek-çiftlik mimarisi, ikiz yok" hükmü DÜZELTİLDİ:** ikiz kopya
.retard1'in İÇİNDE değil, **.retard0'da** — MOB da ikiz-katman mimarisi
(SING .UzA0 ↔ .UzA2 ile özdeş desen; aile mimarisi dördüncü kanıtla pekişti).
MOB'un gerçek rezervi 536 KB; SING'inki 292 KB (V397-4'ün 308 KB ölçümüyle
uzlaşır — kaynak-kapsamı farkı açıklandı).

### 2c. Statik şifre katmanı mı? — HAYIR

Y196/Y197 taramaları .retard0'da **statik şifreli mesaj bulamadı** (6 aile
mesajının tamamı .retard1'de). .retard0 = ikiz kod + gerçek rezerv akışı;
mesaj katmanı değil. "İkinci bekleyen-akış katmanı" sorusunun yanıtı:
**bekleyen-akış katmanı EVET (536 KB gerçek rezerv), mesaj katmanı HAYIR.**

---

## GÖREV 3 (V399-3) — REZERV↔FAZ EŞLEŞME TABLOSU + ÖZET MAKİNESİ

### 3a. Yeni koşu altyapısı (Y198) ve determinizm

v399a (çift bölge-filtreli img-ring) + v399b (sayfa-harita + eip'li ring2).
Determinizm çapraz-kanıtı: api_insn · rdtsc · keylog · sayfa_okuma **v378m ↔
v399a ↔ v399b 4/4 kanal BİREBİR** + MBW #128.141.565 / son #128.178.817 birebir
(özet yalnız TAG alanında farklı). Pasif kanca kanalları determinizmi bozmuyor.

### 3b. ÖZET-SÜPÜRMESİ — koşunun %88'inin kimliği

Sayfa-harita: .retard1'in **1.432 sayfası TAM 4.096'şar kez okunmuş** (her bayt
tam bir kez); 1.618 sayfanın ilk-okuyucusu **EIP 0x10721d6d**. Gövde çözümlemesi
(Y199):

```
0x10721d6d: movzx esi, byte ptr [eax]      ← imleç baytı (eax)
0x10721d70: xor   esi, ecx                 ← anahtar-bayt ile karıştır
0x10721d73: and   esi, 0xff
0x10721d79: test  esi, 0x4ea65d16          (çöp)
0x10721d7f: mov   esi, [esi*4 + 0x1075d7e0]  ← S-KUTUSU (256 dword)
            — 0x105813c2 devamı —
0x105813c2: shr   ecx, 8
0x105813c5: xor   ecx, esi                 ← zincir: durum güncellenir
0x105813cb: xor   ecx, 0x23824eda          ← sabit karıştırma
0x105813c7: inc   eax; dec edx             ← imleç ilerler, sayaç azalır
```

**Zincirli S-box özeti:** durum `ecx = (ecx>>8) ^ S[b^cl] ^ 0x23824eda`, bayt
başına 16 talimat (VM-dispatch örülmüş), **#556.704 → #120.327.841 (~%88 talimat
payı)**. Kapsam: **PE-başlık 632 B + .retard1 7.077.888 B + .reloc 1.484 B +
.rsrc 233 B** = korunan yükün tamamı; .retard0/.text/.rdata/.data HARİÇ (bu
dışlama, .retard0'ın uyku-katmanı olduğunu bağımsız kanıtlar). En sıcak sayfa
**0x1075d000 (7.016.057 okuma) = S-kutusu tablosu** — V378'den beri açıklaması
bulunamayan sayfanın kimliği çözüldü.

### 3c. V398-3 düzeltmesi ve faz tablosu

v399a ring2 (ana rezerv filtresi): **529.780 tekil bayt okuması #83.369.201-**
**#91.845.665** — V398-3'ün "3.824 KB hiç-okunmuyor" bulgusundaki bölgenin
kuyruğu (0x10ac24a4-0x10b43a18) süpürmeyle BİR KEZ okunuyormuş; kalan kısım da
süpürmenin erken evrelerinde. "Rezerv" değil **süpürme-kapsamlı soğuk bölge**.

8 fazlı tablo (olay işaretleyicileriyle):

| Faz | Aralık | Okuma coğrafyası (img-kanalı penceresi + sayfa-harita) |
|---|---|---|
| F0 init | #0-556.704 | IAT/EP kurulumu; sıcak sayfaların ilk dokunuşu; **.retard0 1×4B** |
| F1 özet+VM | #556.704-127.477.355 | **SÜPÜRME (tüm korunan yük, her bayt 1×) + sıcak çalışma-takımı (44 sayfa: çiftlik+akış+S-kutusu)**; MOB mesaj-şablonu imleci ilk kez #123.269.222'de |
| F2 kimlik-2 | #127,48-128,03M | sıcak sayfalar yoğun (18.909) + soğuk 810 |
| F3 masaüstü | #128,03-128,10M | sıcak 3.398 · soğuk 1.343 |
| F4 user32 | #128,10-128,12M | soğuk 836 · sıcak 256 |
| F5 isim-KDF+mesaj | #128,12-128,14M | şablon imleci + KDF okumaları (2.185 kanal) · soğuk 770 |
| F6 MBW-fail | #128,141,565-128,145,477 | soğuk 145 |
| F7 temizlik | #128,15-128,18M | soğuk 1.229 · sıcak 5 |

**Nihai rezerv↔faz hükmü:** .retard0 gerçek-rezervi (536 KB) **HİÇBİR fazda
okunmuyor** — özet kapsam-dışı + hiçbir tüketim-yolu dokunmuyor. Aile rezerv
karşılaştırması: SING 292 KB ↔ MOB 536 KB (1,8×).

---

## GÖREV 4 (V399-4) — SING ŞABLON KOMŞULUĞU + STATİK ŞİFRE ENVANTERİ

### 4a. Şablon doğrulaması + sayfa yapısı

0x10ae1b4a: statik dosyadan 125/125, yüksek bayt=0, statik==runtime. Sayfa
0x10ae1000: 64B entropi 5,0-5,8 (şablon bloğu 6,588; öncesi 7,426 · sonrası
7,699 — şablon orta-entropili bir yuvada); blok öncesi uzunluk-alanı YOK.
**Devam hipotezi RED:** şablondan sonra K[126+] ile 0/32 yazdırılabilir — blok
126 birimde biter, temiz sınır.

### 4b. STATİK ŞİFRE ENVANTERİ (Y196/Y197) — 6+6 mesaj, aile seti özdeş

| # | Mesaj (ilk karakter tohum'dan) | SING .UzA2 | MOB .retard1 | ID |
|---|---|---|---|---|
| 1 | File corrupted! This program has been manipulated... won't work anymore. (126) | 0x10ae1b4a (çift) | 0x10ba4c6b (TEK) | 4 |
| 2 | A debugger has been found running in your system. Please, unload it... (105) | 0x10bdfb03 (TEK) | 0x1075e620 (çift) | 3 |
| 3 | The procedure entry point %c could not be located in the dynamic link library %c (80) | 0x105ef582 (çift) | 0x10768e00 (çift) | 22 |
| 4 | The ordinal %d could not be located in the dynamic link library %c (66) | 0x10621772 (çift) | 0x105ac74e (çift) | 22 |
| 5 | Initialization error %d (23) | 0x10b8c784 (çift) | 0x1056de19 (TEK) | 11 |
| 6 | Sorry, this application cannot run under a Virtual Machine. (59) | 0x10ab073b (TEK) | 0x10b7be17 (TEK) | 17 |

- **SING↔MOB metinler 6/6 BİREBİR** — aile mesaj seti tam; yalnız SEED (ve
  işaretleyici tabanı) farklı.
- Her blok **j0=0** — her mesaj kendi K akışını baştan başlatır (MOB'un
  çalışma-zamanı j0=105'i: mesajın kendi bloğu içindeki derin-ofis; statik
  blok yine j0=0'dan başlar).
- 6 bloktan 4'ü TEK-parite hizada → yalnız çift-parite tarama sistemli blok
  kaçırıyor (v399_4'ün ilk taraması 3 MOB mesajını bu yüzden göremedi).
- **İşaretleyici:** her blokun hemen öncesindeki u16 = taban|ID (SING tabanı
  0x3d80 · MOB 0x3a20 · Δ=0x360 sabit) — mesaj-tablosu girişi yapısı. Sayım:
  değer tek başına ayırt edici değil (3,5M u16'da her ID ~50 kez rastgele
  geçiyor) — işaretleyici artı-sonuçsal özellik; keşif aracı Y196/Y197.
- .UzA0/.retard0'da statik mesaj YOK (her iki yöntemle) — mesaj katmanı yalnız
  canlı bölümlerde.
- MOB file-corrupted şablonunun tüketimi: imleç ilk okuma **#123.269.222**
  (F1 kuyruğu — mesaj üretimi #123,3M'de başlıyor, pencerede 252 okuma).

### 4c. Anlamı

Şifreli akış = **mesaj-tablosu + kapalı-form şifre** mimarisi: 6 hazır mesaj,
her biri bağımsız K-akışıyla şifreli, tablo girişi işaretleyicili. Fail-yolu
ID=4'ü seçti; diğer beşi (debugger/VM tespiti, yükleme hataları, init hatası)
bekleyen yollar — hepsi bu kopyada statik çözülebilir durumda.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V398 | V399 |
|---|---|---|
| mesaj envanteri | 1 statik şablon (SING, V396) | **6 statik mesaj × 2 imaj; aile seti 6/6 özdeş; taban\|ID işaretleyicisi; 4/6 tek-parite** |
| MOB rezervi | "3.824 KB gerçek akış; ikiz yok" | **DÜZELTİLDİ: .retard1 soğuk = süpürme-kapsamlı; gerçek rezerv .retard0'da 536 KB; ikiz 3.440 KB (%84)** |
| MOB mimarisi | tek-çiftlik | **İKİZ-KATMAN (.retard0 uyku ikizi + .retard1 canlı) — SING ile aynı; 4. aile kanıtı** |
| özet makinesi | (bilinmiyordu) | **S-box zincirli özet çözüldü: 0x10721d6d/0x105813c2; kapsam=korunan yük; koşunun %88'i; S-kutusu sayfası kimliklendirildi** |
| .retard0 | "hiç dokunulmamış" (pencere-relatif) | **tam-koşu 1×4B (#50.110, değer 0); statik=runtime; ikiz+536 KB gerçek rezerv** |
| VMP394 çiftliği | 964 ada, 1.578 giriş (grid) | **yeniden-hizalama %85,2 sağlık; 1.551/1.578 tekil imza (tam mutasyon); pushfq ailesi 353; x86 yazıcı-şekli x64'te YOK; zincir 3 katman çözüldü** |
| koşu altyapısı | img-ring (tek filtre) | **+ ikinci bölge-filtreli ring + SAYFA-HARİTA (zaman+eip eksenli okuma coğrafyası); determinizm 5/5** |

---

## TESLİMATLAR

- `DURUM_RAPORU_V399.md` (bu dosya) · `v399_kritik_bulgular.json`
- Betikler: `v399_1_ciftlik_sistematik.py` · `v399_2_retard0.py` ·
  `v399_2b_marker_rezerv.py` · `v399_3_rezerv_faz.py` · `v399_4_sing_sablon.py` ·
  `v399_4b_ek.py` · koşu betikleri `v399_kosu_a.sh` · `v399_kosu_b.sh`
  (+ `v373_diff.py` V399 yamaları: ikinci img-ring · sayfa-harita · eip'li ring dökümü)
- Çıktılar: `work/v380/` → `v399_sing_sablon.json` · `v399_statik_sifre_envanteri.json` ·
  `v399_retard0.json` · `v399_marker_rezerv.json` · `v399_rezerv_faz.json` ·
  `v399_ciftlik_sistematik.json`; `work/v378/` → v399a (çift-filtre ring: retard0
  1 kayıt · rezerv 529.780 kayıt) + v399b (sayfa-harita 1.717 sayfa · eip'li
  ring2 1.429.016 kayıt)
- `Yontemler.md` → **Y196-Y200** eklendi (katalog Y200'e ulaştı)

---

## SIRADAKİ ADIMLAR (V400 ÖNERİSİ)

1. **SING özet-paraleli:** SING koşusunda da aynı S-box özet geçişi var mı?
   (v396a/v397t kanallarına sayfa-harita koşusu; SING'in 0x10aa
   dosya-bütünlük denetimleri ile özet-süpürmesinin ilişkisi; SING'de süpürme
   kapsamı ve S-kutusu sayfası karşılığı.)
2. **Özet→kapı değeri-akışı:** MOB özet durumunun (ecx zinciri) son değeri
   NtRaiseHardError öncesi nerede kullanılıyor — özet sonucunun kapı kararına
   değer-düzeyinde izlenmesi (keylog/iz-pencere koşusu).
3. **Mesaj seçicisi:** fail-yolu ID=4'ü seçti — diğer 5 mesajın (debugger/VM/
   procedure/ordinal/init) HANGİ koşulda seçildiği: işaretleyici tablosundan
   geriye doğru seçim kodunun statik izi + seçici koşulların koşu-kanıtlı
   doğrulanması.
4. **Mesaj-tablosu yapısı:** işaretleyici u16'lardan geriye tablo düzeninin
   statik çözümlemesi (giriş boyutu, sıralama, 6 slotun ötesinde boş slotlar
   var mı) — .retard1/.UzA2'de tablo-tabanlı envanter taraması.
