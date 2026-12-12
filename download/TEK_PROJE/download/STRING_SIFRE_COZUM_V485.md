# STRING ŞİFRESİ ÇÖZÜM-DURUMU — SINGULARITY (V485)

**Hedef:** `Singularity.vmp.UNPACKED.dll` `.data` sayfalarındaki şifreli stringlerin TAM çözümü.
**V485 sonucu:** Şifre **modeli kesin çözüldü** (tek-alfabetik ikame F); F tablosunun kendisi
hâlâ açık — koşu-zamanı deneyleri string sayfalarının **oyun dışında çözülmediğini** kanıtladı.

---

## 1) KULLANICI SORUSUNA CEVAP: "K sabiti mi? üçgenli mi? matematik formülü mü?"

| Katman | Kullanılan yöntem | Durum |
|---|---|---|
| .idata modül/fonksiyon adları (İş-2, V479) | `K-kuyruğu sözlük-düzeltmesi` (asama_idata.py): K 35→43 bayt düzeltmesi + IAT yuva keşfi çift-yolu + şifresiz-yuva boşluk yerleştirimi (Y470) | **ÇÖZÜLDÜ** — 163/168 isim %100, katalog 464 → FULLUNPACK_v3 |
| Program-içi stringler (bu tur) | **Tek-alfabetik ikame F** — K sabiti DEĞİL, üçgen DEĞİL, dönen-XOR DEĞİL | **Model kanıtlandı; F tablosu açık** |

## 2) V481 MODELİNİN DÜRÜST DÜZELTMESİ

V481'de `havuz = S(P) ⊕ CYCLE[(i+φ)%8]` modeli 4 çapayla 'doğrulanmış' görünüyordu.
Bu turda kanıtlandı ki **o model bir yaratıktı (artifact)**: l2 görünümü (faz-XOR sonrası)
F-görüntülerini başka desenlere çeviriyor — yanlış fazda rastgele sözcüklere takılıyor.
V481'in 20-girişli S-kutusundaki kısmi okumalar (`ltE`, `ob`, `ba`, `ET`…) **geçersizdir**.
Kullanıcının 15 stringi için V481'deki `S⁻¹ (kısmi)` sütunu bu yüzden bu turda YENİDEN
YORUMLANMAYA değer değildir — F tablosu tamamlanınca tek geçişte gerçek çözüm gelir.

## 3) KOŞU-ZAMANI DENEYLERİ (4 koşu — köprü + kalkan + yeni araçlar)

Yeni araçlar: `dump_host.exe` (iplik-yüklemeli, bellek-taramalı, guard-page yamalı),
`dump_host2.exe` (harici izleyici), `dl_*.txt`/`sdump_*.bin` günlükleri.

| Koşu | Ortam | Sonuç | Kesin bulgu |
|---|---|---|---|
| PS-1 | 32-bit PowerShell, doğrudan LoadLibrary | +300ms'de AV (Event1000) | Çökme: Singularity **+0x75361** (imza-taraması) — V-Raporlarındaki bilinen nokta |
| kal1-3 | dump_host + kalkan (inline kancalı) | LoadLibraryA **NULL** döndü | **Yeni kural: kalkan inline kancaları VMP yüklemesini BOZAR** → VMP hedeflerinde daima `stealth=acik` |
| kal7 | iplik-yükleme + VEH-only kalkan (kara_esik=9999) + guard-page VEH | DllMain TAMAM (handle 0x73480000), anlık-1 alındı | `.data` başlangıç tablosu = ASLR yeniden-konumlama (delta=taban>>16) — **şifre değil** |
| kal8 | d3dx_host (D3D9 ~50fps) + Singularity + harici izleyici | Anlık-1 alındı; süreç ~5 sn sonra öldü | **String havuzları oyun-dışı ortamda ÇÖZÜLMÜYOR** (0/396 fark havuzlara düşmedi) |

**Hüküm:** String çözücüsü menü inşasında (oyun içi D3D yolu) çalışıyor. VM'de gerçek Metin2
istemcisi yok → koşu-zamanı düzmetin bu turda alınamadı. Dürüst kalan: F tablosu.

## 4) F TABLOSU — BİLİNENLER VE HİPOTEZLER

Kesin olan: F **injektif**, tek-alfabetik, pozisyon-bağımsız (madde-1 kanıt zinciri).

Satır şablonu hipotezi (`Name: %s` satır öneki — .rdata düzmetin tablosundaki karşılığından):

| Düzmetin | F-görüntüsü | Sıcaklık |
|---|---|---|
| `N` | `14` | 991 kez (frekans-4) |
| `a` | `06` | 1.066 (frekans-3) |
| `m` | `2b` | orta |
| `e` | `01` | 2.044 — **frekans-1** (e-en-sık-harf tutarlılığı ✓) |
| `:` | `22` | 771 (frekans-7 ✓ iki-nokta) |
| ` ` (boşluk) | `26` | 865 (frekans-6 ✓) |
| `%` | `35` | 500 |
| `s` | `11` | 507 (frekans-31 — zayıf nokta) |

`14 06 2b 01 22 26` = `Name: ` → **66 satırda**; `22 26 35 11` = `: %s` → 36 satırda.
Bu 8 çift HİPOTEZDİR (satır-şablonu + frekans tutarlılığı); F'üreten doğrulama:
kriptogram çözümü (aşağıdaki yol-2) veya oyun-içi döküm (yol-1).

## 5) KULLANICININ 15 STRİNGİ — DÜRÜST DURUM

F tablosu tamamlanmadığı için **hiçbirinin tam düzmetini bu turda yazılamaz**.
Bilinen: 15'in tamamı iki sayfada (`0x10181664` xx=c1, `0x101817b8` xx=b8);
sayfa `0x101817b8` **3 kopya ~192-bayt şablon** içeriyor (kullanıcı #7–#13 kopya-1'de,
#14–#15 kopya-2'de) — şablon tekrarı F-çözümünde güçlü kısıt verecek.
Örnek: #7 `33 32 36 27 22 26 3f` ve #15 `33 32 36 27 32` **aynı `33 32 36 27` kökünü**
paylaşıyor — düzmetinlerinde aynı 4-harf öneki olması F açısından kesindir.

## 6) İKİ SOMUT SALDIRI YOLU (sıradaki tur)

1. **Oyun-içi döküm (en hızlı kesin):** VM'de gerçek Metin2 istemcisi koş (kullanıcı aksiyonu);
   Singularity + kalkan-V485-stealth enjekte; `dump_host2` izleyici 120 sn izler →
   düzmetin-havuz ↔ dosya-havuz farkından F **doğrudan okunur** (396-bayt yönteminin aynısı).
2. **Kriptogram (statik):** 112 havuz satır-şablonlarına hizalanır; .rdata düzmetin tablosu
   (`0xaa4980–0xaa6200` — bu tur keşfedilen tam kapsam) crib kaynağı; `Name: ` 8 çifti
   tohum; injektivite + satır-tekrarı kısıtlarıyla F sabit-noktaya büyütülür.

---
Üretici: `scripts/v485_12_teslim.py` · kanıt arşivi: `scripts/v485_sdumps/`
(dl_kal7.txt, sdump_kal7_1.bin, sdump_kal8_1.bin, sdump_log_kal8.txt …).
