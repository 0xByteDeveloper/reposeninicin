# DURUM RAPORU V402 — SLOT-YÜRÜYÜŞÜ TRANSFER CEBİRİ TAM ÇÖZÜLDÜ · TEK-SLOT YAMA TEOREMİ (YOK) · SING VERDICT DESENİ: cmp-DIŞI · OK-YOLU TAM HARİTA

**Tarih:** 5 Aralık 2026 · **Önceki:** V401 (kesin segment tablosu + karışım cebiri + zehir doğum
formülü + içerik-yaması yapısal sınırı)
**Hedef (kullanıcı talimatı):** (1) slot-yürüyüşü 9 adımının tam transfer cebiri — anahtar+imleç
ikilisini birlikte koruyan tek-slot yaması var mı?; (2) ön-çözme zinciri [0x10615faf→] tam
çözümleme — tasarım-taban türetimi; (3) SING verdict deseni (cmp-dışı tarama) + zehir-k_sing;
(4) REGPATCH OK-yolu izleme — host el-sıkışma tavanının haritası.

---

## ÖZET

Dört koşu (v402a/b/c/d — toplam ~44 dk saf x86) + üç statik analiz dalgası. Turun dört başlığı:

**(A) TRANSFER CEBİRİ TAM ÇÖZÜLDÜ — ANAHTAR = İMLEÇ (Görev 1 — kapandı, teoremle):**
Yürüyüş-handler'ın tam yapısı çözüldü: **her dword adımında EBP = 0x106b6767 (handler girişi —
SABİT)** → dispatch hedefi = **0x106b6767 + e** (içerik-adresli dispatch!). Son iterasyonun 64
EBX-xor'unun tam tablosu çıkarıldı (32 `xor ebx,eax` + 14 bayt + 11 ecx + 7 edx) ve **43/43
dispatch inişi = EBP + operand birebir doğrulandı** (ring gerçekliği ↔ keylog modeli): **her
anahtar-karıştırma xor'u AYNI operand ile dispatch ediyor** — anahtar ve akış aynı sayılar.
**Tek-slot yaması teoremi — HAYIR, yok** (üç kanal): (i) bayt slotu [0x10615b6b] 256 değerle
numaralandırıldı → tasarım anahtarına ulaşan **0/256**, doğal hedefi koruyan tek değer orijinal;
(ii) dword slotu [0x10615b67] (doğum) — tasarımı zorlayan tek değer v401f'te kanıtlandı: hedef
0x9addc6c7 eşlenmemiş; (iii) doğum denklemi EBX⊕(rol2(slot⊕EBX)+1)=tasarım'nın TÜM çözümleri
**O(1) bit-dilim çözücü** ile (4 durum; 20.000 brute-force çapraz doğrulama, 0 kaçırma): **tek
çözüm EBX_6'=0xdb0b1de0 → hedef 0xb33e0ddf eşlenmemiş** — bayt yamasıyla fiziken ulaşılamaz.
**v402a öngörü-doğrulama:** orta-zincir slotu [0x10615b7e]'ye hesaplanan yama (0x33c6f10e) →
tahmin **"crash 0x111c3f64 @~#128,066,425"** → koşu: **FETCH-UNMAPPED 0x111c3f64 @#128,066,426
— BİREBİR** (operand 0x00600000, EBX/EBP evrimi, iniş adresi ve talimat numarası tam isabet;
doğumdan 228 talimat önce kırıldı).

