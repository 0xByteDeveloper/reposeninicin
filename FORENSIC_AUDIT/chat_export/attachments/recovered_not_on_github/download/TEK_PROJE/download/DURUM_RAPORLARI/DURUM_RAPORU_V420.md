# DURUM RAPORU V420 — MOTOR #11/#12 DÖRTLÜSÜ + MOB TAM-İZ KAPANIŞI + İSİM ZİNCİRİ ÇÖZÜMÜ + BÖLGE 5-16

**Tarih:** 2026-12-06 · **Tur:** V420 · **Önceki:** V419 (GitHub 9b4107c)
**Disiplin:** her iddia kanıtla, her tur arşivle, her ders kataloğa işle.

---

## ÖZET

V420 dört cepheyi birden kapattı: (1) **Y321'in kökü çözüldü ve motor
düzeltmesi #11 kanıtlandı** — BSF/BSR bayrakları QEMU'nun MANTIK-işlem
modeliyle KAYNAK üzerinden hesaplanıyor (PF=çift-parite(kaynak&0xFF),
SF=kaynak-MSB); 24 unicorn ölçüm noktası + 10 iz-pini; V419'un "gerçek CPU
ayrılıyor" yorumu düzeltildi. (2) **"…rity_final.dll" zinciri müdahale
deneyiyle çözüldü** — 22 senaryo: harf DEĞERLERİ ölü (14 konum × +1, 0xFFFF,
tüm-harfler büyük/küçük → yürüyüş/anahtar/CRC aynı), UZUNLUK/sonlandırma
canlı (NUL → +4.529 talimat sonra aynı hata hedefine EIP sapması). (3) **MOB
1M tam iz UÇTAN UCA KAPANDI** — çözümsüz sapma 0: baş 546.899/546.899 · orta
426.142/426.142 · kuyruk 26.958/26.958; kod-fark envanteri tamamlandı
(0x10be804f TEK kod-fark). (4) **4M iz-ufku koşusu** (144 sn, çökme yok,
ilk 1M birebir) — **bölge 5-16 üretim döngüleri bulundu** (crc+taban+commit
tablosu). Motor #12 üçlüsü de keşfedildi: ROL/ROR sayı-kenarı CF, SHL
sayı=genişlik CF=bit0, SHR sayı>1 OF=0 — her biri iz-pinli.

---

## TURUN KANITLANMIŞ BAŞLIKLARI

### (A) MOTOR #11 (Y324) — BSF/BSR BAYRAK MODELİ: PF=PARİTE(KAYNAK&0xFF) · SF=KAYNAK-MSB

**Y321 kökünün çözümü:** V419'da "gerçek CPU bsf'de PF=1 üretiyor, unicorn
PF=0" denmişti. YANLIŞTI — üç hata üst üste: (i) izler unicorn'ün KENDİ
ürünüydü (çelişki imkânsızdı); (ii) V418-#9 ölçümü eksik örneklenmişti (yalnız
tek-parite alt-baytlı kaynaklarla → PF=0 sanıldı); (iii) Y321'in kaynak değeri
di=0x6da8 ESP'den yanlış okunmuştu — doğrusu **di=0x6b36** (EDI'daki dönüş
adresi 0x10546b36'nın alt-16'sı).

**Ölçüm (unicorn 2.1.4, 24 nokta):** 8/16/32-bit × bsf/bsr ×
yazmaç/bellek-kaynak: ZF=(kaynak==0) · **PF=çift-parite(kaynak&0xFF)** ·
**SF=kaynak-MSB (genişlik-bazlı)** · CF=OF=AF=0 · kaynak=0'da hedef DEĞİŞMEZ.

