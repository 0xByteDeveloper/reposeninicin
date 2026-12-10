# DURUM RAPORU V411 — MOB TAM YAŞAM DÖNGÜSÜ İLK KEZ UÇTAN UCA · 197/197 BÖLGE + GÖMÜLÜ BEKLENEN-CRC KAPANDI · KASKAD = 2 SON VM-KOD KONTROLÜ · SING TANIMLAYICISI = BÖLGE LİSTESİ

**Tarih:** 5 Aralık 2026 · **Önceki:** V410 (GitHub 8a70e88..0aa630e)
**Hedef (kullanıcı V411 önerisi):** (1) motor-2/3 bölge listeleri + sonuç hedefleri
(CRCFETCH/CRCWRITE2); (2) beklenen-CRC envanteri — gömülü 32-bit ↔ 197 CRC çapraz
eşlemesi; (3) SING tanımlayıcı adayı semantiği; (4) dev bölgenin kesin sınırları;
(5) orijinal dosya insan-oturum hazırlığı.

---

## ÖZET

Dört koşu (v411k1 145M-bütçe→**doğal bitiş #128,178,817** + v411k2 29.45M +
v411k3 122.7M + v411s1 SING 5M — toplam 283.1M talimat) + statik dalgalar.
**Beş görevin tamamı kapandı.** Turun başlıkları:

