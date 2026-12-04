# DURUM RAPORU V404 — TOHUM KANALI ELİNDİ (ÖNGÖRÜ-BİREBİR) · fn1 = TEMBEL-İSİM YÜKLEYİCİSİ (KDF KODDA!) · İŞ-LİSTESİ = MESAJ KUYRUĞU · SING EL-SIKIŞMASI YAKALANDI

**Tarih:** 5 Aralık 2026 · **Önceki:** V403 (tohum-soyu + çevre-kanalları kapandı + iş-listesi
işaretçileri, commit 266e617)
**Hedef (kullanıcı talimatı):** (1) çatlak-yerelleştirme — PATCH [0x106d4d51] tohum-kayması
testi (tohum-girdi zinciri vs akış ikilemi) + akümülatör soyunun derin hop-takibi; (2)
0x106c4817'nin 6.175-EIP yürüyüşünün haritası (ne hesaplıyor? çağrı grafiği; argüman
sözleşmesi); (3) SING iş-listesi dökümü (el-sıkışma anında işaretçiler var mı?); (4)
orijinal-dosya elde etme yolları (Δk'in TAM çözümü için). Ek: kullanıcı üç sorusu — retard1
şifreli isimler çözüldü mü? Unicorn'a koşuya gerek var mı? MOB formülleri SING'de eksiksiz
yürüdü mü?

---

## ÖZET

Üç koşu (v404a/b/s — ~32 dk saf x86) + statik dalgalar. Turun dört başlığı:

**(A) TOHUM KANALI KAPANDI — ÖNGÖRÜ ADRES+TALİMAT-NO BİREBİR (Görev 1):** Transfer
cebirinden ilk-adım yeniden-kuruldu (pipe_1 = bswap(rol1(not(w⊕k)) − 0x3a081084); iniş =
0x10bb2287 + operand) ve **13/13 tohum-kayması (Δ = ±1,±4,±5,±8,±0x10,±0x20,+0x479) offline
imaj-dışı çıktı**. v404a koşusu: PATCH [0x106d4d51]=0x49c181da (Δ=+1) → keylog tohumu
**0x10615fe1 BİREBİR** yakaladı → ilk dispatch `jmp ebp`@#128,056,267 inişi **0x4b5e8d5a**
→ **FETCH-UNMAPPED @#128,056,268 — öngörüyle tam isabet**. Tohum-girdi dword'u, 643 baytlık
digest bölgesi [0x10b87ebf,0x10b88142) ve akümülatör borusu (tamamı çözüldü:
`acc = not(neg(rol1((w⊕EBX)+0x50bc5051)) − 0x329031fc)`) KATI: herhangi bir değişim tohumu
kaydırır → ilk iniş imaj-dışı → crash. **Dosya verdict'e kadar KOŞUYOR — çatlak tohum
kanalından giremez.**

**(B) fn1 ÇÖZÜLDÜ — İSİM-KDF KODUN İÇİNDE (Görev 2):** 0x106c4817 = **TEMBEL-İSİM
YÜKLEYİCİSİ**: gövdesinde `mov eax, 0x37a93a62` — **isim-KDF SEED'İ literal olarak kodda!**
+ `rol eax,cl / add al,dl / xor al,[edi+esi]` döngüsü = V376'nın statik çözdüğü formülün
**çalışma-zamanı uygulaması**; 260-bayt çerçeve (GMFNW nSize!) = isim tamponu; LoadLibraryA
IAT'den doğrudan çağrılır; **argüman sözleşmesi: EAX = şifreli isim-blob işaretçisi**
(`fn1(arg) = LoadLibraryA(nameKDF_decrypt(arg, 260))`). V403'ün "6.175-EIP büyük kod yolu"
iddiası **düzeltildi**: %99,2'si null-sayfa (0x0-0x3000) lineer gezinti — 2-bayt adımlı
`add [eax],al` sıfır-yürütmesi (fn1'in RET'i el-sıkışma [ESP]=0'a döndü → 0x0'dan 0x2ffe'ye
6.118 adım); **gerçek fn1 kodu 52 EIP**. V403'ün "API çağrısı 0" iddiası da **düzeltildi**:
fn1 her senaryoda LoadLibraryA çağırdı (arg-tampon 0x2f6f54 hex-döküldü — şifreli; kaynak
sıfırlarınca KDF keystream'i görünüyor). **fn2 = bağlam-kaydı + isim-tablosu yürüyüşü**:
el-sıkışma bağlamını imaja yazar (δ, hash2, user32.dll, yığın-işaretçisi) VE 0x1055xxxx
isim-tablosu bölgesinde **4.342/9.565 tekil-EIP GERÇEK VM yürüyüşü** (null-artefaktı yok).

**(C) İŞ-LİSTESİ = MESAJ KUYRUĞU (yeni WLDUMP kanalı):** MOB iş-listesi tam çözüldü:
[hash2, fn1(yükleyici), fn2(kayıt+yürüyüş), imaj-tabanı, 0, 0x800c, **UTF-16 "File
corrupted! This program has been manipulated and maybe it's infected by a Virus or
cracked. This file won't w…"**] — koruyucunun bütünlük uyarısı iş-listesine gömülü. **SING
el-sıkışması ilk kez yakalandı** (v404s: REGPATCH Δk_sing → iniş 0x042bb869 @#141,307,707,
EDX=0xf3d98eb0=δ_sing ✓): iş-listesi = [ntdll-işaretçisi, 0x50000018, 4, 3, yığın-ipleri,
0, **0x800c**, 0, imaj-tabanı, **aynı UTF-16 mesaj**] — aile paylaşımlı (0x800c + taban +
mesaj); **fn1/fn2 eşdeğeri YOK** — SING'in yakalanan anı fail-path durumu (OK-yol bu
kopyada hiç yürümedi, devam-fonksiyonları doldurulmadı); MOB'un temiz sözleşmesi
([ESP]=0+user32.dll, EBX=beklenen-anahtar) SING'de yok — SING doğrudan host-VIP'ye atlıyor.

**(D) ORİJİNAL-DOSYA YOLLARI BELGELENDİ (Görev 4):** MOB: unknowncheats indirme id=40993
("mobware-metin2.dll"), elitepvpers konu 5149223 ("[RELEASE] Mobware Multihack - GF", 106+
sayfa), metin2hub konu 3096, 4metin.ro arşiv aynası (t804). SING: elitepvpers konu 5248669
("[FREE][RELEASE][RODNIA] Singularity Multihack" — SING, RODNIA özel sunucusu için bir
multihack; Xenos enjektör + F12 menü). TÜM kaynaklar Cloudflare/anti-bot + kayıt kapılı —
bu kumboxtan otomatik erişim engellendi (headless tespiti); insan oturumu gerektirir.

---

## GÖREV 1 (V404-1) — ÇATLAK-YERELLEŞTİRME: TOHUM KANALI ELENDİ

### 1a. Akümülatör soyunun derin hop-takibi (statik dalga)

Digest yürüyüşü **[0x10b87ebf, 0x10b88142) — 643 bayt** çıktı: ESI byte-byte+dword karışık
(+1/+4 adımlı, 113 keylog kaydı) yürür; her konumda imaj okuması + EBX (yürüyüş anahtarı)
mutasyonu; son adımda `acc = not(neg(rol1(([0x10b88142] ⊕ 0xef49c3d6) + 0x50bc5051)) −
0x329031fc) = 0xc69fde07`; **tohum = [0x106d4d51] + acc = 0x49c181d9 + 0xc69fde07 =
0x10615fe0**. [0x10b88142]=0x16028663 ve [0x106d4d51]=0x49c181d9 **dosya=çalışma-zamanı
birebir**. Tohum kanalının girdi evreni: 4 bayt (tohum-girdi) + 643 bayt (digest) — hepsi
statik dosya baytları.

### 1b. İlk-adım transfer cebiri + öngörü cetveli

Doğal yürüyüşün ilk adımı REGRING'den yeniden-kuruldu: `operand_1 =
bswap(rol1(not([0x10615fdc] ⊕ EBX_0)) − 0x3a081084) = 0xffb2c656`; `anahtar_1 = EBX_0 ⊕
operand_1`; `iniş_1 = 0x10bb2287 + operand_1 = 0x106de8dd` (geçerli handler — doğal koşuyla
birebir). **Cetvel:** 13 Δ değerinin HEPSİNİN ilk inişi imaj-dışı (0xadc6e244…0xe6c2599d) —
beklenen crash olasılığı ~%99,97 (imaj 0xC03000/2³² ≈ %0,03).

### 1c. v404a öngörü-koşusu — BİREBİR

```
PATCH [0x106d4d51] = 0x49c181da @#128,055,271 (Δ=+1)
→ keylog #128,056,235: EBX=ESI=0x10615fe1 (tohum — öngörü BİREBİR)
→ yol #128,056,238-267 doğal ile ÖZDEŞ (tohum-değerinden bağımsız)
→ jmp ebp @#128,056,267 (0x105f42e9) → iniş 0x4b5e8d5a
→ FETCH-UNMAPPED 0x4b5e8d5a @#128,056,268 — öngörüyle ADRES+TALİMAT-NO BİREBİR
```

### 1d. Kuyruk haritası + eleme cetveli

Yürüyüş kuyruğunun 14 slot okuma-dispatch zaman çizelgesi çözüldü; **son içerik dispatch'i
#128,066,614 → 0x106b6767 (V402 tabanı-handler); sonrasında YALNIZ [0x10615b6b] (bayt) +
[0x10615b67] (dword)** — V402 teoreminin incelediki iki slot tam da bunlar. Bütün eleme
cecveli `v404_catlak_elemesi.json`'da. **HÜKÜM:** çatlak YALNIZ kuyruk slot-zinciri
[0x10615b52-0x10615b82] içinde çoklu-bayt değişiklik olarak yaşayabilir (tek-slot teoremi
V402'de; çoklu-slot tasarım evreni E-tabloları özel-CRC olduğundan ifade edilemez — V401
dürüst sınırı); **tohum kanalı (tohum-girdi + digest + akümülatör) öngörü-doğrulamayla
ELENDİ**; tam bayt-atıf orijinal dosya gerektirir.

---

## GÖREV 2 (V404-2) — fn1 HARİTASI: KODDA KDF + NULL-GEZİNTİ DÜZELTMESİ

### 2a. fn1 gövdesi (disasm, 52 gerçek EIP)

```
0x106c4817: push ebp; mov ebp,esp; lea esp,[esp-0x104]   ; 260-bayt çerçeve = isim tamponu
0x106c482d: mov edi,eax                                   ; EDI = arg (şifreli isim-blob)
0x106c4831: lea eax,[ebp-0x104]                           ; EAX = tampon
0x106c483e: sub edi,eax                                   ; (gizli adresleme: [edi+esi]=[arg+i])
0x106c4840: mov eax, 0x37a93a62                           ; ★ İSİM-KDF SEED'İ KODDA
0x106c4847: mov cl,dl; 0x106c4849: rol eax,cl             ; rol32(SEED, i%32)
0x106c4858: add al,dl                                     ; + i
0x106c485d: xor al, byte ptr [edi+esi]                    ; ⊕ enc[i]  → dec[i]
0x105e8284: mov [esi],al                                  ; çözülen baytı yaz
0x105ee9c4: cmp edx, 0x104                                ; 260 bayta kadar döngü
0x1073a1eb: mov eax, dword ptr [0x105cd08c]               ; IAT: KERNEL32!LoadLibraryA
0x1078756a: call eax                                      ; LoadLibraryA(çözülen isim)
0x10764a39: mov esp,ebp; pop ebp; ret
```
**Y66 formülü koddan birebir doğrulandı.** fn1'in 4 senaryosunun arg-tampon dökümü
(NAMELOG-hex): s0 yazdırılamaz (şifreli); senaryo 0/1/3 (kaynak: null-sayfa/iş-listesi/
eşlenmiş-hata-sayfası = çoğunlukla sıfır) ortak KDF keystream kuyruğu paylaşıyor; senaryo
2 (kaynak: akış bölgesi) tamamen farklı — **kaynak-bağımlı şifre çözüm kanıtlandı**.

### 2b. "6.175-EIP" düzeltmesi — null-sayfa artefaktı

EIP kümesi kümelendirmesi: **6.121/6.175 (%99,2) sayfa 0x0-0x2'de** — giriş **0x0**'dan,
2-bayt adımlarla (6.118 adım ×2) 0x2ffe'ye: null sayfa (v367'de TEB olarak eşlenmiş) **sıfır
baytlarını `add [eax],al` olarak lineer yürütme**. Neden: fn1'in RET'i el-sıkışma anlık
görüntüsündeki [ESP]=0'a döndü. Gerçek fn1 kodu: 26 EIP gövde + 26 EIP yardımcılar
(0x105e8284/0x105ee9bc/0x1073a1d6/0x10764a39/0x1078756a/0x106f9c73). **V403'ün '200× büyük
bağlam' okuması yanlıştı** — fn1 küçük, temiz bir şifre-çözücüdür.

### 2c. fn2 — gerçek büyük yürüyüş + bağlam-kaydı

fn2 (0x106e4c96: `push 0x6cce46ee; call 0x105590ba; …`) senaryoları **4.342 / 9.565 tekil
EIP — %99,9 retard1 içinde**, 0x1055xxxx **isim-tablosu bölgesinde** yayılıyor (null-artefaktı
YOK — gerçek VM yürüyüşü) + imaja el-sıkışma bağlam-kaydı yazar (δ 0xf36f0eea, hash2
0x28381adf, user32.dll 0x1058d892, yığın-işaretçisi, 0x46×2, self-ptr — 12 dword, 2 dalga).
**fn1+fn2 birlikte = tembel-isim fazının ilk doğal gövdesi** (fn2 tabloyu yürür/hazırlar,
fn1 modül adını çözüp yükler).

### 2d. Üçlü-çözücü mimarisi (aile bulgusu)

`mov eax, SEED` sabiti her dosyada **3 yerde**: MOB 0x106c4840 (fn1) / 0x107180d9 /
0x10b7fe35 (birebir çözücü kopyası — prologue+KDF özdeş); SING 0x1058ed7e (isim-tablosu
bölgesinde!) / 0x10b459c4 / 0x10b920ea. V393'ün "1.346 kopyalı VIP decoder" bulgusuyla
tutarlı — **üçlü-çözücü mimarisi aile-paylaşımlı**.

---

## GÖREV 3 (V404-3) — SING İŞ-LİSTESİ DÖKÜMÜ

v404s: REGPATCH EBX:0x862a063d @#141,307,690 (Δk_sing, v403s'ten) → verdict dispatch →
**el-sıkışma 0x042bb869 @#141,307,707 yakalandı** (MINIHOST sayfası + yeni WLDUMP kanalı):

| Alan | MOB (v404b) | SING (v404s) |
|---|---|---|
| [ESP] | 0x0, 0x1058d892 (user32.dll) | 0x2f78e0, 0x2f76bc (yığın-işaretçileri) |
| EBX | 0x8ab6b572 (temiz beklenen-anahtar) | 0xf4db4971 |
| EDX | hash2 0x28381adf | **δ_sing 0xf3d98eb0** ✓ |
| ESI | 0x10615b63 (verdict w-slot) | 0x1070ec3d (akış konumu) |
| iş-listesi başı | hash2, **fn1**, **fn2**, taban | **ntdll-işaretçisi 0x77c0fbe0**, 0x50000018, 4, 3, yığın-ipleri |
| ortak | 0, **0x800c**, taban 0x10000000, **aynı UTF-16 mesaj** | 0, **0x800c**, taban 0x10000000, **aynı UTF-16 mesaj** |

**HÜKÜM:** aile yapısı doğrulandı (0x800c + imaj-tabanı + mesaj); SING'in iş-listesinde
**fn1/fn2 eşdeğeri YOK** — yakalanan an fail-path durumu (ntdl-işaretçisi + mesaj); MOB'un
29.764-talimatlık OK-yolu devam-fonksiyonlarını doldurur, SING'de OK-yol hiç yürümedi →
iş-listesi fail-verisiyle kaldı. SING verdict-geçişi **doğrudan** host-VIP'ye atlıyor.

---

## GÖREV 4 (V404-4) — ORİJİNAL-DOSYA YOLLARI

| Dosya | Kaynak | Erişim |
|---|---|---|
| MOB | unknowncheats.me/downloads.php?do=file&id=40993 ("mobware-metin2.dll") | kayıt gerekli, CF-kapılı |
| MOB | elitepvpers.com konu 5149223 "[RELEASE] Mobware Multihack - GF" (106+ sayfa) | kayıt gerekli, CF-kapılı |
| MOB | metin2hub.com konu 3096 "MOBWARE UPDATED - ONLY GAMEFORGE" | CF-kapılı |
| MOB | 4metin.ro/arhiva/mobware-multihack-t804.html (arşiv aynası; 2024-05-08) | anti-DDoS kapılı |
| SING | elitepvpers.com konu 5248669 "[FREE][RELEASE][RODNIA] Singularity Multihack" | kayıt gerekli, CF-kapılı |

Web araması + agent-browser denemesi: tümü Cloudflare/anti-bot + kayıt kapılı — headless
tarayıcı tespit edildi; **otomatik erişim bu kumboxtan engelli**. Δk'in tam bayt-atfı
insan oturumuyla indirilecek orijinal kopyaya bağlı (dürüst sınır).

---

## KULLANICI SORULARI

**1) "retard1'ler — şifreli isimleri çözdün mü?"** EVET (V376-V393'ten beri; bu tur
yeniden doğrulandı): `dec[i] = ((rol32(SEED,i%32)&0xFF)+i) ^ enc[i]`; MOB SEED=0x37a93a62 →
**521 isim** (21 modül; 354 uzun + 3 kısa gerçek + 164 gürültü — gürültü 4 mekanik kanıtla
kapalı, ikinci tablo/SEED yok); SING SEED=0x343c3dc2 → **444 isim**. Bu tur: MOB 8/8 isim
birebir yeniden üretildi; SING taraması 104 aday çıkardı. **YENİ:** KDF'nin kendisi fn1
gövdesinde bulundu — statik çözüm, kodun çalışma-zamanı uygulamasıyla birebir.

**2) "Unicorn'a koşuya gerek var mı?"** Koşular zaten Unicorn'da (v373_diff.py); V404'ün üç
canlı testi de Unicorn'la birebir doğrulandı (v404a öngörü-koşusu bunun en kesin örneği).
Kalan iki sınır (host kodu 0x042bb869'da, orijinal dosya baytları) **hiçbir emülatörle
kapatılamaz** — DLL dışındalar. Daha tam Windows ortamı (Qiling/gerçek sandbox) eklemez:
çevre-hipotezi dört fark-koşusuyla ölü; host EXE arşivlerde yok. **Unicorn gerektiği yerde
ve yeterince kullanıldı; kalan iş dosya-dışı.**

**3) "MOB'daki formüllerle SING'de yürüdün mü — eksik kaldı mı?"** Yüründü: isim-KDF+SEED
(üçlü-çözücü mimarisi SING'de de 3 site), boru alfabesi (SING ⊂ MOB), 2.106 dispatch + 1.283
mutasyon envanteri, keyed-CRC (SBOX/K/sentinel), verdict δ-borusu (tersinir), tohum deseni,
hash2. **Eksik kalan 4 köşe:** (i) k_design_sing hedefinin kanıtı — host kodu gerektirir;
(ii) SING OK-yolu iş-listesi doldurulması — OK-yol bu kopyada hiç yürümedi (v404s fail-path
durumunu yakaladı); (iii) Δk bayt-atfı — orijinal dosya; (iv) SING tembel-isim fazı yapısal
olarak erişilemez (v392c savrulma).

---

## DÜZELTMELER (bu tur)

1. **V403 "6.175-EIP büyük kod yolu"** → %99,2 null-sayfa gezintisi (emülatör artefaktı:
   null sayfa TEB olarak eşli + RET [ESP]=0'a döndü); gerçek fn1 = 52 EIP. **Ders:** senaryo
   EIP kümeleri bölgeye kümelendirilmeden yorumlanmaz (Y222).
2. **V403 "API çağrısı 0"** (iş-listesi fonksiyonları) → fn1 her senaryoda LoadLibraryA
   çağırdı + fn2-eax-edi FreeLibrary; izleyici envanter-sayfalarını izliyordu, argümanları
   değil (Y223).
3. **V403 "hesap-yalnız kod"** → fn1 = tembel-isim yükleyicisi (şifre çöz + LoadLibraryA);
   fn2 = bağlam-kaydı + isim-tablosu yürüyüşü — OK-yol payload'ının ilk doğal gövdeleri.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V403 | V404 |
|---|---|---|
| Δk giriş noktası | "tohum-girdi zinciri ya da akış bölgesi" | **tohum kanalı ELENDİ (öngörü-birebir); akümülatör borusu + ilk-adım cebiri tam çözüldü; çatlak kuyruk slot-zincirine hapsoldu** |
| iş-listesi işaretçileri | "6.175-EIP yürüdüler, hesap-yalnız" | **fn1 = KDF'li isim yükleyicisi (SEED kodda!); fn2 = bağlam-kaydı + isim-tablosu yürüyüşü; null-artefakt düzeltildi** |
| iş-listesi yapısı | "[EDI+0..20] biliniyor" | **tam kasa dökümü + UTF-16 'File corrupted!' mesajı gömülü** |
| SING iş-listesi | "bilinmiyordu" | **yakalandı: aile-paylaşımlı (0x800c/tabana/mesaj); fn1/fn2 yok — fail-path durumu** |
| orijinal dosya | "yollar araştırılmadı" | **kaynaklar belgelendi (5 kaynak); hepsi kayıt/CF-kapılı — insan oturumu gerekli** |

**Anlayış payı:** MOB **~%99,99+** (tohum kanalı elendi; tembel-isim mekanizması koddan
çözüldü; kalan: çoklu-slot tasarım evreni — orijinal dosya) · SING **~%98+** (iş-listesi
yakalandı; üçlü-çözücü ailesi doğrulandı; kalan: k_design hedef kanıtı + OK-yol doldurma —
host kodu).

---

## TESLİMATLAR

- `DURUM_RAPORU_V404.md` (bu dosya) · `v404_kritik_bulgular.json`
- Betikler: v404_1_akumulator_soy · 1b_yuruyus_sinirlari · 1c_tohum_ongoru ·
  1d_kuyruk_haritasi · 2_fn2_yapi · 3_sonuc_analiz · 4_fn1_eip_analiz; koşular:
  v404_kosu_a/b/s.sh; emülatöre yeni kanallar: **V404_WLDUMP** (el-sıkışma anında iş-listesi
  dökümü) + **V404_EIPDUMP** (senaryo EIP kümeleri) + NAMELOG-hex (arg-tampon ham baytları)
- Koşu çıktıları: v404a (crash öngörü-birebir; keylog/regring/ring) · v404b (NAMELOG 6 isim
  çağrısı + 8 senaryo EIP kümesi + MOB WLDUMP) · v404s (SING el-sıkışma + WLDUMP) —
  work/v378, work/v379, work/v380
- `Yontemler.md` → **Y221-Y225** · `TotalGuided.md` → V404 bölümü

---

## SIRADAKİ ADIMLAR (V405 ÖNERİSİ)

1. **fn2'nin isim-tablosu yürüyüşünün çözümü:** 4.342/9.565 EIP'lik gerçek VM yürüyüşü ne
   yapıyor? (isim-tablosu doğrulama? sıralama? özet?) — EIP kümesi + yazma halkasından
   algoritma türetimi.
2. **SING üçlü-çözücülerinin haritası:** 0x1058ed7e (isim-bölgesindeki site!) çözücü
   gövdesinin disasm'i — SING fn1-eşdeğerinin argüman sözleşmesi; MOB fn1 ile yapısal
   karşılaştırma.
3. **Orijinal dosya temini:** belgelenen 5 kaynaktan insan oturumuyla indirme → Δk'in TAM
   bayt-atfı (çatlak-yerelleştirmenin kapanışı).
4. **MOB fn1'i gerçek kaynakla çağırma:** fn1'i isim-envanteri adresleriyle çağıran senaryo
   süpürmesi (EAX = 521 şifreli-isim adresi) → gerçek LoadLibraryA isimleri (tembel-isim
   fazının canlı doğrulaması).

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