**İz-pinleri (10):** PF 3/3 — SING #141.193.085 `bsf dx,di` (di=0x6b36 →
parite(0x36)=çift → setp dh=1 ✓ iz) · MOB #171.305 cmovp (di=0x3dfb →
parite(0xfb)=tek → PF=0 ✓ ALINMADI) · MOB #303.520 cmovp (di=0xfda6 →
parite(0xa6)=çift → PF=1 ✓ TIKENMİŞ, dx=0xfda6 izle özdeş). SF 7/7 — ödül
pini #450.948 `bsf ecx,ecx` (kaynak 0x80017bad, bit31=1 → setns → SF=1 ✓;
eski motor yanlış yapardı).

**Elenen adaylar:** kaynak-16-parite, kaynak-32-parite, sonuç-paritesi,
hep-1, hep-0 — 3 pinden elendi. **Regresyon:** MOB 426k 426.142 birebir
(korundu) · SING 207k 207.766 (korundu) — **PF-pin oracle mekanizması EMEKLİ**
(pın artık doğal çözülüyor).

### (B) İSİM ZİNCİRİ (Y325) — DEĞERLER ÖLÜ, UZUNLUK CANLI (MÜDAHALE KANITLI)

V419'un 14 tohum-boşluğu ("rity_final.dll" UTF-16LE, 5.790-periyot) enjeksiyon
noktası olarak kullanıldı — 22 senaryo, izle sapma ölçümü:

| Senaryo | Değişiklik | EIP sapması | Anahtar | CRC (EDX) |
|---|---|---|---|---|
| kontrol | — | yok | üretilir | taban=0x18 |
| A/E | 'r'→'s' / 'r'→'q' (1. harf) | **yok** | üretilir | aynı |
| D | 'i'→'j' (2. harf) | yok | üretilir | aynı |
| P0-P13 | her konum tek tek +1 | **HİÇBİRİNDE yok** | üretilir | aynı |
| F | 'r'→0xFFFF | yok | üretilir | aynı |
| C | tüm harfler XOR 0x20 | yok | üretilir | aynı |
| B | 'r'→NUL (1. harf) | **+4.529 snr @#141.109.584** | üretilmez | — |
| N5 | NUL (6. harf) | **+4.529 snr @#141.138.534** | üretilmez | — |

**Sonuç:** harf değerleri ÖLÜ okuma (en uç değer 0xFFFF bile etkisiz); NUL
(sonlandırma) her konumda +4.529 talimat sonraki dağıtım bölgesinden geçiyor —
sapma hedefi hep aynı (0x1077609a). **DLL kendi modül adını C-dizgisi gibi
DOLAŞIYOR** (while(*p)): bölge üretimi adın UZUNLUĞUNU yürüyüşe sokar,
İÇERİĞİNİ değil. (Not: ara "A_tek sapması" ilk koşuda boşluk-doldurma
hatasının artefaktıydı — düzeltildi, sonuç tablo.)

### (C) MOB TAM-İZ KAPANIŞI (Y326) — ÇÖZÜMSÜZ SAPMA 0