**(A) MOB'İN TAM YAŞAM DÖNGÜSÜ İLK KEZ UÇTAN UCA (tarihi ilk):** v411k1'in
145M bütçesi hiç gerekmedi — emülasyon **#128,178,817'de kendiliğinden bitti**:
giriş → açılma → SVM → 197-bölge süpürme (#840k-#120.49M) → kaskad
(#120.5M-#128.18M, SONLU 7.69M talimat) → LoadLibraryA → **MessageBoxW "File
corrupted!" (#128,141,565)** → FreeLibrary → epilogue (`pop` ailesi + `popfd` +
`ret` @0x10b52517) → temiz çıkış. DLL'in emülasyondaki bütün hikâyesi artık tek
parça.

**(B) KASKAD = 2 SON VM-KOD KONTROLÜ (Görev 1 + V410 düzeltmesi):** CRCFETCH
kanalı [#120.4M+] kesin sayıyı verdi: kaskaz fazında **yalnızca İKİ motor
çağrısı** — M3: **[0x10719ff1, 0x1071a666) = 1.653 B** (retard1 VM-kod bölgesi)
→ sonuç 0x28381adf → **[0x2f7104]** (yazım EIP **0x1060b35b** `mov [edi],edx`);
M2: **[0x10b8281f, 0x10b82942) = 291 B** → 0xcbb5bcb2 → **[0x2f70f8]**
(**0x10700585** `mov [esi],edx`). Kalan 7.6M talimat = VM/İAT/ortam işi (İAT
turları, LoadLibraryA, GetProcessWindowStation/GetUserObjectInformationW
anti-sandbox sorguları, GetModuleFileNameW, IsWow64Process). V410'un "motor-2/3
baskın faz" resmi düzeltildi: motorlar fazın yalnızca **son 54k** talimatında.
Her iki bölgenin **statik CRC'si yakalanan sonuçla birebir** — formüller kapandı.

**(C) ÜÇ MOTORUN FORMÜLÜ STATİK KAPANDI:** CRC-32 standart master tablo
(yansıtılmış, poly 0xEDB88320) · **init=0** · **final = not (=^0xFFFFFFFF)** ·
motor başına maskeli tablo: M1 0x1075d7e0 (maske 0x23824eda, durum ECX, yazım
0x106141e9 [ebp]) · M2 0x10780a9c (0x3c791347, durum EDX, işaretçi EAX, sayaç
ECX) · M3 0x10572628 (0x6426319e, durum EDX, işaretçi ECX, sayaç EAX) · SING
0x10bc4210 (0x384a30e7, durum EAX). Tek-adım kanıtı: bölge-83'ün son okumasının
ECX'i + son bayt → bir güncelleme → yazım#83 değeri **0x8c001017 birebir**.
Boş-bölge değeri 0xffffffff = init⊕final — açıklaması çözüldü.

**(D) 197/197 BÖLGE + 197/197 GÖMÜLÜ BEKLENEN-CRC (Görev 2 KAPANDI):** Her
bölgenin [başlangıç, son) aralığı prep slot-yazımlarından bulundu ve
**CRC(statik/Runtime baytlar) == yazılan değer** ile kanıtlandı (192 statik + 5
PE-başlık parçası — 4'ü statik başlık, 1'i yükleyici-yamalı runtime başlık:
bölge-138 [0x1000010d, 0x10000290) imgfull dökümünden). **Toplam süpürülen:
7.011.992 bayt** (imajın %55,8'i). Boyut uçları: **1 bayt** (bölge-2
[0x10589791, 0x10589792)) ↔ **3.910.883 bayt** (bölge-84 dev). PE başlığı parça
parça süpürülüyor: DOS başlığı 28 B, PE imza+file-header 152 B, veri-sözlüğü
dilimleri 32/64 B. **Gömülü beklenen-CRC kalıbı GENELLEDİ:** 197/197 bölgede
değer, hesaplamadan ÖNCE yığına yazılıyor ([0x2f7a80] beklenen yuvası 194×,
[0x2f7b58] hazırlık 388×). **Zamanlama modeli kanıtlı:** bölge penceresi =
**35.750 (prep) + boyut×16 (motor) + ~3.800 (sarmalama)** — 191 bölgede ortanca
hata **%0,03** (tamamı <%1) → erken yazım motor-başlamadan → değer tanımlayıcı
akışından geliyor = GÖMÜLÜ. Karşılaştırma mekanizması da görüldü: yazımdan ~24
talimat sonra [0x2f7b58]@**0x105f1b25** okunur, [0x2f7a80]@**0x106b6122** +
**0x10bf92a1** okunur — eşit → sonraki bölge.

**(E) DEV BÖLGE TAM KAPANDI (Görev 4): [0x1078a33b, 0x10b4501e) = 3.910.883 B.**
Başlangıç = yazım#83 (#29,322,267) sonrası İLK M1 veri-okuması (#29,361,761 @
0x1078a33b; kesintisiz +1 yürüyüş 5514/5514; 16,0 insn/bayt); bitiş =
eax@yazım#84 = 0x10b4501e. **Statik CRC = 0x389ecd08 = yazım#84 birebir.**
V410'un "~4,17M bayt" tahmini ve "0x10749c6d başlangıç adayı" düzeltildi.
M1'in maskeli tablosu da kesinleşti: **0x1075d7e0** (okuma adreslerinden idx
0-255 görüldü — "üçüncü anahtar tablosu" = M1'in CRC tablosuymuş).

**(F) SING TANIMLAYICI ADAYI = BÖLGE TANIMLAYICI AKIŞI (Görev 3 KAPANDI):**
[0x10ae344f, 0x10ae35d1) 76-77 (dword,byte) çifti **anahtar çizelgesi DEĞİL —
bölge listesi**. Kanıt zinciri: (a) blok statikte şifreli (dword imaj-içi 0/77);
(b) aday adresi geçişlerde akış işaretçisi olarak slota yazılır; (c) geçiş
slot-yazımlarındaki imaj adresleri **kapı-okuyucunun (0x106ff6a6) süpürdüğü
bölge başlangıçlarıyla birebir eşleşiyor** (0x10509888, 0x10bc2638/2660/26b0);
(d) geçişlerde (başl,son) çiftleri görülür (0x1054da6b→0x1054dd55 = 746 B,
0x10a9de17→0x10a9e225 = 1038 B, 0x1077d027→0x1077d461 = 1082 B). SING
süpürmesi (5M pencere): **16 kesintisiz bölge = 226.347 bayt** — tam liste
V412'de uzun koşuyla. SING motoru aileye katıldı: okuyucu 0x1076e177, tablo
0x10bc4210, maske 0x384a30e7.

**(G) AŞAĞI-YÜRÜYEN ŞİFRELİ PARAMETRE LİSTESİ (kaskad orkestrasyonu):** Motor
çıkış yolları çözüldü — M2: sonuç [esi] + `lea edi,[edi-4]` + `mov ecx,[edi]` +
`xor ecx,ebx`; M3: sonuç [edi] + `lea esi,[esi-4]` + `mov ecx,[esi]` +
`xor ecx,ebx`. Her motor kendi liste-anahtarıyla çalışır: süpürme
EBX=0xef340745 (197 yazımda sabit) · M2 EBX=0x24e40777 · M3 EBX=0xf3faa6e0.
SING'in aşağı-yürüyen akışıyla aynı aile deseni — çapraz-DLL mimari yasası.

**(H) "File corrupted!" KAPISI — TAM ZAMAN + METİN:** #128,141,565'te MessageBoxW:
*"File corrupted! This program has been manipulated and maybe it's infected by a
Virus or cracked. This file won't work anymore."* (MB_OK, text 0x2f792c, caption
0x2f711c). Süpürme 197/197 geçtiği ve M2/M3 hesapları statik-birebir olduğu
halde mesaj çıkıyor → **başarısız olan kontrol süpürme-dışı bir doğrulama**
(adaylar: LoadLibraryA sahte modülü 0x77a00000, GetModuleFileNameW emüle yolu,
GetUserObjectInformationW yanıtı, M2/M3 beklenen-değerleri) — V412 sorusu.

