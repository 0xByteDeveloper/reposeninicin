# DURUM RAPORU V397 — MESAJ ANAHTAR-EVRİMİ FORMÜLÜ + 0x10aa ERKEN-DİZİSİ + VMP394 MOTORİ + REZERV-İKİZ AYRIŞTIRMASI

**Tarih:** 4 Aralık 2026 · **Önceki:** V396 (.UzA1 + VMP394 tüketim-kodu + rezerv haritası + mesaj köprüsü)
**Hedef (kullanıcı talimatı):** (1) mesaj anahtar-evrim formülü — TRACE-pencereli
koşu (V373_TRACE_FROM=135400000, ~1M satır) + Y180 yazmaç-emülatörüyle mesaj-fazının
tam yeniden-oynatması → ks formülü (126 karakterlik doğrulama seti); (2) 0x10aa
fazının ikinci dizisi — #67-72M'deki 57.440 erken tablo okumasının
karakterizasyonu; (3) VMP394 motor-işlev deobfuskasyonu — .qWo+0x0-0x2c000 bağlam-
yapısı çözümlemesi, tablo tüketim talimatının bulunması; (4) SING .UzA0 rezervinin
δ-üretimiyle ilişkisi — 41 rezerv bölgesinin hangi fazlarda tüketileceği, "rezerv =
bekleyen şifreli akış" hipotezinin sınanması.

---

## ÖZET

