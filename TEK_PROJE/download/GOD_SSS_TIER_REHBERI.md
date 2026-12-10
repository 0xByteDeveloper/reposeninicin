# GOD_SSS_TIER_REHBERI — VMProtect 3.9.4 Evrensel Çözücü Rehberi

**Sürüm:** 1.1 (V479, 2026-12-11) · **Sahip:** vmp394 araç ekibi · **Durum:** CANLI
**Kapsam:** "GOD SSS TIER"ın tanımı, bugünkü güç envanteri, metrik sistemi,
MVP'ye kalan mesafe ve halka-yol haritası. Bu belge DEV_PROJECT_GUIDE.md'nin
strateji katmanıdır; teknik çekirdek orada (§5), kanıt zinciri orada (§4).

---

## 0) GOD_SSS TIER NEDİR? — TANIM (dört-a testi)

Bir VMP 3.9.4 korumalı ikilide **GOD SSS TIER** = şu dört ölçütün TAMAMI:

| # | Ölçüt | Tanım | Bugünkü durum |
|---|---|---|---|
| a | **Herhangi dosya** | Aile içi (MOB/SING) değil, aile DIŞI dosya da (IMGUIM kanıtı V471+) | ✅ 5 profil matriste |
| b | **Referanssız** | Özgün dosya üretim yolunda ASLA okunmaz (Y458); kabul ölçümünde okunur | ✅ kural araçta |
| c | **Tam statik unpack** | tespit → LZMA → bölüm → import → OEP → koçan geri-yazım → meta-veri | ✅ .text %99,993 (V477) · import isimleri %94,5 referanssız · **.idata+TLS+çerez yeniden-inşası (V479): 168/168 %100 kabul — v3** |
| d | **Devirt** | VM bayt-kodunun yerel koda geri çevrilmesi (handler yasaları + serim) | ◐ tohum %100 · ad-bağlama ✅ · tam fonksiyon-devirt kalan |

**MVP eşiği:** a+b+c tam · d ≥ tohum+bağlama düzeyi · testli · tek-komut.

---

## 1) KATMAN MERDİVENİ — ÇÖZÜM HATTI (tek komut: `python -m vmp394`)

```
L0    TESPİ        yapısal imza S1-S5 + skor → VMProtect 3.9.4 teşhisi
      ↓            SÜRE: saniyeler
L0.5  PROFİL       parmak izi: MOB / SING / SING2 / IMGUIM / (yeni dosya?)
      ↓            EP bölümü · LZMA konumu · RSZ=0 deseni · IAT düzeni
L1    LZMA         FORMAT_RAW 5-adım reçete (dosyadan dosyaya değişmez)
      ↓
L2    BÖLÜM+OEP    bölüm malzemeleştirme + OEP imza taraması + Y456 ayırtıcı
      ↓            ÇIKTI: FULLUNPACK (kopyasız — Y458)
L2.5  İMPORT       Ö65-Ö78: kayıt dizisi + konumsal-XOR isim şifresi
      ↓            (V477: 266 girdi referanssız · bağlama %94,5)
L3    TOHUM        VIP=RETADDR+1 · dispatch protokolü · evrim sınırları
      ↓            MOB 2.822 / SING 2.106 / SING2 2.719 / IMGUIM ölçümü
L4    DEVIRT       emülatör (x86-32 alt-küme, 24 test) + çoklu-yol izleme
      ↓            referanslı: bayt-özdeş ✅ · referanssız: koçan↔API ADI ✅ (V477)
L5    KAPSÜL       karşı-üretim: 5 ayar × 7 kabul testi — öğrendiğini
                   YENİDEN ÜRETEBİLİR kanıt (bayt-özdeş altın sha256)
```

**Zaman cetveli:** saniyeler (L0-L0.5) · dakikalar (L1-L2.5) · saatler (L3-L4).

---

## 2) BU OTURUMDA AÇILAN KAPI — H4-2b (V477, Ö69-Ö78)

**Soru:** koçan (import çağrı stub'ı) hangi API'yi çağırıyor — özgün dosya
OLMAKADAN?

**Zincir (hepsi paketli dosyadan okundu):**

1. **Ö69 — Deterministik okuma kestirimi:** her koçan stub'ı 4 farklı
   rastgele-çağıran ortamıyla koşulur; koşular-arası KESİŞİM okumaları =
   gerçek yol (junk okumaları çağıran-yazmaç-aritmetiğinden türediği için
   koşular arası değişir). Sonuç: her stub tam 1 adet .Okv tablo okuması
   yapar.
2. **Y460/Kanun:** aynı API'nin tüm stub kopyaları AYNI .Okv adresinden
   AYNI 4-bayt V değerini okur (MessageBoxA'nın 9 kopyası → 0x445b9f…
   0x6a6fdd → 0x9899a98a). V = API-başına kimlik.
3. **Ö71 — Terminal-duyarlılık:** V'nin 32 biti tek tek çevrilir; terminal
   hedefi T = V + K_junk + sabit (toplama-deseni kanıtı — lea
   edi,[edi+ecx+imm32]). Yükleme-zamanında .Okv[T] yaması = API adresi.
4. **Ö75 — Kayıt dizisi:** .]9M içinde 12-bayt adımlı üçlü dizisi:
   `[DLL-grup-başlığı RVA][isim-blob RVA][.Okv-T RVA]` — ~660 kayıt;
   T çapaları buraya işaret eder.