**(İ) ORİJİNAL DOSYA (Görev 5 — hazırlık):** Joe Sandbox 1413717 CF-duvarlı
teyit (executive rapor URL kalıbı bulundu); elitepvpers/UC/metin2hub sayfaları
CF + oturum duvarlı; bazaar/VT aramalarında hash yok → **insan-oturum hedef
listesi kesinleşti** (Joe Sandbox raporu + metin2resources kaydı → Δk).

---

## KANIT TABLOSU

| Test | Sonuç |
|---|---|
| Doğal bitiş (bütçe 145M > gerçekleşen 128.18M) | **#128,178,817 · epilogue + ret · crash=None** |
| M2/M3 bölge statik CRC ↔ yakalanan sonuç | **0xcbb5bcb2 ✓ · 0x28381adf ✓ (birebir)** |
| M1 formül tek-adım (bölge-83 kapanışı) | **ECX+son bayt → 0x8c001017 ✓** |
| Dev bölge statik CRC ↔ yazım#84 | **0x389ecd08 ✓** |
| Bölge-1 statik CRC ↔ gömülü beklenen | **0xba42e463 ✓** |
| Bölge envanteri [başl,son) CRC-kanıtlı | **197/197** (192 statik + 5 başlık) |
| Gömülü beklenen-CRC erken yazımı | **197/197** |
| Zamanlama modeli 35.750+16×B+3.800 | **191 bölge ortanca hata %0,03 (tamamı <%1)** |
| Determinizm k2↔k1/k3 (83 ortak yazım) | **83/83 birebir** |
| SING bölge-başı ↔ geçiş slot-yazımı | **4/4 birebir** (0x10509888, 0x10bc2638/60/b0) |
| M1 tablo tabanı (okuma adreslerinden) | **0x1075d7e0, idx 0-255 ✓** |

---

## DÜZELTMELER (bu tur)

1. **V410 "süpürme-sonrası = 3-motor baskın kaskad"** → motorlar yalnızca fazın
   son 54k talimatında (2 çağrı); önce 7.6M talimat VM/İAT/ortam işi.
2. **V410 dev bölge "~4.17M bayt" + "0x10749c6d adayı"** → **3.910.883 B**,
   başlangıç **0x1078a33b** (her ikisi CRC-birebir kanıtlı).
3. **Bu turun ilk statik denemeleri neden başarısızdı** → VA→dosya-ofset
   bölüm-eşlemesi hatası (UNPACKED dökümler RAW düzende) — düzeltildi; disasm
   artık çalışma-zamanıyla birebir.
4. **"0xffffffff = boş bölge"** → init(0)⊕final(NOT) değeri; bölge-6 gerçek
   8-bayt bölge [0x10c002a0, 0x10c002a8).
