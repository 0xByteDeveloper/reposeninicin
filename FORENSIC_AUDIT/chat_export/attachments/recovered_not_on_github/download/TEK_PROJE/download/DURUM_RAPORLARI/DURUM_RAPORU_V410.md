# DURUM RAPORU V410 — SÜPÜRME 197 BÖLGEDE KAPANDI · 3-MOTOR BÜTÜNLÜK KASKADI · LEHÇE-BaĞIMSIZ GRAMER (1.475 ADIM) · SING SLOT HARİTASI DÜZELTİLDİ

**Tarih:** 5 Aralık 2026 · **Önceki:** V409 (commit 8a70e88)
**Hedef (kullanıcı talimatı — "full devam"):** (1) 13 alt-programın iş-anlamları
(slot+çerçeve etki matrisi, S2==S4 şablon testi); (2) bölge-161-sonrası tüketici
(budget ~45M — süpürme bitince VM ne yapar?); (3) SING akış-semantiği segment-segment
+ SING tanımlayıcı-akışı arayışı; (4) orijinal dosya (insan oturumu hazırlığı).

---

## ÖZET

Üç koşu (v410k1 120M + v410k2 45M + v410k3 128.1M — toplam 293M talimat emülasyonu)
+ iki statik dalga + iz-yeniden madenciliği. Turun altı başlığı:

**(A) "161 BÖLGE" BÜTÇE ARTEFAKTIYDI — SÜPÜRME 197 BÖLGEDE BİTER (Görev 2):**
v408k2'nin 113M bütçesi yazım #161'de (#112.87M) kesildi; v410k1 (120M) 193,
v410k3 (128.1M) **197 yazım** yakaladı — son yazım **#120,489,889**, ardından
**7.6M talimatta SIFIR yazım**. İlk 161 EAX değeri üç koşuda birebir (determinizm
%100). Tanımlayıcı-akışı [0x106f10dc+) = 1.009 B = 201 (bayt,dword) çifti; 197 = 1
(S15'in slot-yazımı) + ~196 tanımlayıcı (+5 fazlalık). Kullanıcının "süpürme ≈#42M
biter" önermesi düzeltildi: gerçek son **#120.49M**.

**(B) "62.6M BOŞLUK" = TEK DEV CRC BÖLGESİ (~4.17 MEGABAYT):** Yazım#83
(#29,322,267) → #84 (#91,935,894) arası boşluk boş DEĞİL: v410k2'nin halkası
(bütçe 45M — koşu boşluğun ortasında bitti) motor-1'i kesintisiz çalışırken
yakaladı. 62.6M talimat ÷ 15 talimat/bayt ≈ 4.17M bayt — retard1 içinde tek-pass
dev bütünlük bölgesi. EAX @#45M = 0x10878d29 (retard1 içi, ilerliyor); sayfa
sayacı 0x1075d000 = 2.58M okuma (#45M'de) — üç bağımsız kanıt tutarlı.

**(C) SÜPÜRME-SONRASI FAZ = ÇOKLU-MOTOR BÜTÜNLÜK KASKADI (Görev 2'nin cevabı):**
#120.49M'den sonra VM: (a) **IAT patlamaları** — #110.16M (24 ardışık IAT slotu),
**#120,550,757 LoadLibraryA slotu**, #127.48M, #128.03M; (b) **MOTOR-2**: tablo
0x10780a9c, maske 0x3c791347; (c) **MOTOR-3** (#128M'de baskın döngü, halkada
1.653 tur): tablo 0x10572628, maske 0x6426319e, veri [ecx] ileri + eax geri-sayaç
— motor varyasyonu. **ÜÇ MOTOR DA AYNI MASTER TABLO**: S[0] yasası üçünde de
doğrulandı (tablo[0] = maske birebir); motor-2 = master⊕0x3c791347, motor-3 =
master⊕0x6426319e (tablo1⊕tablo3 = 0x47a47f44, tüm girdilerde sabit).

**(D) LEHÇE-BAĞIMSIZ GRAMER — 1.475 ADIM (Görev 1):** V409'un grameri yalnız ana
lehçeyi yakalıyordu; S0/S5/S14 tamamen, S3/S8'in bir kısmı kayıptı. Keşif:
**yazmaç-rol dönüşümü** (S0/S5: EBP=AKIŞ işaretçisi, ESI=çerçeve, ECX=değer,
EDI=zincir; S14: EDI=akış, ESI=akümülatör). Genel sinyal: **`xor ebx,REG`
anahtar-güncellemesi = çözülmüş değerin evrensel taşıyıcısı** (17 formül
ailesinin tamamında ortak). Sonuç: S0 (69) + S5 (76) + S14 (64) + S3 (64/29) +
S8 (40/22) kurtarıldı → **1.475 adım** (V409: 1.103). Yerleşik doğrulama: ana
lehçe 15/16 segment birebir; S2/S4 63 adım (V409 61 eksikti — haritayla şimdi
birebir). **V409'un "S3/S8 slot-yazım YOK" düzeltmesi:** gramer artefaktı —
22 segmentin TAMAMI slot yazıyor.

**(E) İŞ-ANLAMLARI: ÇAĞRI-ÇERÇEVESİ KURUCULARI (Görev 1'in cevabı):** 13
alt-programın ortak işi = **16-slot argüman alanı [esp+0..0x40] kurmak**:
protokol sabitleri + yığın tampon işaretçileri + imaj adresleri + hesaplanan
değerler. Kanıtlı vakalar: **S13 = CRC-geçit çağrı hazırlığı** — slot5+slot0 ←
**0x93c = 2364 = geçit uzunluğu BİREBİR**, slot10 ← BASE 0x10000000, slot6 ←
0x10747efb (geçit adresi), geçit sonrası slot15 ← 0x835c2f9b (sonuç); **S15 =
bölge-1 çağrı hazırlığı** — SON adımı slot15 ← **0x105d9984 = bölge-1
başlangıcı** (süpürme başlangıcından 174 talimat önce) ve slot7 ←
**0xba42e463 = bölge-1'in hesaplanan CRC'si HESAPTAN ÖNCE yazılmış = GÖMÜLÜ
BEKLENEN-CRC**. **S2==S4 ÇÜRÜTÜLDÜ:** statik gövdeler 302/315 bayt farklı,
dec_bayt 0/61, slot dizileri farklı — yalnız uzunluk-sınıfı örtüşmesi. Doğru
şablon yasası: **çift-geçiş aileleri (S1a/S1b, S6a/S6b, S12a/S12b) = aynı
çözüm-akışı + aynı slot-dizisi + FARKLI değerler → "AYNI PROGRAM, FARKLI VERİ"**
(çerçeve içeriği geçişler arası değişiyor).

**(F) SING SLOT HARİTASI DÜZELTİLDİ + TANIMLAYICI ADAYI (Görev 3):** V409'un
SING slot-rol tablosu hatalıydı (çıkarıcı her yazımda indeks=EAX kaydetmiş —
indeks yazmacı lehçeye göre değişir → 3.025/3.725 kayıt çöp indeksli).
Düzeltilmiş çıkarım: **3.725/3.725 yazım 16-slot alanında**, değerler MOB
sözlüğü (0x2×655, 0x6×533, 0x86×309, 0x82×276, 0x2f7fc4×106, 0x200800a×74,
0x1db1×60); her slot 181-302 yazım (MOB 29-108) — aynı mimari 4 kat yoğun.
**SING tanımlayıcı-akışı ADAYI:** [0x10ae344f, 0x10ae35d1) = 380 B = **76
(dword,byte) çifti**, izde **3 tam geçiş** (#446k-559k, #895k-899k, #1.37M-1.45M)
2424-geçidi ve 83K-geçitle iç içe; ikinci aday 0x10603f6a+ (328 çift). SING akış
yönü: **(dword@A, byte@A+4) AŞAĞI yürüyen** — MOB'un (bayt,dword) yukarı
düzeninin aynası. Kesin semantiği V411'e kaldı.

**(G) ORİJİNAL DOSYA (Görev 4):** YENİ kaynak: **Joe Sandbox analizi 1413717 =
metin2-mobware-v3.dll** (CF duvarı — insan-oturum hedef listesine eklendi;
sandbox raporları SHA256 + davranış + bazen örnek erişimi içerir). Yazar ".back"
elitepvpers 5149223 sayfa 22/58/88'de yeniden doğrulandı. metin2hub 3096
"MOBWARE UPDATED - ONLY GAMEFORGE": Auto Login, Auto Revive, WaitHack'e Hit
Players/Stones + kontrol (CF duvarı). Tüm indirmeler insan-oturumu gerektiriyor.

---

## KANIT TABLOSU

| Test | Sonuç |
|---|---|
| Determinizm ilk-161 EAX (v408k2↔v410k1↔v410k3) | **161/161 %100 (üç koşu)** |
| CRC yazımı k1↔k3 (193 ortak kayıt) | **193/193 birebir** |
| Süpürme sonu (son yazım sonrası sıfır) | **#120,489,889 + 7.6M talimat sıfır** |
| S[0] yasası 3 motorda | **tablo[0]=maske: 0x23824eda/0x3c791347/0x6426319e ✓** |
| Tablo türetme (motor-3) | **tablo1⊕tablo3 = 0x47a47f44 tüm girdilerde sabit** |
| Genel gramer doğrulaması | **15/16 ana-lehçe segment birebir; S2/S4 63=harita** |
| S15 beklenen-CRC gömülü | **slot7←0xba42e463 == bölge-1 hesaplanan CRC (birebir)** |
| S13 geçit-uzunluğu | **slot5+slot0←0x93c == 2364 B (birebir)** |
| SING slot düzeltmesi | **3.725/3.725 → 16-slot alanı (V409: 700/3.725)** |

---

## GÖREV 2 AYRINTISI — SÜPÜRME ZAMAN ÇİZELGESİ (v410_supurme_zaman_cizelgesi.json)

| Faz | insn | Olay |
|---|---|---|
| Süpürme bölge-1 | #840,757 | ilk yazım (S15'in hazırlığından 284k sonra) |
| Ara-1 | #18.16M-#26.06M | 7.9M insn yazımsız (yazım#71→#72) |
| DEV BÖLGE | #29.32M-#91.94M | 62.6M insn = ~4.17M bayt tek-pass CRC (motor-1) |
| Süpürme-2 bloğu | #91.94M-#120.49M | yazım#84-#197 (114 bölge) |
| **SÜPÜRME SONU** | **#120,489,889** | **197. ve son yazım** |
| Kaskad başlangıcı | #120,550,757 | IAT LoadLibraryA slotu okunur |
| Motor-2/3 fazı | #120.5M-#128.1M+ | IAT patlamaları + iki yeni motor (iz sonu) |

## GÖREV 1 AYRINTISI — ETKİ MATRİSİ ÖZETİ (1.475 adım / 22 segment)

Tüm segmentler: SABİT ağırlıklı + PROTOKOL + YIĞIN + İMAJ + 1DB0 karışımı
(tam tablo v410_gorev_ciktilari.json + work/v392/v410_1f_etki_matrisi_tam.json).
Slot-rol tutarlılığı: 16 slotun tamamı çok-sınıflı (protokol/yığın/sabit
taşıyor — sabit-yuva mimarisi değil, argüman-sırası mimarisi). İmaj adresleri
slotlara yazılanlar: bölge-1 başlangıcı, geçit adresi, akış bölgeleri (ör.
0x10749c6d adayı — dev bölge başlangıcı için güçlü aday).

---

## DÜZELTMELER (bu tur)

1. **"161 CRC bölgesi" (V407-V409)** → bütçe artefaktı; gerçek sayı **197**
   (son yazım #120,489,889; 128.1M bütçede doğrulandı).
2. **"S2==S4 aynı program" (V409 B1)** → çürütüldü: farklı bayt/çözüm/slot
   dizileri; yalnız uzunluk-sınıfı (63+29 çift) örtüşmesi.
3. **"S3/S8 slot-yazım YOK" (V409 akış tablosu)** → gramer artefaktı; S3=35,
   S8=22 slot yazımı var.
4. **SING slot-rol tablosu (V409)** → EAX-indeks hatası; 3.725/3.725 düzeltildi.
5. **"62.6M boşluk" (bu turun 0a analizi)** → dev CRC bölgesi (motor-1 çalışıyor).
6. **Kullanıcı V410 önermesindeki "süpürme ≈#42M biter"** → gerçek #120.49M.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V409 | V410 |
|---|---|---|
| CRC süpürmesi | "161 bölge" (bütçe kesintili) | **197 bölge + dev-bölge + süre #840k-#120.49M kapandı** |
| Süpürme-sonrası | bilinmiyordu | **IAT patlamaları + motor-2/3 kaskadı (master tablo⊕maske yasası)** |
| SVM programı | 1.103 adım (5 segment eksik) | **1.475 adım — 22/22 segment, lehçe-bağımsız gramer** |
| Alt-program işi | açık soru | **çağrı-çerçevesi kurucuları (S13/S15 kanıtlı)** |
| SING slot haritası | hatalı (EAX-indeks) | **3.725/3.725 düzeltildi; MOB sözlüğü** |
| SING tanımlayıcı | yok | **aday: 0x10ae344f+ (76 çift × 3 geçiş) + 0x10603f6a+** |

**Anlayış payı:** MOB **~%99,998+** (kalan: motor-2/3'ün bölge listeleri ve
sonuç hedefleri, 0x1db0/0x1db1 kimliği, beklenen-CRC gömülü değerlerin tam
envanteri) · SING **~%99,3+** (kalan: tanımlayıcı adayının semantiği, SING bölge
listesi, k_design, Δk, orijinal dosya).

---

## TESLİMATLAR

- `DURUM_RAPORU_V410.md` (bu dosya) · `v410_kritik_bulgular.json` ·
  `v410_gorev_ciktilari.json` · `v410_supurme_zaman_cizelgesi.json` (197 yazım)
- Emülatör çıktıları: work/v392 (v410k1 + v410k2 + v410k3 — CRCWRITE/SNAP/ring/OKP)
- Analiz çıktıları: work/v392/v410_1e_tam_program.json (1.475 adım) ·
  v410_1f_etki_matrisi_tam.json · v410_1d_is_anlamlari.json ·
  v410_3a_sing_program.json (SING 6.406 adım düzeltilmiş)
- Betikler: v410_0a (zaman çizelgesi) · v410_1a/1d/1e/1f (etki matrisi, iş
  anlamları, genel gramer, tam matris) · v410_3a (SING yeniden-çıkarım) ·
  v410_5 (JSON) · koşular: v410_kosu_k1/k2/k3.sh
- `Yontemler.md` → **Y257-Y262** · `TotalGuided.md` → V410 bölümü

---

## SIRADAKİ ADIMLAR (V411 ÖNERİSİ)

1. **Motor-2/3 bölge listeleri:** süpürme-sonrası kaskadın veri aralıkları —
   CRCFETCH kanalı motor-2 (0x10b77b24) + motor-3 (0x105824db) okuyucularına
   açılır; sonuç yazım EIP'leri (CRCWRITE2) bulunur → kaskadın tam haritası.
2. **Beklenen-CRC envanteri:** S15'teki 0xba42e463 kalıbı — akışlardaki tüm
   gömülü 32-bit değerler, 197 bölgenin hesaplanan CRC'leriyle çapraz eşlenir →
   kaç bölgenin beklenen-CRC'si akışta gömülü?
3. **SING tanımlayıcı adayı semantiği:** [0x10ae344f+) 76 çiftinin çözümü —
   bölge tanımlayıcısı mu / anahtar çizelgesi mi (MOB tanımlayıcı-akışı
   yöntemiyle deneme).
4. **Dev bölgenin sınırları:** ~4.17M baytlık bölgenin [başlangıç,bitiş)
   kesinleştirilir (CRCFETCH, insn sınırlı pencere #29.3M-45M).
5. **Orijinal dosya (insan oturumu):** Joe Sandbox 1413717 raporu + metin2sources
   kaydı → Δk tam bayt-atfı.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