5. **Ö76 — İsim şifresi:** isim-blob = **isim ⊕ K(i)** — dosya-başı sabit
   KONUMSAL anahtar-akışı. Kanıt: MessageBoxA ve MessageBoxW şifreli önekleri
   ilk 10 baytta ÖZDEŞ ("MessageBox"), 11. baytta ayrışır ('A'/'W').
6. **Y464 — Referanssız K önyüklemesi:** paketli dosyanın KENDİ düzmetin
   isimleri (.]9M'deki 18 DLL adı + hint/name kayıtları + .Okv'deki CRT
   grubu) × kayıt blob'ları → ≥2-farklı-isim VE ≥2-farklı-blob çapraz
   desteğiyle K[0..11] kanıtlanır; çapa-oylaması K'yı 33'e, istatistiksel
   kuyruk uzatması 39'a taşır. **Özgün dosya HİÇ kullanılmaz.**
7. **Ö78 — e8-atıf düzeltmesi (ölçüm hatası bulundu):** koçan e8'i
   ff-konumunun +1'indedir (push+call); eski ±16 pencere KOMŞU koçanlara
   atıf çalıyordu → düzeltilmiş referansla nihai ölçüm.

**SONUÇLAR:**

| Ölçüm | Değer |
|---|---|
| Koçan↔API ad bağlama — REFERANSSIZ üretim | **%94,5** (205/217 · kabul ≥%90 ✅) |
| Koçan↔API ad bağlama — tam-K doğrulamasıyla | **%99,5** (216/217; kalan 1 kayıt kuyruk-uzatma diziplininde) |
| Referanssız import tablosu | **266 girdi** (dll!api — DLL grubu başlıkları dahil: d3d11, USER32, GDI32, SHELL32, IMM32, dwmapi, MSVCP140, VCRUNTIME140, api-ms-win-crt-×9…) |
| FULLUNPACK v2 .text | fark 2284 → **53 bayt** (%0,007) |
| K evrenselliği | K DOSYA-BAŞINA özgüdür (MOB/SING/SING2 ile eşleşmez) — ama önyükleme zinciri dosya-başına çalışır |

**Dürüst kalamlar:**
- K kuyruğu (konum 33+) istatistiksel uzatmada tek-başına %100 kesin değil —
  çapa desteği uzun isimlerde seyreldiğinden kalan 12 stub tek API ailesinde
  (_invalid_parameter_noinfo_noreturn, 34 karakter) kesildi.
- .text'in kalan 53 baytı: 13 küçük bölge — düz-e8 (push'suz) VM girişleri;
  L4-devirt halkası.
- FULLUNPACK çalıştırılabilirliği: .rdata meta-veri sıyırması (Y457: DEBUG/
  PDB · TLS · safe-SEH) yeniden-kurulum bekler.

---

## 3) METRİK SİSTEMİ M1-M12 — BUGÜNKÜ DEĞERLER

| # | Metrik | Değer | V476 → V477 |
|---|---|---|---|
| M1 | Yöntem kataloğu | **464/464 %100** (V479: +Y467-Y473) | +7 |
| M2 | Tespit | 7/7 (2 TP 5/5 · 2 ACILMIS · 3 negatif) | ✅ |
| M3 | Profil matrisi | 5/5 örnek × aşama uyumu | ✅ |
| M4 | Altın karşı-üretim | 2/2 ayar bayt-özdeş (5×7 kabul) | ✅ |
| M5 | Çift-doğrulama | IMGUIM veri bölümleri bayt-özdeş + CRT 32/32 | ✅ |
| M6 | Tohum | MOB/SING %100 · SING2 2.719 · IMGUIM ölçümü | ✅ |
| M7 | L4-referanslı | .text bayt-özdeş 752128/752128 | ✅ |
| M8 | L4-referanssız 6 halka | **5,5/6 (~%92)** — envanter·anatomi·isim·emülatör·kimlik ✅ + **API-ad ✅ (%94,5)** · tam-devirt ◐ | +1 |
| — | *(V479 eki: H4-2c .idata inşası ayrı cephe — 163/168 referanssız · %100 kabul · 17 test)* | | |
| M9 | Kapsül testleri | 5 ayar × 7 | ✅ |
| M10 | Birim testleri | **163/163** (V479: +17 idata) | ✅ |
| M11 | Çapraz-tutarlılık | rehber↔kb↔kod üçlü-denetim | ✅ |
| M12 | Sürüm ekseni | 2/12 (dış örnek — kullanıcı girdisi) | ◐ |
| — | **Ağırlıklı genel** | **~%95** (V479) | +1 |