5. **v410k3'ün 128.1M'de durması** → bütçe kesintisi değil, doğal bitişe ~63k
   kalmıştı; k1 bitişi #128,178,817'de tamamladı.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V410 | V411 |
|---|---|---|
| Süpürme bölge envanteri | 197 yazım, aralıklar bilinmiyor | **197/197 [başl,son) + boyut + CRC-kanıtlı; 7.011.992 B** |
| Beklenen-CRC | yalnız bölge-1 (S15 kalıbı) | **197/197 gömülü + zamanlama-kanıtlı + karşılaştırma EIP'leri** |
| Süpürme-sonrası faz | "3-motor kaskad" (belirsiz) | **SONLU 7.69M insn: VM/İAT/ortam + 2 VM-kod kontrolü + File-corrupted + doğal bitiş** |
| Motor formülleri | tablo⊕maske ailesi | **init=0 + final NOT + statik birebir (M1/M2/M3/SING)** |
| Dev bölge | ~4.17M bayt tahmini | **[0x1078a33b, 0x10b4501e) = 3.910.883 B, CRC-birebir** |
| SING tanımlayıcı | aday | **bölge tanımlayıcı akışı (kanıtlı) + 16-bölge haritası + motor ailede** |
| Yaşam döngüsü | bütçe-kesintili | **uçtan uca doğal bitiş (#128,178,817)** |

**Anlayış payı:** MOB **~%99,999+** (kalan: M2/M3 parametre-liste girdi yerleşimi,
File-corrupted tetikleyicisinin kimliği, 0x1db0/0x1db1) · SING **~%99,5+**
(kalan: 5M-öncesi tam bölge listesi, liste şifresinin tam çözümü, k_design).

---

## TESLİMATLAR

- `DURUM_RAPORU_V411.md` (bu dosya) · `v411_kritik_bulgular.json` ·
  `v411_gorev_ciktilari.json` · `v411_bolge_envanteri.json` (197 satır: insn,
  crc, başl, son, boyut, erken-yazımlar) · `v411_sing_bolge_semantigi.json`
- Emülatör çıktıları: work/v393 (v411k1 + v411k2 + v411k3 + v411s1 — CRCFETCH/
  YAZP/IMGDUMPFULL/son_yazma/ring)
- Betikler: v411_0a-0e (hipotez/PE/disasm) · v411_1a-1d (dev başlangıç, motor
  kapanışı, doğru eşleme, kaskad haritası) · v411_2a (beklenen-CRC envanteri) ·
  v411_3a-3e (SING statik/geçiş/bölge/JSON) · v411_5 (JSON) · koşular:
  v411_kosu_k1/k2/k3/s1.sh
- `Yontemler.md` → **Y263-Y268** · `TotalGuided.md` → V411 bölümü

---

## SIRADAKİ ADIMLAR (V412 ÖNERİSİ)

1. **File-corrupted tetikleyicisi:** süpürme-dışı hangi kontrol başarısız?
   (YAZP/son_okuma penceresi #128.12M-#128.14M + LoadLibraryA sahte modülü +
   GetModuleFileNameW yanıtı — bypass = gerçek OEP-sonrası fazın açılması).
2. **M2/M3 parametre-liste yerleşimi:** şifreli listelerin (xor EBX) girdi
   formatı — kaç girdi, hangi sıra; liste tükenince ne olur (kaskad-sonrası
   dallanma).
3. **SING tam bölge listesi:** uzun SING koşusu (bütçe 30M+) — 16+ bölgenin
   tamamı + ikinci aday 0x10603f6a+ (328 çift) listesiyle birleşme.
4. **Tanımlayıcı akışının şifre çözümü:** MOB [0x106f10dc+) 201 çift / SING 76
   çift — VM dilinin (bayt,dword) operasyon şifresi → bölge listesi +
   beklenen-CRC'lerin DOSYADAN statik çıkarımı (artık 197 değerin hepsi
   çalışma-zamanında doğrulandı — statik üretim son adım).
5. **Orijinal dosya (insan oturumu):** Joe Sandbox 1413717 + metin2resources →
   Δk tam bayt-atfı.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
