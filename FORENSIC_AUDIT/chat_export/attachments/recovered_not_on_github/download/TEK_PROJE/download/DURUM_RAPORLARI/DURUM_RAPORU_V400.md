# DURUM RAPORU V400 — KEYED-CRC MASALI ÇÖKTÜ (HEPSİ DÜZ CRC32) + SING ÖZET-PARALELİ + ÖZET→KAPI DEĞER-AKIŞI + MESAJ TABLOSU ÇÖZÜLDÜ

**Tarih:** 4 Aralık 2026 · **Önceki:** V399 (statik şifre envanteri + özet-süpürmesi + rezerv coğrafyası düzeltmesi + VMP394 çiftlik sınıflaması)
**Hedef (kullanıcı talimatı):** (1) SING'de özet-paraleli var mı (sayfa-harita koşusu; 0x10aa
denetimleriyle ilişki); (2) MOB özet durumunun (ecx zinciri) kapı kararına değer-düzeyinde
akışı; (3) mesaj seçicisi — fail-yolu ID=4'ü seçti, diğer 5'in koşulları; (4) mesaj-tablosu
yapısının işaretleyicilerden geriye statik çözümlemesi.

---

## ÖZET

Dört görev tamamlandı — V400'un başlığı **"anahtarlı-CRC" masalının çökmesi**: ailenin
bütünlük makinelerinin TAMAMI aslında **ders-kitabı CRC32**. S-kutuları
`S[i] = CRC32_tab[i] ^ K` biçiminde depolanıyor ve makine her adımda `^K` ile AYNI sabiti
geri karıştırıyor — **anahtar kendini iptal ediyor**. Bu, 256/256 giriş ile DÖRT ayrı
makinede kanıtlandı: MOB süpürme (K=0x23824eda), MOB hash2 (K=0x6426319e — Y75'in
"anahtarlı-CRC" yorumu düzeltildi), SING app-check (K=0x71847985 — Y78 düzeltildi), SING
süpürme (K=0x50b04c5c, bu turda çözüldü). Ayrıca statik tarama **227 (SING) + 207 (MOB)
adet CRC^K tablosu** envanterledi: her CRC kullanım-yeri kendi yerel-K'siyle gizlenmiş
tablo kopyası gömüyor; uyku katmanında AYNI K'lı ikizleri var.