**(B) ÖN-ÇÖZME ZİNCİRİ TAM TABLO + TASARIM-TABANI HÜKMÜ (Görev 2 — kapandı):** Zincir = **7
iterasyon** [A1 #128,056,717 → doğum #128,066,654]: **341 EBX-xor'u, 94 bayt-xor, 263 akış-dword
okuması**; tüketilen akış **[0x10615b67, 0x10615fce)** (seyrek — 358/1.127 bayt); anahtar evrimi
0xefe87a30 → (7 iterasyon) → 0xf3abe4f8 → doğum → 0xf3faa6e0. **Tasarım-tabanı hükmü:** doğal
akış TÜM dispatch'leri geçerli → akış baytları BU anahtar evrimiyle **öz-tutarlı**; akışta tek
bayt değişikliği dispatch'i kırar (v402a mekanizma kanıtı) → **dosya akış-bölgesinde çatılmış
olamaz**; akışı bozmayan tek serbest noktalar (son-2 okuma) tasarım anahtarına ulaşamıyor →
**Δk=0x8a231d78 zincir-öncesi giriyor** (süpürme-sonu→zincir-başı arası — EIPS'in diğer 34
ateşlemesinin kümeleri dahil) **ya da çevresel** (emülatör bağlamı ≠ gerçek süreç). MOB'ta
.UzA0 bölümü yok; SING'in .UzA0 okumaları yalnız olay-sonrası çürüme fazında — **anahtara
girmiyor**.

**(C) SING VERDICT BULUNDU — cmp-DIŞI, KARAR DISPATCH'İN KENDİSİ (Görev 3 — kapandı):** Yeni
emülatör kanalı **REGRING** (penceredeki TÜM talimatlar 8 yazmaçla — 215.899 kayıt) + akış
v401b ile birebir. SING dispatch çekirdeği çözüldü ve **yazmaçlarla birebir doğrulandı**:
**δ = rol24( (((w ⊕ EBX) + 0x3e3939ae) ⊕ 0x1c005f1f) + 0x69c66569 )** (w=[ESI]); bayt formülü:
**cl = (not(ror6(b ⊕ bl) + 0xec)) ⊕ 0xfa**. **Verdict deseni: karşılaştırma talimatı HİÇ YOK**
(MOB'taki gömülü cmp 0x5c454bb9 bile yok) — fail/OK seçimi tamamen anahtar-bağımlı dispatch.
**zehir-k_sing = 0x8128c1fc** (verdict dispatch'i #141,307,692-706: w=[0x1070ec39]=0x328c1d26,
EBP=0x105229b9, δ=0x0057a4af → fail-başlatıcı 0x10a9ce68). Fail-başlatıcı mekanizması çözüldü:
bayt adımı → **al=6 (ARGÜMAN SAYISI)** → EBP=yığın argüman tablosu → **6-argüman itme döngüsü**
→ NtRaiseHardError(0x50000018,...) — **V401'in "geri-sayım 5..0" okuması düzeltildi** (geri
sayım değil, argüman-itme döngüsü). Uzun faz = 4.117-iterasyon hash (bölge [0x10bee415,+4117)).
**Δk aile testi (v402d):** REGPATCH EBX⊕=Δk_MOB @#141,307,690 → tahmin **"iniş 0xc927b0c2
@~#141,307,707"** → koşu: **FETCH-UNMAPPED 0xc927b0c2 @#141,307,707 — BİREBİR; NtRaiseHardError
hiç tetiklenmedi** → SING dispatch cebiri uçtan-uca kanıtlandı + **Δk_sing ≠ Δk_MOB** (iniş
anlamlı OK-hedefi değil → Δk dosya-özel, aile-paylaşımlı değil).

**(D) OK-YOLU TAM HARİTA — HOST EL-SIKIŞMA TAVANI (Görev 4 — kapandı):** v402c (REGPATCH
Δk @#128,066,700): verdict GEÇTİ → crash **FETCH-UNMAPPED 0x042bb869 @#128,096,464** (host
VIP). OK-yolu (#128,066,700→#128,096,464 = **29.764 talimat**): **TEK dispatch** (verdict
@0x1058d8f7); anahtar dokunulmamış (EBX yalnız REGPATCH + verdict xor'u); **3.303-iterasyon
hash2 CRC** (site 0x105824db, tablo 0x10572628) — bölge **[0x10719ff3, 0x1071a666) = 1.651
bayt sürekli .retard1** → EDX=0x28381adf; **0 API çağrısı, 0 modül-okuması, 0 shim-yazması**.
Verdict dispatch'in tam dizisi: `lea esi,[esi−4]` (w-slot 0x10615b63!) → `mov ecx,[esi]` →
`xor ecx,ebx` → sub 0x4b994f98 → rol 1 → not → **cmp 0x5c454bb9 (gömülü sabit)** → neg → add
0x68d63ccd → not → dec → `xor ebx,ecx; add ebp,ecx; jmp ebp`. **"Hangi API bekleniyor?" cevabı:
HİÇBİRİ** — devir ham VIP sıçraması; beklenen değerler: EBX=0x8ab6b572 (yuvarlanan anahtar),
ESI=0x10615b63 (akış konumu — host tüketir), EDX=hash2, EDI=iş-listesi, [ESP]=0 (dönüşsüz).

---

## GÖREV 1 (V402-1) — SLOT-YÜRÜYÜŞÜNÜN TAM TRANSFER CEBİRİ

### 1a. Yapı (v399b ring + v401e EIPS/keylog/img2 + v402 tabloları)

```
Yürüyüş-handler 0x106b6767 (her iterasyonda yeniden girilir):
  mov edx,[edi]; add edi,4          ← iş-listesi (yığın)
  sub esi,1; movzx ecx,byte [esi]   ← BAYT adımı ([esi-1]) — dispatch YOK
  xor cl,bl; rol1; inc; not; dec; rol1; xor bl,cl
  lea esi,[esi-4]; mov eax,[esi]    ← DWORD adımı ([esi-4])
  xor eax,ebx; rol eax,2; not; dec; not   ← e = rol2(slot ⊕ EBX) + 1
  xor ebx,eax                       ← anahtar karışımı
  add ebp,eax                       ← İMLEÇ — AYNI e!
  jmp/push ebp; ret                 ← dispatch: hedef = EBP + e
```

**Kritik ölçüm:** her dword adımında **EBP = 0x106b6767** (EIPS 7/7 ateşlemede tekil) — EBP
handler girişinin kendi adresi (önceki dispatch'in inişi) → **hedef = 0x106b6767 + e**: dispatch
içerik-adresli; e hem anahtara XOR'lanıyor hem imlece ekleniyor.

### 1b. 43/43 bağlaşım kanıtı

Son iterasyon (#128,064,782→#128,066,659, 1.879 talimat): 64 EBX değişimi (keylog) × 44
dispatch (ring) — her dispatch'in iniş adresi, önceki xor'un (EBP + operand) hesabıyla
**43/43 birebir** (ilk dispatch pencere dışı). Elde edilen handler-zinciri: 0x10567689 →
0x1075a147 → 0x10788a91 → … → 0x10759f58 → **0x106b6767** (yürüyüş-header'a dönüş) →
**0x10bca97f** (doğum-sonrası verdict zinciri).

### 1c. Tek-slot yaması teoremi — KANIT ÜÇLÜSÜ

| Kanal | Deney | Sonuç |
|---|---|---|
| bayt slotu [0x10615b6b] | 256 değer numaralandırma (formül birebir: bl d4→f8 ✓) | tasarım anahtarına **0/256**; doğal hedefi koruyan tek değer = orijinal 0x27 |
| dword slotu [0x10615b67] | tasarımı zorlayan tek değer 0x1137732f (v401f koşusu) | e'=0x8a725f60 → hedef **0x9addc6c7 eşlenmemiş** → crash (kanıtlı) |
| doğum denklemi | EBX⊕(rol2(slot⊕EBX)+1)=0x79d9bb98 TÜM çözümler (O(1) bit-dilim; 20.000 örnekte brute-force çapraz doğrulama, 0 kaçırma) | **tek çözüm EBX_6'=0xdb0b1de0** → hedef **0xb33e0ddf eşlenmemiş**; üst 3 bayt doğaldan farklı → bayt yamasıyla ulaşılamaz |

**Genelleme (erken slotlar):** değişen her operand = değişen dispatch → akış ilk değişen
dispatch'te sapar. Handler evreni seyrek: ring penceresinde **338 tekil iniş** (~10 MB bölge).
**v402a kanıtı:** [0x10615b7e]=0x33c6f10e (hesaplanan) → e'=0x00600000 (keylog birebir) →
iniş 0x10bc3f64+0x00600000=**0x111c3f64** → koşu crash'i **birebir** (adres + talimat no).

**HÜKÜM: anahtar+imleç ikilisini birlikte koruyan tek-slot yaması YOK — kapı, anahtar ile
akışı AYNI değerden türeterek tam zırhlı (şimdi teorem + üç deneysel kanal).**

---

## GÖREV 2 (V402-2) — ÖN-ÇÖZME ZİNCİRİ [0x10615faf→0x10615b67]

### 2a. 7-iterasyon tablosu (kesin)

| İter | Pencere [talimat] | Uzunluk | xor | bayt-xor | dword-okuma | Akış aralığı |
|---|---|---|---|---|---|---|
| A1 | #128,056,717→58,556 | 1.839 | 63 | 17 | 46 | [0x10615ee9,0x10615faf) |
| A2 | #128,058,556→60,072 | 1.516 | 50 | 14 | 37 | [0x10615e49,0x10615ee6) |
| A3 | #128,060,072→61,680 | 1.608 | 56 | 15 | 45 | [0x10615d96,0x10615e46) |
| A4 | #128,061,680→63,037 | 1.357 | 49 | 15 | 35 | [0x10615d02,0x10615d96) |
| A5 | #128,063,037→64,781 | 1.744 | 59 | 16 | 48 | [0x10615c3d,0x10615cff) |
| A6 | #128,064,781→66,654 | 1.873 | 64 | 17 | 52 | [0x10615b67,0x10615c3a) |
| **Σ** | | **~10K** | **341** | **94** | **263** | **[0x10615b67,0x10615fce)** |

Anahtar evrimi: 0xefe87a30 (zincir-başı) → 0xf3abe4f8 (yürüyüş-başı) → **0xf3faa6e0** (zehir).
EIPS'in diğer 34 ateşlemesi = zincir-dışı delta-yürüyüşleri (kümeler: 120.5M×2, 120.8M×8,
121.3M×7, 121.9M×7, 122.9M×4, 123.0M×4-tekrar, 123.2M×2 — hepsi aynı paylaşılan epilogu
kullanıyor).

### 2b. Tasarım-tabanı hükmü ("hangi baytlar çatlak?")

1. **Öz-tutarlılık:** doğal akış tüm dispatch'leri geçerli (verdict'e ulaşıyor) → akış baytları
   bu anahtar evrimiyle tutarlı. Akışta tek-bayt değişiklik → dispatch kırılır (v402a kanıtı).
   → **Dosya akış-bölgesinde çatılmış olamaz** (çatlak olsaydı akış zaten çalışmazdı).
2. **Serbest noktalar kapalı:** akışı bozmayan tek yamalar son-2 okuma — ikisi de tasarım
   anahtarına ulaşamıyor (Görev 1 teoremi).
3. **Sonuç:** Δk=0x8a231d78 **zincir-başından önce** giriyor: süpürme-sonu (#120,489,888) →
   zincir-başı (#128,056,717) arasındaki 7,5M talimatlık evrimde (EIPS #1-34 kümeleri + keylog
   dışı kısım) — **ya da çevresel**: emülatör başlangıç-bağlamı (yığın/TEB/PEB/DllMain
   argümanları) gerçek süreçten farklıysa anahtar kayar. "Çatlak" sorusu V401'in "hangi evrente
   tasarım" düzeyinden **"bağlam-duyarlılık"** düzeyine daraldı — test edilebilir hipotez (V403).
4. .UzA0 elendi: MOB'ta bölüm yok; SING'de okumalar olay-sonrası çürüme fazında.

---

## GÖREV 3 (V402-3) — SING VERDICT DESENİ + ZEHİR-K_SING

### 3a. Yeni kanal: REGRING (V373_RRLO/RRHI/RRMAX)

Penceredeki TÜM talimatlar 8 yazmaç anlık görüntüsüyle kaydedilir (cmp-dışı desenler için).
v402b: [141.10M, 141.33M] → **215.899 kayıt**; akış v401b ile birebir (determinizm korunur).

### 3b. Dispatch çekirdeği + verdict

- **343 dispatch çekirdeği** çıkarıldı (add ebp,REG + jmp/push-ret deseni, operand yazmaçlardan
  okunarak). SING akışı YUKARI yürüyor (ESI artan — MOB aşağı).
- **δ = rol24( (((w ⊕ EBX) + 0x3e3939ae) ⊕ 0x1c005f1f) + 0x69c66569 )** — doğal değerlerde
  birebir: w=0x328c1d26, k=0x8128c1fc → δ=0x0057a4af → iniş 0x10a9ce68 ✓.
- **Verdict = dispatch'in kendisi — karşılaştırma talimatı YOK** (SING'in cmp-günlüğünün boş
  çıkmasının nedeni bu: aranacak cmp hiç yoktu).
- **zehir-k_sing = 0x8128c1fc**; w-slot = [0x1070ec39]=0x328c1d26; EBP=0x105229b9.
- Uzun faz (#141,220,521→306,993, 86.471 talimat): **4.117-iterasyon hash döngüsü** — bölge
  [0x10bee415, +4117), sayaç EAX, yuvarlanan EDX (SING'in hash2'si).

### 3c. Fail-başlatıcı + V401 düzeltmesi

0x10a9ce68: bayt adımı [0x1070ec3d]=0x87 ⊕ bl → al=**6** → `mov ebp,edi` (yığın argüman
tablosu 0x2f6e84) → `mov ebx,eax` (argüman sayısı) → **itme döngüsü** (`mov eax,[ebp+ebx*4];
push eax; sub ebx,1` ×6) → `call [ebp]` = NtRaiseHardError(0x50000018, 0, 0, 3, 4, mesaj…).
**V401'in "geri-sayım 5..0" bulgusu düzeltildi:** ebx azalması geri sayım değil, argüman-itme
döngüsü; EBX "çizik-yazmaç" değil argüman-sayacı.

### 3d. Δk aile testi (v402d — öngörü-doğrulama)

REGPATCH EBX⊕=Δk_MOB(0x8a231d78) @#141,307,690 → hesap: δ'=0xb8d58709 → iniş
0x105229b9+δ'=**0xc927b0c2**. Koşu: **FETCH-UNMAPPED 0xc927b0c2 @#141,307,707 — BİREBİR**
(adres + talimat no); NtRaiseHardError hiç tetiklenmedi. **Hükmüm: Δk_sing ≠ Δk_MOB** —
iniş 0xc927b0c2 imaj dışı VE host-bölgesi de değil (~3,3 GB) → anlamlı OK-hedefi değil; Δk
dosya-özel. k_design_sing açık kalıyor (gömülü sabit ipucu yok — dürüst sınır).

---

## GÖREV 4 (V402-4) — REGPATCH OK-YOLU: HOST EL-SIKIŞMA TAVANININ HARİTASI

| Ölçüm | Değer |
|---|---|
| yol | #128,066,700 (REGPATCH: EBX 0xf3faa6e0→**0x79d9bb98** ✓) → #128,096,464 |
| uzunluk | **29.764 talimat** · dispatch sayısı **1** (verdict) · EBX değişimi **2** (REGPATCH + verdict xor'u) |
| hash2 | 3.303 iterasyon CRC (0x105824db, tablo 0x10572628, +xor 0x6426319e/bayt) · bölge **[0x10719ff3,0x1071a666) = 1.651 B sürekli .retard1** · EDX=0x28381adf (v379a/v388a birebir) |
| API etkinliği | **0 çağrı · 0 modül-okuması · 0 shim-yazması** (son API: GetModuleFileNameW @#120,5M) |
| imaj okuması | 3.304: 1.652 tablo (0x10572000) + 1.651 hash bölgesi + 1 w-slot [0x10615b63] |
| verdict dispatch | `lea esi,[esi−4]` → w-slot **0x10615b63** (doğum slotunun 4 bayt altı!) → boru (sub 0x4b994f98, rol1, not, **cmp 0x5c454bb9**, neg, add 0x68d63ccd, not, dec) → δ=0xf36f0eea |
| son | `xor ebx,ecx` (→0x8ab6b572) · `add ebp,ecx` (→**0x042bb869**) · `jmp ebp` → **FETCH-UNMAPPED** |

**Host sözleşmesi (v402c EIPS #128,096,459 + crash anı):** EIP=0x042bb869 · EAX=0 ·
EBX=0x8ab6b572 · ECX=δ=0xf36f0eea · EDX=hash2=0x28381adf · ESI=**0x10615b63** (akış konumu) ·
EDI=0x2f7104 (iş-listesi) · EBP=0x042bb869 · ESP=0x2f705c · **[ESP]=0 (dönüşsüz)**.

**"Hangi API/değer bekleniyor?" — kesin cevap:** **API beklenmiyor.** OK-yolu API-sessiz;
devir, ham VIP sıçramasıdır (0x042bb869 — DLL imajı dışında, muhtemelen metin2 istemcisi
içinde RVA 0x2bb869). Host'un alacakları: yuvarlanan anahtar (EBX), akış konumu (ESI — host
kendi T-tablosuyla tüketir), hash2 (EDX), iş-listesi (EDI). DLL-tek-başına emülasyonda bu
adres eşlenemez → **yapısal tavan** (v388'in 43-senaryo mini-host süpürmesiyle tutarlı:
devam yalnız host kodunda).

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V401 | V402 |
|---|---|---|
| anahtar-imleç bağlaşımı | "çifte görev" (tek nokta kanıtı) | **TAM CEBİR: her xor=her dispatch (43/43) + EBP=BASE sabit + içerik-adresli dispatch + teorem (yama YOK)** |
| slot-yürüyüşü | "9 adım" | **7-iterasyon zincir: 341 xor, 263 dword, akış [0x10615b67,0x10615fce) — tam tablo** |
| tasarım-taban | "hangi baytlar çatlak" | **akış bölgesi çatılmış olamaz (öz-tutarlılık); Δk zincir-öncesi/çevresel — bağlam-duyarlılık hipotezi** |
| SING verdict | "cmp bulunamadı (dürüst sınır)" | **BULUNDU: cmp-DIŞI — karar dispatch'in kendisi; formüller birebir; zehir-k=0x8128c1fc** |
| Δk aile testi | (açık) | **Δk_sing ≠ Δk_MOB (v402d birebir öngörü)** |
| OK-yolu | "REGPATCH geçiyor (V378)" | **TAM HARİTA: 29.764 talimat, 1 dispatch, hash2 bölgesi, 0 API, host sözleşmesi** |
| doğum denklemi | formül çözüldü | **TÜM çözümler (O(1) bit-dilim tersinirlik) — tek çözüm, hedef eşlenmemiş** |

**Anlayış payı:** MOB **~%99,99** (kalan: Δk'in zincir-öncesi giriş noktası) · SING **~%98**
(kalan: k_design_sing — OK-hedef bilinmiyor).

---

## TESLİMATLAR

- `DURUM_RAPORU_V402.md` (bu dosya) · `v402_kritik_bulgular.json`
- Emülatör: **REGRING kanalı** (V373_RRLO/RRHI/RRMAX — geriye-uyumlu, v373_diff.py)
- Betikler: v402_1_zincir · v402_1b_soniter · v402_1c_xorlar · v402_1d_teorem ·
  v402_1e_dispatch · v402_2_zincir7 · v402_3_sing_dispatch · v402_json_yaz ·
  koşular: v402_kosu_a/b/c/d.sh
- Çıktılar: work/v378 → v402a (EIPS 40 + keylog + img2 + ring) · v402c (EIPS 9 + keylog +
  MODREAD/SHIMLOG + img2 + ring + api_insn); work/v379 → v402b (**REGRING 215.899** + ring +
  keylog + cmp + img2) · v402d (REGRING + ring); work/v380 → v402_zincir_tablo ·
  v402_soniter_tablo · v402_teorem · v402_iter7_dispatch · v402_zincir_7iter ·
  v402_sing_dispatch (+ raporlar)
- `Yontemler.md` → **Y210-Y215** eklendi · `TotalGuided.md` → V402 bölümü

---

## SIRADAKİ ADIMLAR (V403 ÖNERİSİ)

1. **Δk'in zincir-öncesi girişi:** geniş-keylog koşusu (KLLO=#120M) — süpürme-sonu→zincir-başı
   EBX evriminin tam kaydı + EIPS #1-34 kümelerinin akış/okuma analizi → Δk hangi yürüyüşte
   giriyor?
2. **SING k_design:** OK-hedef hipotezlerinin sistematik tükenmesi (imaj-içi 338-evren +
   host-bölge taraması — her hipotez bir Δk_sing adayı; v402d tarzı öngörü-doğrulama koşuları)
   ya da uzun-faz hash2→anahtar karışım noktasından geri-türetim.
3. **Çevre-hipotezi testi:** emülatör başlangıç-bağlamının kontrollü varyasyonu (yığın ilk
   içerik, TEB/PEB alanları, DllMain argümanları) → anahtar/verdict duyarlılığı — Δk bağlam
   parmak izi mi?
4. **Mini-host T-tablosu sondası:** 0x042bb869'da MOB'un 67-boru kataloğuyla devam denemeleri
   (v388'in genişletilmesi — hangi boru akışı sürdürür?).

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