**Ağırlıklı genel V475 ~%91 → V476 ~%92 → V477 ~%94 → V479 ~%95**
(H4-2c dilim-1: .idata+TLS+çerez — açık 6,5→5,15 puan).

---

## 4) MVP'YE KALAN MESAFE — HONEST GAP LİSTESİ

| Halka | Durum | Engel | Tahmini ağırlık |
|---|---|---|---|
| K-kuyruğu %100 | ◐→**◐✓** | **Y467 (V479): K[33/34] düzeltildi, K→43 B** — kalan 5 boşluk ismi (.idata isim-tablosu şifresi) | ~0,2 puan |
| FULLUNPACK çalıştırılabilirlik | ⬜→**◐✓ dilim-1** | **V479: .idata 168/168 %100 + TLS + çerez kuruldu (v3)** — kalan: gerçek yükleyici testi (insan) + dilim-2 (MOB/SING/SING2) + .rsrc | ~0,45 puan |
| Düz-e8 devirt (kalan 53 bayt .text) | ⬜ | L4 referanssız fonksiyon-devirt | ~1 puan |
| MOB/SING handler-düzeyi tam devirt | ◐ | tohum %100; kalan VM bölümlerinin serimi | ~2 puan |
| universalAllver | 2/12 | DIŞ ÖRNEK GİRDİSİ (kullanıcı) — bizim elimizde değil | ~1 puan |
| SING2 .data string tablosu (0x75c000+) | ⬜ | Y42-emülatör kampanyası (kod-referansı hesaplanmış — VM-içi) | ~0,5 puan |

**MVP eşiğine kalan: ~5,15 puan** (universalAllver ~1 dışsal; insan
oturumu ~0,45; saf teknik kalan ~3,7: düz-e8 1 + MOB/SING tam devirt 2 +
SING2 string 0,5 + K-boşluk 0,2 + dilim-2 profilleri).

---

## 5) ARACIN KULLANIMI (tek-komut)

```bash
# Teşhis + parmak izi (saniyeler)
python -m vmp394 tespit hedef.dll

# Tam statik unpack (dakikalar) — FULLUNPACK üretir
python -m vmp394 coz hedef.dll --cikti ACILMIS/

# Referanslı mod (özgün varsa — yalnız ölçüm/geri-yazım)
python -m vmp394 coz hedef.vmp.exe --referans hedef.exe

# İmport çözümü (V477 halkası): kayıt dizisi + K önyükleme
python scripts/v477_13_referanssiz_onyukleme.py   # K + isim tablosu
python scripts/v477_14_fullunpack_v2.py           # .text geri-yazım

# Test paketi
python -m pytest tests/ -q
```

**Kanıt ilkesi:** her çıktı `out/<sha256>/` kum havuzına; her alan `kanit:`
referansı taşır (Y-no + V-rapor + ham ofset). Girdi dosyası salt-okur.

---

## 6) YOL HARİTASI — SONRAKİ HALKALAR (öncelik sırasıyla)

1. **H4-2c — DİLİM-1 ✅ (V479, asama_idata.py):** .idata descriptor/
   hint-name/OFT/IAT yeniden-inşası (163/168 referanssız · 168/168 kabul
   %100) + TLS (Y471) + çerez (Y472) → FULLUNPACK_v3. Kalan: gerçek
   yükleyici testi (insan oturumu — tek onaylık) + dilim-2 profiller +
   .idata isim-tablosu şifresi (5 boşluk ismi).
2. **K-kuyruğu %100:** kayıt-içi NUL-yapı kısıtıyla kuyruk uzatmasının
   kesinleştirilmesi (tek belirsiz aile: 34+ karakter isimler).
3. **Düz-e8 devirt (H5):** push'suz VM girişlerinin serimi — kalan
   53 bayt .text.
4. **SING2 .data string kampanyası (Y42-uyarlaması):** 0x75c000+ string
   tablosunun stub-emülatörüyle çözümü (kullanıcının .data:1075CD0E
   sorusu — bu tablo henüz ÇÖZÜLMEDİ, dürüst kayıt).
5. **universalAllver:** 10 dış örnek (kullanıcı girdisi) × 12 aşama.
6. **MOB/SING tam fonksiyon-devirt** (İ6 serilerinin ötesi).

---

## 7) GÜVENİLİRLİK BEYANI

Bu rehberdeki her sayı ya (a) bu oturumda yeniden ölçüldü (bağlama %94,5 /
%99,5 · .text 53 bayt · 266 import girdisi) ya da (b) test paketiyle
korunan önceki kanıtlara atıf yapar (134/134 · 457/457 katalog). "Çözüldü"
her cümle TANIMLI KAPSAMLA okunmalıdır (V476 §3 dersinin devamı): GOD SSS
TIER'ın dört-a ölçütünde a-b-c tam, d kısmi — ve bu rehber kalanları
saklamaz, §4'te listeler.