**(1) SING ÖZET-PARALELİ KANITLANDI:** SING tam koşusunda da tam özet-süpürme geçişi
var — **1.449 .UzA2 sayfası TAM 4.096'şar kez** (hepsi 1×, her bayt tam bir kez),
**#607.745 → #131.909.877**, okuyucu **0x106ff6a6** (1.449/1.449 sayfanın hem ilk hem
son okuyucusu), **TAM 17 talimat/bayt** (MOB: 16 — mutasyon farkı). Gövde çözüldü:
`movzx esi,[ecx] → xor esi,eax → S[esi*4+0x10563f3c] → shr eax,8 → xor eax,esi;
xor eax,0x50b04c5c; inc ecx` — çıkış **MOB ile özdeş desen**: `jne döngü / pop / not
eax / mov [edi],eax / VIP xor ebx` (durum EAX, imleç ECX — MOB'ta roller ters). **V397-2'nin
"0x10aa erken dizisi = İLK DENETİM (ayrı tarama)" hükmü DÜZELTİLDİ:** #71.96M yürüyüşü
ana süpürmenin 0x10aa1000 sayfasına **segment-sırası ziyareti**ymiş (ilk_eip=0x106ff6a6);
geç 25.436 okuma = süpürme-sonrası tablo denetimleri (son_eip=0x10be7edf; komşu sayfalar
0x10568469 @#133,8M). **.UzA0 ikiz-uyku katmanı kayıt-düzeyinde kapandı:** 141,3M talimatın
tamamında yalnız 3 okuma (#48.031 @0x101deec0 + fail-sonrası 2) — V377'nin app-check hash
bölgesi doğal akışta HİÇ okunmuyor. SING de **ID=4 ("File corrupted") ile düşüyor**
(NtRaiseHardError #141.307.785) — aile fail-yolu özdeş; SING crash'i #141.315.897 =
MOB v397t crash'iyle AYNI talimat sayısı.

**(2) ÖZET→KAPI DEĞER-AKIŞI UÇTAN-UCA:** MOB süpürme çıkışı statik çözüldü
(`0x106141d9 jne / pop / not ecx / mov [ebp],ecx / VIP xor ebx`), EIPS kuyruğundan
**49/49 durum geçişi dosya baytlarıyla BİREBİR** doğrulandı: makine =
`s' = (s>>8) ^ CRC32_tab[(b^s)&0xFF]`, **segment-başı init=0**, çıkışta `not` (finalizer).
Son segment [0x106c42cc-0x106c42fe] (51 B) CRC'si = **0x4a7237e9** → hücre **0x2f7b58**
@#120.489.889 — mağaza kaydıyla TAM EŞLEŞTİ. Segment değerleri aynı hücreye üzerine-yazılıyor
(pencerede 2 mağaza: 0x341b2028 + final). **Verdict zinciri çalışma-zamanında yakalandı:**
`[0x10615b63]=0xe4af1223 (statik w) ^ EBX(0xf3faa6e0 = zehir) = 0x1755b4c3 → −0x4b994f98
→ rol1 → not → 0x688735a8 → cmp 0x5c454bb9 → EŞİT DEĞİL → FAIL`. Zehir doğumu #128.066.654
(V377 ile birebir); tasarım-k 0x79d9bb98 koşuda HİÇ görünmüyor. Özet değeri EBX'e HAM
girmiyor (keylog'da 0 kayıt) — karışım dolaylı (VM çözme-zinciri). **MOB imaj bölgesine
tam koşuda 0 sayfa yazma** → süpürme girdisi statik dosyanın kendisi; kapsam-delikleri
bulundu (0x105CD000/IAT sayfası 3.937/4.096 — 159 bayt hariç: packer'in
değişken-alan-hariç listesi).

**(3) MESAJ SEÇİCİLERİ:** tüketim protokolü çözüldü — **işaretleyici İLK okunur**
(#123.235.734 @0x10ba4c69; V399'un "#123.269.222 ilk okuma"si aslında ilk BİRİM
okumasıymış), sonra birimler; **birim-başa TAM 33.488 talimat** (damla-tasarımı,
#123.24M→#127.46M); imleç EIP'leri 0x105e51dc/0x105c0ed0 (fetch+ayna çifti). Blok VA'sı
**ön-hesaplı** (tarama YOK — işaretleyiciye doğrudan atlanıyor; VA şifreli VM akışında).
**Sayfa-düzeyi dormant kanıtı:** yalnız file-corrupted sayfası 4.350 okuma (4.096 süpürme
+ 254 tüketim); diğer 5 mesaj sayfası TAM 4.096 — süpürüldü ama HİÇ tüketilmedi. Seçici
sabitleri statik olarak YOK (u32 işaretçi araması 0 hit) — seçim tamamen sanallaştırılmış;
ID 3/11/17/22'nin tetikleri (debugger/VM/import/init) bu kopyanın doğal koşusunda
tetiklenemez — dürüst sınır olarak raporlandı.

**(4) MESAJ-TABLOSU YAPISI:** giriş biçimi **[u16 etiket][ct blok]** — satır-içi, işaretçi
tablosu YOK, uzunluk alanı YOK, yerleşim rastgele. **Etiket formülü çözüldü:**
`u16 @blok_VA−2 = ((SEED & 0xFFFF) ^ 0x42) | ID` — 12/12 blokta doğrulandı (SING taban
0x3d80 = 0x343c3dc2&0xFFFF^0x42 · MOB 0x3a20 = 0x37a93a62&0xFFFF^0x42). ID uzayı 32
slot → **5 dolu sınıf** {3, 4, 11, 17, 22}; ID-22 ÇİFT blok (procedure+ordinal) ve VA
sıraları iki görüntüde TERS → sıra semantik yok → iki ayrı tüketim yeri. Uzunluklar
SING↔MOB 6/6 birebir. Yöntem kataloğu **Y201-Y204** eklendi.

---

## GÖREV 1 (V400-1) — SING ÖZET-PARALELİ: TAM KANIT

### 1a. Koşu (v400a) ve kanallar

SING tam koşusu 141.315.897 talimat (795 sn): sayfa-harita (1.785 sayfa) + ring1 .UzA0
filtreli + ring2 soğuk-bant [0x10960000,0x109a0000) eip'li (262.144 kayıt — 64/64 sayfa
tam-1×, halka tam doldu). Olay: **NtRaiseHardError(0x50000018) @#141.307.785 "File
corrupted!"** — SING de ID=4 fail-yoluyla sonlanıyor; crash #141.315.897 (v396a'nın
#141.315.896'sıyla ±1; MOB v397t ile AYNI).

### 1b. Süpürme coğrafyası ve kimliği

| Ölçüm | SING (v400a) | MOB (v399b) |
|---|---|---|
| tam-4096 sayfa | **1.449** (hepsi .UzA2, hepsi 1×) | 1.432 (hepsi .retard1) |
| zaman | #607.745 → #131.909.877 | #583.264 → #120.393.361 |
| okuyucu EIP | **0x106ff6a6** (1.449/1.449 ilk VE son) | 0x10721d6d (1.618 sayfa) |
| talimat/bayt | **17** (ring2: 30+ ardışık tam 17) | 16 |
| kapsam | PE-başlık 672 B + .UzA2 + .reloc (1.624+469) + .rsrc | PE-başlık 632 B + .retard1 + .reloc 1.484 + .rsrc 233 |
| durum/imleç yazmacı | EAX / ECX | ECX / EAX |

### 1c. Süpürme makinesi gövdesi (statik çözümleme)

```
0x106ff6a6: movzx esi, byte [ecx]            ← imleç baytı (ECX)
0x106ff6b2: xor   esi, eax                   ← durum ile karıştır (EAX)
0x10b4404f: and   esi, 0xff
0x10b44055: mov   esi, [esi*4 + 0x10563f3c]  ← S-KUTUSU (256 dword)
0x10b4405c: shr   eax, 8
0x10bc9420: xor   eax, esi                   ← durum güncelle
0x10bc9423: xor   eax, 0x50b04c5c            ← ^K (S-kutusuyla İPTAL OLUR)
0x10bc9422: inc   ecx                        ← imleç ilerler
0x10b79f38: jne   0x106ff6a6                 ← döngü (edx sayacı)
0x10b79f45: not   eax                        ← FİNALİZER
0x10b79f4d: mov   [edi], eax                 ← hücre-saklama
0x10b79f53: mov   ecx,[esi]; xor ecx,ebx     ← VIP çözme (yuvarlanan anahtar)
```

**S-kutusu 0x10563f3c = CRC32_tab ^ 0x50b04c5c (256/256)** — komuttaki ^K ile iptal →
**düz CRC32**. Çıkış deseni MOB ile özdeş (not + hücre + VIP-xor-ebx).

### 1d. .UzA0 ikiz-uyku ve 0x10aa düzeltmesi

- **.UzA0 tam koşuda 3 okuma:** #48.031 @0x101deec0 (4B) + #141.309.328/#141.309.410
  @0x101db8b4 (4B, fail-sonrası temizlik). 141,3M talimatta uyku katmanına tek anlamlı
  dokunuş YOK — ikiz-katman mimarisinin kayıt-düzeyi kanıtı. V377'nin app-check'i
  (hash bölgesi .UzA0 0x1035f07a-0x1036c590) YAPAY ÇAĞRIYDI; doğal akışta bu bölge hiç
  okunmuyor — 2. katman check'i 1. katman (süpürme) geçilmeden çalışmıyor.
- **0x10aa1000:** ilk okuma #71.960.858 by **0x106ff6a6 (SÜPÜRME)** — V397-2'nin "ilk
  denetim" yürüyüşü ana süpürmenin segment-sırası ziyaretiymiş. Geç 25.436 okuma:
  son_eip 0x10be7edf @#141.048.323; komşu 0x10aa4000/0x10aa5000 sayfaları 0x10568469
  tarafından #133,78M'de okunuyor (kontrol-kümesi yeniden-türetimleri — 0x10aa bölgesi
  4+ CRC^K tablosu barındırıyor: 0x10aa2098/0x10aa4a50/0x10aa4f50/0x10aa8f30).

---

## GÖREV 2 (V400-2) — ÖZET→KAPI DEĞER-AKIŞI: MAKİNE BİREBİR DOĞRULANDI

### 2a. "Anahtarlı-CRC" masalının çökmesi (V400 başlık bulgusu)

| Makine | S-kutusu | K | 256/256 kanıt | Sonuç |
|---|---|---|---|---|
| MOB süpürme | 0x1075d7e0 | 0x23824eda | ✓ | **düz CRC32** |
| MOB hash2 (Y75) | 0x10572628 | 0x6426319e | ✓ | **düz CRC32** (yorum düzeltildi) |
| SING app-check (Y78) | 0x1048c704 | 0x71847985 | ✓ | **düz CRC32** (yorum düzeltildi) |
| SING süpürme | 0x10563f3c | 0x50b04c5c | ✓ | **düz CRC32** |

`S[i] = CRC32_tab[i] ^ K` depolanır; makine `^K` ile geri karıştırır → anahtar İPTAL.
Aile bütünlüğü = **poly 0xEDB88320, init=0 (segment-başı), ~final**. Ayrıca statik tarama
(4-bayt hizalı, K=win[0]^TAB[0] testi): **SING 227 · MOB 207 tablo** — her kullanım-yeri
kendi K'siyle gizlenmiş kopya gömer; uyku katmanında AYNI K'lı ikizler (ör. MOB süpürme
S-kutusunun .retard0 ikizi 0x10306900, K=0x23824eda; SING app-check'in canlı ikizi
.UzA2 0x1054fde8, K=0x71847985).

### 2b. MOB makinesi: 49/49 birebir + son saklama

EIPS kuyruğu (0x105813c2 kayıtları, #120.33M-#120.49M): son segmentin 50 geçişi dosya
baytlarıyla **BİREBİR** (init=0 gözlenen; `s'=(s>>8)^TAB[(b^s)&0xFF]`). Son segment
[0x106c42cc-0x106c42fe] (51 B) → zincir finali **0xb58dc816** → `not` →
**0x4a7237e9** → `mov [ebp],ecx` **@hücre 0x2f7b58, #120.489.889** — yaz-pencere
kaydıyla TAM EŞLEŞME. Segment mağazaları hücreyi üzerine-yazar (pencerede 2: 0x341b2028
@#120.449.590 + final). Süpürme çıkış gövdesi statik: `jne döngü / pop esi / not ecx /
mov [ebp],ecx / mov edx,[edi]; add edi,4; xor edx,ebx (VIP)`.

### 2c. Verdict zinciri — çalışma-zamanı değer tablosu

| # | talimat | değer |
|---|---|---|
| 128.096.440 | `mov ecx,[esi]` (esi=0x10615b63) | w = **0xe4af1223** (statik) |
| — | `xor ecx,ebx` | 0xe4af1223 ^ **0xf3faa6e0** (zehir-k) = **0x1755b4c3** ✓ |
| 128.096.444 | `sub ecx,0x4b994f98` (giriş) | 0x1755b4c3 |
| 128.096.450 | `rol ecx,1` sonrası, `not` öncesi | 0x9778ca57 |
| — | `not ecx` → `cmp ecx,0x5c454bb9` | 0x688735a8 ≠ 0x5c454bb9 → **FAIL** |

Zehir 0xf3faa6e0 keylog'da TAM 1 kez: **#128.066.654, yazıcı 0x106abd42** (V377 Y77
birebir). Tasarım-k 0x79d9bb98: 0 kez. Özet değerleri (0x4a7237e9/0x341b2028) EBX'e ham
girmiyor (0 kayıt; 16-bit yarıları da anlamsız) — karışım VM çözme-zinciri üzerinden
dolaylı.

### 2d. Zehir-kaynağı daralması

- **MOB imaj bölgesine 0 sayfa yazma** (tam koşu) → süpürme girdisi = statik dosya;
  zehir çalışma-zamanı değişikliğinden değil.
- **Kapsam-delikleri:** süpürme kapsamında hariç baytlar — 0x105CC000: 4.088/4.096
  (8 B hariç), **0x105CD000 (IAT sayfası): 3.937/4.096 (159 B hariç)** — packer'in
  değişken-alan-hariç listesi; IAT bölgesi kısmen CRC-dışı.
- Kalan açık: tam segment tablosu + segment-CRC→EBX karışım cebiri (V401).

---

## GÖREV 3 (V400-3) — MESAJ SEÇİCİLERİ: PROTOKOL + DORMANT KANIT

### 3a. Tüketim protokolü (ring2 arkeolojisi + gövde çözümlemesi)

```
#123.235.734  işaretleyici u16 @0x10ba4c69 okunur (0x105e51dc)   ← İLK okuma
#123.236.813  ikincil okuma (0x105c0ed0)                        ← çift-okuma deseni
#123.269.222  birim-0 @0x10ba4c6b (0x105e51dc)                  ← V399'un 'ilk okuma'sı
   ...         birim-başa TAM 33.488 talimat, +2 bayt adım ...
#127.455.222  birim-125 (son) — toplam 127+127 okuma
```

İmleç gövdeleri (fetch+ayna ilkel ikizi, tam konum-mutasyonlu):
`0x105e51dc: mov cx,[eax]; lea esi,[esi+2]; mov [esi],cx` ·
`0x105c0ed0: mov eax,[esi]; mov cx,[eax]; add esi,2; mov [esi],cx`.
**Tarama YOK:** işaretleyiciye doğrudan atlanıyor — blok VA'sı ön-hesaplı (şifreli VM
akışında gömülü); işaretleyici okuma doğrulama amaçlı.

### 3b. Dormant kanıt (sayfa-harita)

| Mesaj | Sayfa | Okuma | Yorum |
|---|---|---|---|
| file-corrupted | 0x10ba4000 | **4.350** | 4.096 süpürme + **254 tüketim** |
| debugger | 0x1075e000 | 4.096 | yalnız süpürme — HİÇ tüketilmedi |
| procedure | 0x10768000 | 4.096 | dormant |
| ordinal | 0x105ac000 | 4.096 | dormant |
| init | 0x1056d000 | 4.096 | dormant |
| vm | 0x10b7b000 | 4.096 | dormant |

### 3c. Seçici koşulları — dürüst sınır

Seçici kimlik-sabitleri statik olarak YOK (12 blok VA'sının u32 işaretçi araması 0 hit);
seçim kodu tamamen sanallaştırılmış. Fail-yolu ID=4'ü **kontrol-kümesi sonrası** seçti
(#123.215-222.588 → işaretleyici +16K talimat). SING de ID=4 ile düşüyor. ID 3/11/17/22
(debugger/VM/import/init hataları) bu kopyanın doğal koşusunda tetiklenemez —
emülatörde debugger yok, VM yok, import çözümü emülatörün kanca sistemiyle yapılıyor.

---

## GÖREV 4 (V400-4) — MESAJ-TABLOSU YAPISI: TAM ÇÖZÜM

### 4a. Etiket formülü (12/12 doğrulama)

`u16 @blok_VA−2 (bayt-hizalı) = ((SEED & 0xFFFF) ^ 0x42) | ID`
- SING: (0x343c3dc2 & 0xFFFF) ^ 0x42 = **0x3d80** · MOB: (0x37a93a62 & 0xFFFF) ^ 0x42 = **0x3a20**
- Tek-parite bloklarda etiket iki u16'ın yeniden-birleştirilmesiyle çıkar (V399'un
  "taban|ID işaretleyicisi" gözlemi formüle yükseltildi; Δtaban=0x360 = iki SEED'in
  alt-16 farkı ^ 0x42'nin doğal sonucu).

### 4b. Envanter ve yapı

- **Tam tarama** (taban|ID × ID 0..31 × iki parite + ≥6 birim geçerli blok): SING 6 ·
  MOB 6 giriş — bilinenlerin ötesinde YENİ blok YOK. ID uzayı: 32 slot, **5 dolu sınıf**
  {3, 4, 11, 17, 22} — 27 boş (gizli mesaj yok).
- **ID-22 çift blok:** procedure (80 birim) + ordinal (66 birim) aynı etiketi taşıyor;
  VA sıraları iki görüntüde TERS (SING proc 0x105ef582 < ord 0x10621772 · MOB ord
  0x105ac74e < proc 0x10768e00) → sıra semantiği yok → iki ayrı tüketim yeri olmalı.
- **İşaretçi tablosu YOK:** 12 blok VA'sı (VA/RVA/VA−2/VA+1) iki dosyanın tamamında 0 hit.
- **Uzunluk alanı YOK**; uzunluklar SING↔MOB 6/6 birebir (125/104/79/65/22/58) — paketleme
  yapılandırması aile-ödeş.

### 4c. CRC^K tablo envanteri (tablo-coğrafyası)

SING 227 · MOB 207 adet [S[i]=TAB[i]^K] tablosu statik bulundu (uyku+canlı tüm bölümler).
Tablolar kullanım-yeri başına gömülü; ikizler aynı K'lı. Bu envanter, gelecek turlarda
"hangi bütünlük denetimi nerede" sorusunu tek sorguya indirger.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V399 | V400 |
|---|---|---|
| bütünlük makinesi | "zincirli S-box özeti (anahtarlı)" | **DÜZ CRC32 — anahtar kozmetik (4 makine 256/256); segment-başı init=0, ~final; 49/49 runtime doğrulama** |
| SING özet-paraleli | hipotez (sayfa sayaçları işaret ediyordu) | **KANITLANDI: 1.449 sayfa × 4.096; okuyucu 0x106ff6a6; 17 talimat/bayt; gövde+çıkış MOB-özdeş** |
| 0x10aa erken dizisi | "İLK DENETİM (ayrı tarama)" | **DÜZELTİLDİ: ana süpürmenin segment-sırası ziyareti; geç okumalar = tablo denetimleri** |
| özet→kapı | "kapı = çözülen akışın kendisi" (Y195) | **değer-düzeyi: 0x4a7237e9 @0x2f7b58; verdict w^k→sub→rol→not→cmp tam değer tablosu; zehir doğumu birebir** |
| mesaj tablosu | "taban\|ID işaretleyicisi" | **formül: ((SEED&0xFFFF)^0x42)\|ID; 32 slot / 5 sınıf / 27 boş; işaretçi tablosu YOK; ID-22 çift blok** |
| mesaj tüketimi | "imleç ilk #123.269.222" | **işaretleyici-ilk #123.235.734; 33.488 talimat/birim damla; 5 dormant sayfa kanıtı** |
| CRC tablo envanteri | (yok) | **227+207 tablo + ikiz K eşleşmeleri** |
| .UzA0 uyku | sayfa-sayaç düzeyi | **kayıt-düzeyi: 3 okuma / 141,3M talimat** |

**Anlayış payı:** MOB ~%99,97 · SING ~%95 (süpürme paraleli + makine + ikiz-uyku kapandı;
SING'in kendi verdict/karışım zinciri henüz MOB kadar derin ölçülmedi).

---

## TESLİMATLAR

- `DURUM_RAPORU_V400.md` (bu dosya) · `v400_kritik_bulgular.json`
- Betikler: `v400_0_sing_hazirlik.py` · `v400_0b_mob_supurme_zaman.py` ·
  `v400_4_tablo_a.py` · `v400_4_tablo_b.py` · `v400_3a_imlec_kimlik.py` ·
  `v400_3b_imlec_govde.py` · `v400_1_sbox_tarama.py` · `v400_2_sim.py` ·
  `v400_2_analiz.py` · `v400_2b_analiz.py` · `v400_2c_segment.py` ·
  `v400_1_analiz.py` · koşu betikleri `v400_kosu_a.sh` · `v400_kosu_b.sh`
- Çıktılar: `work/v379/` → v400a (sayfa-harita 1.785 sayfa · ring2 262.144 kayıt ·
  ring1 .UzA0 3 kayıt); `work/v378/` → v400b (EIPS 37.664 · keylog 185.488 ·
  yaz-pencere 6.535 · heap 11); `work/v380/` → `v400_4a_isaret.json` ·
  `v400_4b_tablo.json` · `v400_imlec_yorunge.json` · `v400_segment_tablosu.json`
- `Yontemler.md` → **Y201-Y204** eklendi

---

## SIRADAKİ ADIMLAR (V401 ÖNERİSİ)

1. **Tam segment tablosu:** tam-koşu .retard1 img-ring'i (≈7M kayıt) → kesin segment
   listesi + kapsam-deliği haritası (0x105CD000'daki 159 hariç-bayt dahil) — süpürmenin
   iş listesi VM akışından bağımsız olarak yeniden-kurulur.
2. **Karışım cebiri:** her segmentin düz CRC32'si ↔ E-tablosu girişleri (Y70'un "512 E
   girişinin hiçbiri segment finaliyle eşleşmiyor" bulgusu düz-CRC32 ile yeniden-test) →
   Δk=0x8a231d78'nin hangi segment'ten doğduğu — "kaynağın kaynağı"nın son halkası.
3. **İçerik-farkı testi:** UNPACKED .retard1 ↔ tasarım görüntüsü farkları (IAT/hariç-alan
   hipotezi); süpürme-öncesi bayt yamasıyla verdict-geçiş deneyi.
4. **SING runtime doğrulaması:** EIPS'li SING koşusu — MOB'un 49/49 izdüşümü (init=0,
   segment yapısı, SING'in kendi zehir/verdict zinciri).