v420_4a: 1M izin TAMAMI tek motorda (v380, #11-#12c) + oracle mekanizmaları:

| Segment | Talimat | Birebir (gerçek) |
|---|---|---|
| baş #1-546.900 | 546.899 | **546.899 (%100)** |
| orta #546.900-973.042 | 426.142 | **426.142 (%100 — V418 sonucu)** |
| kuyruk #973.042-999.999 | 26.958 | **26.958 (%100)** |

**Mekanizmalar:** 4 API kapısı (iz-dışı tek satır: LocalAlloc/GetModuleHandleA×2/
IsWow64Process) · 30 rdtsc · 3 fs-TEB · 2 tohum-boşluğu · **rep-movsb iz-modeli**
(N iterasyon=N+1 satır; ecx=0 satırı eski EIP ile) · IAT ön-tohumu · **NTDLL
(98.304 B) + KERNEL32 (12.288 B) + USER32 (12.288 B) imaj tohumu** — harness
inşası (build_win7_ntdll / make_module_image) aynen yeniden üretildi ve
iz-pinleriyle doğrulandı: MZ=0x5a4d, e_lfanew=0x40, export RVA=0x1000/boyut=
0xd80e + 3 API stub adresi (0x77802e80/0x77802b50/0x77802e10) birebir.
Tohum-boşluğu sayısı 45→2'ye düştü (PE-yürüyüşü artık doğal).

**KOD-FARK ENVANTERİ TAMAMLANDI:** 0x10be804f TEK kod-fark (Y311 overlay).
V419'daki "0x10623e4a kod-fark adayı" #12b bayrak hatasının yanlış-pozitifi
çıktı. Yeni veri-fark YOK (0x1062bd84 okuması statik=iz doğrulandı).

### (D) MOTOR #12 ÜÇLÜSÜ (Y327) — ROTASYON/SHIFT SAYI-KENARI SEMANTİĞİ

unicorn tam taraması (ROL/ROR × 8/16/32-bit × sayı 0..31 + shift kenarları):
- **#12:** ROL/ROR'da sayı≠0 iken efektif döndürme 0 olsa bile CF YAZILIR:
  ROR CF=bit((c-1) mod w) · ROL CF=bit((w-c) mod w) — c≡0 (mod w)'de
  ROR→MSB, ROL→bit0. İz-pini: #123.339 `ror al,cl` (c=24, efektif 0) → CF=0
  (motor koruyordu) → #123.341 `rcl eax,0xf0` 0x000BFFF6 üretiyordu, iz
  0x000B7FD3 istiyordu.
- **#12b:** SHL/SAL sayı=genişlikte CF=**kaynak bit0**'ı (son dışarı çıkan
  bit = bit(w-k)=bit0 — motor bit(w-1) yazıyordu). İz-pini: #161.892
  `sal ax,cl` (ax=0xe1f0, c=16) → CF=0. SHR için bit(w-1) DOĞRU kalır.
- **#12c:** SHR sayı>1'de **OF=0** (yalnız sayı=1'de kaynak-MSB). İz-pini:
  #164.758 `shr ax,cl` (sayı 4) → OF=0 → #164.760 `setl cl` cl=0 ✓ iz.