Dört görev tamamlandı. **(1) ANAHTAR-EVRİM FORMÜLÜ KAPANDI (V397'nin başlığı):**
yazmaçlı tam iz kanalı (Y188) + çevrim-diferansiyeli (Y189) + geri-dilimleme (Y190)
ile şifre çözücü TAM değer-düzeyinde çözüldü: **pt[j+1] = XNOR(ct[j], K[j])** ·
**K[j+1] = (2·K[j] + j + b_j) mod 65536** · **b_j = (P>>(j mod 32))&1, P=0xDE21E1E9**
· K[0]=0x847a — ve formülle 126 karakterlik mesajın **124/124'ü tam ileri-üretimle**
doğrulandı. Yazıcı anında TÜM yazmaçlar sabit (anahtar bellekteydi); XNOR'un
talimat-düzeyi deseni (not/or çiftleri, De Morgan) izden okundu; b_j'nin periyot-32
yapısı V396'nın "32-bit boru zincirinin 16-bit görünümü" hipotezini yapısal olarak
doğruladı. **(2) 0x10aa erken-dizisi KARAKTERİZE + V395-2 düzeltmesi:** erken
okumalar = **doğrusal bayt-yürüyüşü** (1 bayt/17-talimat, sayfanın tamamı 4.096
okuma, #71.960.858→#72.030.490); sayfa-sayaç uzlaşması TAM (29.532−25.436=4.096);
tablo sayfasında #71.96M öncesi **0 okuma** → V395-2'nin "#67,6M" ataması düzeltildi;
57.440 erken okuma ≈ 14 sayfalık bölge taraması. **(3) VMP394 motoru:** kimlik
netleşti (**VMProtect.exe'nin kendisi**), .qWo yerleşimi 5 bölgeye ayrıldı, motor
kütüphanesinin C++ destek (vektör/wchar) olduğu çözüldü, bağlam-yapısı haritası
çıkarıldı (+0x28..+0x500), tablo RVA'larının **sentetik grid adresleri** olduğu
ölçüldü (0/1522 talimat-sınırlarına düşüyor), 0x7178fc **ilk kanıtlanmış
motor→tablo-sonrası ada kenarı** bulundu. **(4) REZERV BÜYÜK DÜZELTME:** içerik-ikiz
testi (Y191) V396-3'ün "3.028 KB rezerv"inin **%91'inin (2.772 KB) okunmamış İKİZ
ÇİFTLİK KODU** olduğunu gösterdi (292.550 tekil 32-mer eşleşmesi, 286.000'i >32
bayta uzuyor — bayt-düzeyi ikiz kanıtı); **gerçek akış-rezervi 308 KB / 21 bölge**.
Yöntem kataloğu **Y191'e** ulaştı.

---

## GÖREV 1 (V397-1) — MESAJ ANAHTAR-EVRİMİ FORMÜLÜ: KAPANDI

`v397_kosu_trace.sh` → **v397t koşusu** (570 sn; crash #141.315.897 + keylog
202.104 + yaz-pencere 30.320 — hepsi v396a ile BİREBİR deterministik) + yeni kanal:
**TAM İZ yazmaçlı** (Y188 yaması: `V373_TRACEREG=1` → satır = insn eip eax ebx
ecx edx esi edi esp ebp; #135.400.000'den 1.050.000 satır ≈ 30,9 T-çevrimi).

### 1a. Yazıcı anı — tüm yazmaçlar SABİT

`v397_1_anahtar_evrimi.py`: eip=0x10781d01 (`mov [ecx],ax`) anında 28 çevrim × 8
yazmaç: **EBX=0x77568a8b · EDX=0xffbe9b0b · ESI=0x10781cf3 · EDI=0x2f6e94 ·
ESP=0x2f6dec · EBP=0x10bb9018 — TAMAMI SABİT**; yalnız ECX (mesaj imleci
0x2f6eac+2j, MONOTON 27/27) ve EAX (pt) evrilir. Çevrim aralığı TAM 33.934 (27/27).
→ Anahtar yazmaçlarda değil, BELLEKTE.

### 1b. Çevrim-diferansiyeli (Y189) — kayıt tamponu ve sahneleme

`v397_1b_cevrim_diferansiyel.py`: 30.320 yazma çevrimlere hizalandı (1.372/çevrim);
37 adres her çevrim yazılıyor: **pt sahneleniyor** (0x2f6e18 4-bayt + 0x2f6e92
2-bayt ← pt[j+1], sahneleme talimatı `mov [edi],dx` @0x10b8252a, ofset +33.282);
sayaç j+1 (0x2f6e0c/0x2f6e14/0x2f6e78); küçük parametre dizisi 0x2f6e24 =
[18,6,6,2,6,2,2,6,22,2,...] **periyot-16**; kayıt tamponu **0x2f6e8e'de TEK 6-bayt
yuva** ({hedef lo u16, hedef hi u16, değer u16}) her çevrim yeniden kurulup yazıcı
tarafından tüketiliyor. ct okuması çevrim başına **2 kez** (+14.749 ve +15.787
talimat ofsetlerinde, aynı adres).

### 1c. Geri-dilimleme (Y190) — XNOR deseni

`v397_1c_geri_dilim.py`: sahnelemeden geriye değer-kökeni izleme (iz + yaz-pencere
bellek çözümü + img ct-okuma terminalleri) talimat zincirini açtı:

```
dx = [ecx] = ct            ← şablon okuması (0x10ae1b4a+2j)
not dx · not cx · or dx,cx · not · not · or dx,cx   ← De Morgan çifti
pt = NOT(A|NOT(ct)) | NOT(NOT(A)|ct) = XNOR(ct, K)  (A = NOT(K))
```

Aynı EIP zinciri (0x10aa0a2f, 0x10acf7c2-e9, 0x1055edef...) her çevrim —
deterministik VM talimat dizisi. Çevrim-1 için K=0x08f5 doğrulandı (pt[2]=0x006c ✓).

### 1d. Formül ve TAM DOĞRULAMA

`v397_1d/e/f`: K dizisi (K_j = ct[j]⊕NOT(pt[j+1])) çıkarıldı; evrim testleri:

- **K[j+1] − 2·K[j] = j (59/124) veya j+1 (65/124) — başkası YOK** → sayaç-beslemeli
  kaydırma yazmacı: K[j+1] = (2·K[j] + j + b_j) mod 65536
- **b_j dizisi PERİYOT-32**: `10010111 10000111 10000100 01111011` tekrarlıyor →
  **b_j = (P >> (j mod 32)) & 1, P = 0xDE21E1E9** (32-bit dönen durumun bit
  görünümü — V396'nın "32-bit boru zinciri" hipotezi yapısal doğrulama)
- **TAM İLERİ-ÜRETİM: K[0]=0x847a + ct + P → pt[1..124] = 124/124 BİREBİR** —

| Bileşen | Değer |
|---|---|
| şifre | pt[j+1] = XNOR(ct[j], K[j]) — 1 karakter gecikmeli (çevrim j ct[j]'yi okur, pt[j+1]'i üretir) |
| anahtar evrimi | K[j+1] = (2·K[j] + j + b_j) mod 65536 |
| tohum | K[0] = 0x847a |
| b-kaynağı | P = 0xDE21E1E9, periyot-32 |
| önyükleme | pt[0]='F' ayrı zincirle (#135.499.596, W_0−653, movzx dx,al — bayt-yönelimli) |
| K[0] kökeni | mov dx,[edi] @0x10aa0a1e + not dx @0x1059f1bb — aynı not-çifti makinesi; tohum öncesi fazdan |

**Hüküm:** T8 köprüsünün son açık noktası (anahtar-evrim formülü) değer-düzeyinde
VE öngörüsel doğrulamayla KAPANDI. Mesajın şifre çözümü artık tamamen yeniden-
üretilebilir: statik şablon (ct) + 4 sabit (K[0], P, gecikme, XNOR) → 126 karakter.

---

## GÖREV 2 (V397-2) — 0x10aa ERKEN-DİZİSİ: DOĞRUSAL BAYT-YÜRÜYÜŞÜ + DÜZELTME

`v397_kosu_early.sh` → **v397e koşusu** (236 sn, bütçe 73M, img kanalı yalnız
tablo sayfası 0x10aa1000-0x10aa2000) + `v397_2_early_10aa.py`:

| Ölçüm | Sonuç |
|---|---|
| erken okuma (tablo sayfası) | **4.096** — sayfanın TAMAMI, her bayt tam 1 kez |
| zaman | **#71.960.858 → #72.030.490** (sürekli, sıçrama YOK) |
| aralık | **17 talimat/bayt** (2.302/2.302 aralık = 17) |
| #71.96M öncesi sayfa okuması | **0** |
| sayfa-sayaç uzlaşması | 29.532 (v396a) − 25.436 (geç faz) = **4.096 TAM** |

**Hüküm:** erken dizi = **İLK DENETİM: tam-bölge DOĞRUSAL BAYT TARAMASI**
(bütünlük-hash geçişi). 17-talimat/bayt yürüyüşü, mesaj-şablon taramasıyla
(#106.47M — aynı 17-talimat aralık) AYNI ilkel: çevrim makinesinin bayt-yürüyüş
alt-fazı. **V395-2 düzeltmesi:** "#67,6M'den 57.440" ataması yanlış — tablo
sayfasında #71.96M öncesi okuma YOK; 57.440 erken okuma ≈ 14 sayfalık yürüyüş
(0x10aa1000-0x10aaf040 bölgesi; benim sayfam bu yürüyüşün ilk sayfası). Geç faz
(25.436) = aynı bölgenin 888-bayt alt kümesinin yeniden okunması (denetim
karşılaştırması).

---

## GÖREV 3 (V397-3) — VMP394 MOTOR-İŞLEV DEOBFUSKASYONU

`v397_3_vmp394_motor.py` (v3 — canlı-girişli, sağlık-ölçümlü):

### 3a. Kimlik ve yerleşim (düzeltilmiş harita)

**VMP394 = VMProtect.exe'nin KENDİSİ** (38.277.544 bayt, x64, base 0x140000000,
Qt) — koruyucunun kendi korumasıyla korunmuş hali. .qWo (17.763.840 bayt):

| Bölge | Aralık | İçerik |
|---|---|---|
| motor kütüphanesi | 0x0-0x29c81 (171 KB) | mini-thunk (`mov rcx,[rcx]`; jmp/call) + **C++ destek**: vektör/wchar {[obj+0]=ptr, [obj+8]=kapasite}; 0x1fbc8=ayrıcı (mul+cmovo taşma-korumalı), 0x25970=kopyalayıcı — **VM yorumlayıcısı DEĞİL** |
| sarmalayıcılar | 0x29c81-0x2c775 (120) | `push rbp; sub rsp,0x20; mov rbp,rdx; rcx←[rbp+off]; call motor` |
| bağlam verisi | 0x2c775-0x3f424 (77 KB) | rip-göreli başlatılan global durum (121 tekil hedef), ent 5,4-6,4 |
| **TABLO** | 0x3f424-0x239fc2 | 345.925 × 6-bayt {u32 RVA, u16} |
| tablo-sonrası | 0x239fc2-0x10f0e00 | **14,6 MB**, ent 7,2-7,97 — sanallaştırılmış baytkod/şifreli akış |

### 3b. Bağlam-yapısı (sarmalayıcı rcx kurulumları)

Ofsetler: +0x28/+0x30/+0x38/+0x40(×21)/+0x48/+0x50 yoğun = **vektör yuvaları**;
+0x58/+0x88/+0x98/+0xa8/+0xb0/+0x1b8/+0x4e0/+0x500 seyrek = **derin bağlam — VM
kayıt-blok göstericileri**. Kurulum: 59 `lea` (&bağlam[yuva]) / 36 `mov`
(bağlam[yuva]'dan gösterici).

### 3c. Tablo RVA'ları SENTETİK

1.522 tekil .text-RVA'nın **TAMAMI (0/1522)** .text talimat-sınırlarına düşmüyor;
blok dağılımı 512KB-aralıklı (0-22. blok, geometrik azalan), 4KB-sayfa-içi ofset
bandı 744-1412 (V395-3'ün 121-bayt penceresi sayfa-göreli netleşti). → **Tablo
gerçek-kod konum-günlüğü DEĞİL: grid-üretimi hedef akışı** (hesaplanmış
adreslerin yaz-kaydı benzeri akışı — aile mimarisinin VMP394 varyantı).

### 3d. Tüketim talimatı — dürüst sınır + ada keşfi

Canlı motorda tüketim adayı **0** (imul×6 / +6 ilerleme / word[r+4] YOK). Tüketim
bağlam-göstericileriyle çalışma-zamanında ya da 14,6 MB'lik bölgede. **0x7178fc
kod adası**: canlı mini-thunk 0x17300'den çağrılıyor (`push rcx;push rbp;push
rsi;push rdi` prolojisi — rastgele olasılık 2⁻³²) — **motor→tablo-sonrası bölge
İLK kanıtlanmış kenar**. Bölge ağırlıklı şifreli (ada-sağlık %82 ≈ şifreli-veri
kontrolü %62-85) — sistematik ada haritası V398'e.

---

## GÖREV 4 (V397-4) — REZERV ↔ δ-ÜRETİMİ: BÜYÜK DÜZELTME + İKİZ KANITI

`v397_4_rezerv_delta.py` + içerik-ikiz analizi (Y191):

### 4a. Coğrafi asimetri (v397t sayfa sayaçlarıyla)

.UzA0: 1.134 blok — **1.132 okunmamış** (yalnız 2: enjekte edilen SEH bölgesi).
.UzA2: 1.777 blok — **TAMAMI okunmuş**. Keskin ikiz-asimetrisi.

### 4b. İçerik-ikiz testi (32-mer çapraz-eşleşme) — GÜÇLÜ POZİTİF

.UzA0 okunmamış-yüksek-entropi blokları (769) ↔ .UzA2 tüketilmiş blokları (1.736):
**292.550 tekil 32-mer eşleşmesi; 286.000'i >32 bayta UZUYOR**. Eşleşen içerik x86
çiftlik kodu (`8b d8`/`8b d7`/`d3 f8`/`c1 e2 02`/`0f b7 c1`...). →

| Sınıf | Ölçü | Hüküm |
|---|---|---|
| kod-ikiz (≥10 eşleşme) | **693 blok = 2.772 KB** | .UzA2 ile bayt-bayt paylaşımlı **okunmamış İKİZ ÇİFTLİK KODU** |
| gerçek rezerv (0 eşleşme) | **77 blok = 308 KB / 21 bölge** | **gerçek bekleyen şifreli akış** (en büyük: 0x103bd000-0x103de000 136 KB · 0x101ec000-0x101f9000 56 KB) |

**V396-3 düzeltmesi:** ".UzA0'da 3.028 KB parçalı rezerv" bulgusunun **%91'i
okunmamış ikiz çiftlik kodu**ymuş — entropi ölçümü mutasyonlu kod ile şifreli
akışı ayıramıyordu. İkiz-çiftlik mimarisi artık ÜÇÜNCÜ kanıt seviyesinde: imza
örtüşmesi (V394: %98,5) → yürütme coğrafyası (V395) → **bayt-düzeyi içerik
paylaşımı (V397)**.

### 4c. Tüketim-yolu ve kapasite

Rezerv-blok okuma sayaçları 769/769 = **0**; .UzA0 çiftliği hiç yürütülmedi
(3.559 δ-olayının tamamı .UzA2'de); 0x10aa dosya-bütünlük kapısı BAŞARISIZ
(NtRaiseHardError) → **başarı-yolu hiç çalışmadı** → rezerv = başarı-yolunun
bekleyen akışı hipotezi güçlendi (değer-düzeyi üretim için k-anahtarları o yoldan
geçmeli — V398). Kapasite: .UzA2 akışı 6.928 KB ↔ 3.559 olay (1,95 KB/olay) →
308 KB gerçek rezerv ≈ **158 olay potansiyeli**. Site-bekleyiş ikizliği: her iki
çiftlik de esi/edi kaynaklı akış-yürüyüş yazmaçları (.UzA0: 821 esi+1.285 edi ·
.UzA2: 882 esi+2.534 edi). **MOB uyarısı:** 3.845 KB MOB rezerv sayısı da kod-
bulaşması içerebilir — Y191 testi MOB'da tekrarlanmalı.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V396 | V397 |
|---|---|---|
| SING mesaj şifresi | şablon statik · 1 karakter/T-çevrimi · anahtar-evrim açık | **FORMÜL KAPANDI: XNOR + sayaç-kaydırmalı K + periyot-32 P · 124/124 doğrulandı** |
| SING 0x10aa erken-dizi | "#67-72M'de 57.440" | **doğrusal bayt-yürüyüşü (17 talimat/bayt, tam sayfa) · #71.96M başlangıç · V395-2 düzeltmesi** |
| VMP394 .qWo | tablo + tüketim-kodu negatif | **kimlik (VMProtect.exe) · 5-bölge yerleşim · bağlam haritası · RVA'lar sentetik grid · 0x7178fc ada kenarı** |
| SING rezerv | .UzA0 3.028 KB parçalı rezerv | **%91 ikiz çiftlik kodu (bayt-kanıtı) · gerçek akış-rezervi 308 KB/21 bölge** |
| Koşu altyapısı | yaz/oku-pencere + heap-ring | **+ TRACEREG yazmaçlı tam iz (Y188) — 1.05M satır × 10 alan** |

---

## TESLİMATLAR

- `DURUM_RAPORU_V397.md` (bu dosya) · `v397_kritik_bulgular.json`
- Betikler: `v397_kosu_trace.sh` (RUN A) · `v397_kosu_early.sh` (RUN B) ·
  `v397_1_anahtar_evrimi.py` · `v397_1b_cevrim_diferansiyel.py` ·
  `v397_1c_geri_dilim.py` · `v397_1d_k_dizisi.py` · `v397_1e_k_final.py` ·
  `v397_1f_b_secici.py` · `v397_2_early_10aa.py` · `v397_3_vmp394_motor.py` ·
  `v397_4_rezerv_delta.py` (+ `v373_diff.py` Y188 TRACEREG yaması)
- Çıktılar: `work/v380/` → `v397_anahtar_evrimi.json` ·
  `v397_cevrim_diferansiyel.json` · `v397_geri_dilim.json` ·
  `v397_k_dizisi.json` · `v397_k_final.json` · `v397_b_secici.json` ·
  `v397_early_10aa.json` · `v397_vmp394_motor.json` · `v397_rezerv_delta.json`;
  `work/v379/` → v397t (tam iz 1.050.000 satır · yaz-pencere 30.320 · keylog
  202.104 · img 4.350) + v397e (tablo sayfası 4.096)
- `Yontemler.md` → **Y188-Y191** eklendi (katalog Y191'e ulaştı)

---

## SIRADAKİ ADIMLAR (V398 ÖNERİSİ)

1. **K[0] tohumu + P sabitinin kökeni:** iz penceresini #135.4M öncesine
   genişlet (TRACE_FROM≈134.5M) — tohum ile δ-boru zinciri / isim-KDF arasındaki
   köprü; P=0xDE21E1E9'un 32-bit dönen durum kaynağı (Y181 ters-çapa verisiyle
   çapraz).
2. **VMP394 tablo-sonrası 14,6 MB haritası:** 0x7178fc ada zincirinden
   sistematik sağlık-filtreli BFS — kod adaları envanteri + şifreli baytkod
   bölgeleri; tüketim talimatının adalarda aranması.
3. **MOB rezervinin Y191 sınanması:** 3.845 KB sayısının kod-bulaşması
   düzeltmesi — MOB'un tek-çiftlik mimarisinde ikiz-karşılaştırma için .UzA2
   benzeri tüketilmiş bölge gerekir (MOB koşu sayfa-sayaçları + içerik analizi).
4. **Başarı-yolu simülasyonu:** 0x10aa kapısını zorla-geçirt (ZF-force/V373_ZFLO
   kanalı) → .UzA0 ikiz çiftliği + 308 KB rezervin İLK KEZ yürütülmesi →
   δ-üretiminin değer-düzeyi ölçümü (k-anahtar zinciri o yoldan akar mı?).