SHL OF=CF^sonuç-MSB formülü tüm sayılarda doğrulandı (#12b CF'i ile); SAR
OF=0 zaten doğruydu. Regresyonlar: MOB 426k + SING 207k değişmedi.

### (E) 4M İZ-UFKU (Y328) — BÖLGE 5-16 BULUNDU

v420t2: 4M bütçe, **144 sn**, çökme yok. İlk 1M satırı v415t1 ile BİREBİR
(0 fark) — commit noktaları da özdeş. 16 commit döngüsü (0xffbc@0x2f7b5a):

| # | commit | crc | bas | not |
|---|---|---|---|---|
| 2-4 | 880.383/933.674/1.030.501 | bf20f499/c0ce978a/9088cb2c | 10589791/106a886e/10b6e579 | V418 ✓ |
| 5 | 1.356.528 | b4954996 | 10735bf8 | |
| 6 | 1.396.155 | **ffffffff** | 10c002a0 | crc=-1: özel/işaretsiz |
| 7 | 1.435.862 | caf5bc0f | 1061a30b | |
| 8 | 1.477.665 | 8b5cdefe | **10000024** | taban=imaj+0x24 (PE başlık!) |
| 9 | 1.968.236 | d675ed38 | 1073a1f0 | |
| 10-11 | 3.019.015/3.058.706 | 80542708/c6849549 | 1077ac4d/10bba168 | |
| 12 | 3.098.221 | **bf20f499** | 105a06a7 | crc bölge-2 ile AYNI — yeniden-doğrulama |
| 13-16 | 3.137.992-3.294.169 | ea532b86/4108f219/c4081fa2/0610f767 | 106c4346/10bba12c/10701afd/106b3cb0 | |

Döngü yapısı: 0x2f7b58←crc (EIP 0x106141e9) → commit (EIP 0x105df782) —
bölge 2-4 paramları V418 envanteriyle birebir. **Okuma-olay ufku 973k →
3.33M**; 1M sonrasında API/rdtsc YOK (saf hesap — emülasyon-dostu). Ara
boşluklar: 4→5 326k · 8→9 490k · 9→10 1.05M talimat (öğütme fazları).

### (F) KAMPANYA (Y329) — 2D SÜREKLİ · TEMİZ HIZ ÖLÇÜLDÜ

s0 canavar birimi (0x1070e264 sınıfı) tamamlandı: **6.2e10 lane · 58 dk ·
c3-biten 88,8M**. Toplam: **98 birim · 1,43e11 şerit · modelin %1,72'si ·
hit=0** (beklenti ~3). **Temiz oturum hızı: 2,2e7 lane/sn** (yalnız yeni
birimlerin lane/süre deltası — V419'un kontrol-noktası-şişirme tuzağından
kaçınıldı). s1 (48 birimden devan) ikinci çekirdekte çalışıyor.

### (G) AĞ (6. TUR)

5 deneme × 9.5 dk — hepsi HTTP 429. Operatör listesi hazır (8 parça + MD5).

---

## KANIT TABLOSU

| Test | Sonuç |
|---|---|
| BSF/BSR unicorn ölçümü | 24/24 nokta (PF/SF/ZF/CF/OF/AF + kaynak=0 hedef-korunumu) |
| PF iz-pinleri | SING 1 + MOB 2 = 3/3 (cmovp alınma/alınmama değer-düzeyi) |
| SF iz-pinleri | 7/7 (ödül: #450.948 bit31=1) |
| İsim deneyi | 22 senaryo: değer-değişikliği 0 etki · NUL +4.529 sapma (2 konum) |
| MOB baş emülasyonu | 546.899/546.899 gerçek · 0 çözümsüz sapma |
| MOB orta (V418-4a) | 426.142/426.142 — korundu |
| MOB kuyruk | 26.958/26.958 gerçek |
| API/rdtsc/fs/boşluk | 4 + 30 + 3 + 2 — tümü sınıflandırıldı |
| Kod-fark envanteri | 0x10be804f TEK (0x10623e4a yanlış-pozitif çıktı) |
| #12 iz-pini | #123.339→#123.341 rcl zinciri değer-düzeyi ✓ |
| #12b iz-pini | #161.892→#161.893 rcl zinciri ✓ |
| #12c iz-pini | #164.758→#164.760 setl ✓ |
| 4M determinizm | ilk 1M satır 0 fark · commit noktaları özdeş |
| Bölge 2-4 4M-iz doğrulama | crc+bas V418 envanteriyle birebir |
| NTDLL/K32/U32 imaj tohumu | MZ/e_lfanew/export + 3 stub adresi izle birebir |
| Regresyon (final) | MOB 426k: 426.142 ✓ · SING 207k: 207.766 + yazım 4.740 ✓ |

---

## DÜZELTMELER (bu tur)

1. **Motor #11:** BSF/BSR PF=0/SF=0 genellemesi (V418-#9'dan kalma) yanlıştı —
   QEMU bayrakları MANTIK-modeliyle KAYNAK üzerinden kurar. Ders: tanımsız-
   bölge ölçümleri TAM matrisle yapılmalı (eksik örnekleme "unicorn≠iz"
   yanılgısı üretir — Y321'in kökü tam buydu).
2. **Motor #12/#12b/#12c:** sayı-kenarı (efektif-0 döndürme, sayı=genişlik
   shift) bayrak semantiği Intel-okumasıyla QEMU ayrışıyordu — hedef izler
   olduğundan QEMU modeli esas alındı; üçü de iz-pinli.
3. **Y321 düzeltmesi:** iz-pin raporlamasında kaynak-değer yanlış okunmuştu
   (0x6da8 = ESP değeri; doğrusu 0x6b36 = EDI'daki dönüş adresi) — pin
   yorumu (H2 "16-bit kaynak paritesi" adayı) buna dayanıyordu; doğruları
   ölçülünce tek sağ kalan aday kaynak-DÜŞÜK-BAYT paritesi oldu.
4. **V420-3a ilk koşu hatası:** enjeksiyon sonrası değiştirilmemiş boşluklar
   doldurulmuyordu → yapay EIP sapması (A/B/E senaryolarında) — düzeltilince
   gerçek sonuç: değerler ölü. Ders: müdahale deneylerinde kontrol-yolların
   TÜM doldurma koşulları senaryodan bağımsız korunmalı.

---

## TAMAMLANMA ANALİZİ

| DLL | V419 | **V420** | Değişim |
|---|---|---|---|
| MOB | %80,7 | **%82,1** | VM-emülasyon 92→97 (tam-iz %100) · atıf 95→96 (bölge 5-16 + 4M) · statik üretim 87→88 (kod-fark envanteri tamam) |
| SING | %73,3 | **%74,2** | Atıf 96→97 (isim zinciri çözüldü) · çapraz emülasyon 85→87 (PF-pin emekli + mekanizma taşınması) |
| **GENEL (MOB %60 + SING %40)** | %77,4 | **%78,9** | +1,5 |

---

## TESLİMATLAR

- `DURUM_RAPORU_V420.md` (bu dosya) · `v420_kritik_bulgular.json` ·
  `v420_tamamlanma_analizi.json`
- Motor: `v380_motor.py` (#11 + #12/#12b/#12c — 13 düzeltme toplam)
- Ölçüm: `v420_2a_pfbsf_tarama.py/.json` (pin tarayıcı + 2 net pini) ·
  `v420_2b_unicorn_pf_olcum.py` · `v420_2c_bsfi_bayrak_modeli.py` ·
  `v420_2d_sing_pinfen.py` (10/10 hedefli pencere) · `v420_2e_sf_tarama.py/.json`
  (7 SF pini) · `v420_4b/4c/4d_rotasyon_olcum.py` (#12 matrisleri)
- Emülasyon: `v420_4a_mob_tamiz.py/.json` (1M tam-iz, mekanizmalı) ·
  `v420_3a_ad_degistirme.py/.json` (22 senaryo)
- İz-ufku: `v420_kosu_t2.sh` + `v420t2_*` (4M iz, 354 MB) ·
  `v420_6a_izufku_bolge.py/.json` · `v420_6b_bolge_tablo.py/.json`
- Kampanya: `v418_2c_ckpt_s{0,1}.jsonl` (98 birim) · `v420_2d_s{0,1}.log`
- Ağ: `v420_5a_indirme_dongusu.sh`
- `Yontemler.md` → **Y324-Y329** · `TotalGuided.md` → V420 bölümü

---

## SIRADAKİ ADIMLAR (V421 ÖNERİSİ)

1. **Kampanya sürdürme:** 2D motorla 2 shard — %1,72'den devam; ilk hit
   beklentisi ~3 (değişmedi).
2. **MOB 1M-4M emülasyonu:** v420t2 izi + v420_4a mekanizmaları — bölge 5-16
   üretim sitelerinin değer-düzeyi doğrulanması (okuma-olay ufku 3.33M;
   1M+ API/rdtsc yok — emülasyon-dostu).
3. **Bölge tablosunun derinleştirilmesi:** bölge 5-16 boyut yazımları (EIP-
   izleme dışı sınıf — izden ECX üretimi çıkarımı) + bölge-12'nin bölge-2
   yeniden-doğrulamasının anlamı (çatlak yeniden-imza mimarisi?).
4. **SING iz-ufku aynası:** MOB 4M başarısından sonra SING koşusunun da
   TRACE_MAX uzantısı (kapı #141.307.785 sonrası — post-OEP faza giriş).
5. **Orijinal dosya:** ağ 429 (6. tur) — liste hazır.
6. **İz-ufku 8M+:** bölge 16 commit 3.29M'de — 4M bütçe yine kesiyor;
   bölge 17+ için 8M koşu adayı (yazımlar 3.33M'de duruyor — öğütme fazı
   uzun).

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
