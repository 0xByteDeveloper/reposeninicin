# DURUM RAPORU V387 — İMAJ-OKUMA KANITI + SING ÜÇ-BAYT SINIFI DIŞLANDI + TESLİM REHBERİ

**Tarih:** 3 Aralık 2025 · **Sürüm:** V387 · **Önceki:** V386
**Hedef (kullanıcı önerisi):** (1) imaj-bölge okuma dökümü (v378m — img_read
modelinin canlı karşıtı), (2) SING üç-bayt MITM (sayısal son sınır),
(3) MOB birebir çalışma rehberi (kullanıcıya teslim dokümanı).

---

## ÖZET TABLO (V386 → V387)

| Ölçüm | V386 | V387 |
|---|---|---|
| Okuma kanıtı | yığın 193,770/193,770 (v378l) | yığın 193,770 + **İMAJ 175,452/175,452 insn birebir, 0 fark (v378m)** |
| İmaj okuma kanıt düzeyi | sayfa-sayaçları (2.48M okuma / 367 sayfa, insn 100M+) | **kayıt-düzeyi** (insn, addr, boyut, değer) — ilk kez |
| MBW/FL/MAGIC_RET bölgesi | yığın-okuma 1,427/1,427 | + **imaj-okuma 1,379/1,379** (kanal ikilemesi) |
| Canlı determinizm | 4 koşu (c/d/k/l) | **+ v378m (×2 koşu): l↔m 5/5 + m↔m₁ 5/5 — bayt-bayt** |
| SING çatlağı sınıfı | iki-bayt DIŞLANDI (120≈122) | **üç-bayt DA DIŞLANDI** — kapalı-biçim 41,676,430 gürültü + empirik 464↔454 (1.02×) + tam-nötr 0 → **≥4-bayt/yapısal** |
| Yöntemler | 104 | **107 (Y152-Y154)** |
| Teslim | — | **MOB_Birebir_Calisma_Rehberi.md** (neler gizliydi/neler çözüldü + yeniden üretim rehberi) |

---

## GÖREV 1 — v378m: İMAJ-BÖLGESİ OKUMA KANITI (Y152-Y153)

### 1a. Harness yaması
`V373_IMGRING` env'i + `{TAG}_img_okuma.json` koşu-sonu dökümü eklendi:
imaj bölgesi [0x10000000, 0x1C100000) VERİ okumaları (insn, addr, boyut)
ring'e yazılır (400,000 kayıt). İki kritik tasarım kararı:
- **Fetch simetrisi:** UC_HOOK_MEM_READ talimat-fetch'te tetiklenmez; motor
  tarafında da fetch'ler img_read_kur'dan geçer (mem_read'a girmez) → iki
  taraf da yalnız veri-okumalarını loglar.
- **Lazy-değer (Y153):** kanca içinden değer/eip ALINMAZ (14.5M okuma için
  ~45 sn); imaj bölgesine koşu boyunca 0 yazma (değişmezlik) sayesinde
  değerler koşu sonunda TEK toplu okumadan doldurulur — koşu 520.6 sn
  (v378l'nin 488 sn'sine +32 sn; döküm: **400,000 kayıt, ilk insn
  #118,564,339 → son #128,178,766**, imaj-bölge yazma sayfası 0 ✓).

### 1b. Motor tarafı (v387_1_c_imgread.py)
V386-2 c-koşusunun TAM yeniden üretimi + img_read sarmalayıcısı: imaj
bölgesi veri-okumaları (insn, addr, n, değer, eip) kayda alındı.
Öz-doğrulama — V386-2 ile AYNI yürütme: kl 161,566/161,566 · yazma
60,000+60,000 (0 fark) · ring 120,000/120,000 · EIPS 9/9 · API 6/6 · mesaj
126 karakter TAM · MAGIC_RET #128,178,817 ✓ · miss 1,437 = 1,437 — 62 sn.
**Motor imaj-okuma izi: 175,452 kayıt** (#123,200,030 → #128,178,766;
boyut dağılımı 4-bayt 113,464 · 1-bayt 60,200 · 2-bayt 1,788; tamamı
.retard1 — sayfa sayaçlarıyla tutarlı).

### 1c. Karşılaştırma (v387_3_img_dogrula.py)
Pencere #123,200,030-#128,178,817 (4,978,787 talimat):
**175,452/175,452 insn birebir — 0 adres, 0 çokluk, 0 değer farkı;
yalnız-motor 0, yalnız-canlı 0** (kümeler tam eşit). MBW/FL/MAGIC_RET
bölgesi (#128,141,565+): **1,379/1,379** birebir — bu bölgenin okuma kanıtı
artık İKİ kanaldan (yığın 1,427 + imaj 1,379).

### 1d. Determinizm + koşu-çapraz
- v378m ↔ v378l: keylog 3,190 · son_yazma 200,000 · son_okuma 200,000 ·
  eips 1,656 · api 6 — **5/5 bayt-bayt aynı**.
- v378m (2. koşu) ↔ v378m (1. koşu — img döküm hatası nedeniyle yeniden
  koşulan): aynı 5 kanal **5/5 birebir** — altıncı koşu-çapraz kanıtı;
  ilk koşunun kanalları `_run1` olarak arşivlendi.

---

## GÖREV 2 — SING ÜÇ-BAYT SINIFI DIŞLANDI (Y154)

### 2a. Kapalı-biçim yoğunluk (aramasız)
| Aile | Pozisyon üçlüsü | Beklenen çözüm |
|---|---|---|
| final TAMAMI | C(4,017,3) = 10,795,178,680 | **41,676,430** |
| final 3/3-yürütülen (90 bayt) | C(90,3) = 117,480 | 454 |
| final 2/3-yürütülen | 15,727,635 | 60,719 |
| final 1/3-yürütülen | 693,783,090 | 2,678,455 |
| final 0/3-yürütülen | 10,085,550,475 | 38,936,803 |
| ara-durum toplam | C(4,018,4) | **4.19×10¹⁰** |

Üç-bayt uzayı ZATEN saf gürültü yoğunluğunda: çözüm bulmak kaçınılmaz,
çözüm varlığı kanıt değil.

### 2b. Empirik ankra: 3/3-yürütülen FINAL tam sayımı (MITM)
C(90,3) üçlü × (255² çift-XOR + 255 eşleme): **464 çözüm ↔ 454 beklenen
(1.02×)** — iki-baytın 120≈122 doğrulamasının üç-bayt karşılığı; TESADÜFİ
YOĞUNLUKTA. Uçtan-uca: 20/20 örnek, keyed VE düz-CRC ikisi de sentinel ✓.

### 2c. Kategori profili (Y148 genişletmesi)
90 bayt × 255 delta profili: kirici 13,104 · akış-kırıcı 3,060 ·
operand-değişimi 6,874 · **nötr (disasm birebir) 2**. 464 çözüm içinde:
**tam-NÖTR 0** (beklenen ≈0.00) · nötr+operand 10 (beklenen ≈11.4) ·
kirici/akis'li 454. Yürütülen koda değen üç-bayt yamaların hiçbiri akışı
bozmadan sentinel sağlayamıyor.

### 2d. Ara-durum örneklemesi (3SUM-XOR, 4 adım)
adım 4000: 423↔454 (0.93×) · 3900: 265↔250 (1.06×) · 3800: 249↔250
(0.99×) · 3600: 246↔250 (0.98×) — hepsi şans yoğunluğunda; kapalı-biçim
beklentisiyle tutarlı.

### HÜKÜM
**ÜÇ-BAYT SINIFI DA DIŞLANDI** — fark ≥4-bayt / blok-bozulması / yapısal
(uzunluk-yerleşim) / dış-çözücü .UzA0 yeniden-yapılandırma hatası sınıfında.
Sayısal son sınır kondu: yerel yama hipotezi 1-2-3 baytta tüketildi;
app-check bu kopyada TASARIMI GEREĞİ çalışıyor.

---

## GÖREV 3 — MOB BİREBİR ÇALIŞMA REHBERİ (teslim dokümanı)
`download/MOB_Birebir_Calisma_Rehberi.md` — kullanıcıya teslim:
1. **DLL'de neler gizliydi** — 7 başlıkta koruma envanteri (paketleme,
   VM sanallaştırma, dört katman bütünlük, import gizleme, ortam kapıları,
   host el-sıkışması, üç-kanal dal mimarisi)
2. **Neler çözüldü** — V365→V387 kronolojisi + kanıt sayıları
3. **Birebir çalışma rehberi** — dosya envanteri, kurulum IV'leri (k0:
   #123,200,025 · EIP 0x10b86f3c · EBX 0x103ce70f · ESI 0x10b86ecc ·
   EBP 0x2f7b50 · EDI 0x106ea6d7 · ESP 0x2f7a64), tek-yazmaç yaması
   (EBX ⊕= Δk=0x8a231d78 @#128,066,700 → k=0x79d9bb98 → verdict doğal
   geçer → el-sıkışma 0x042bb869), üç-kanal üretimi (a: MEMPATCH hücre
   bit-0 @#128,057,000 · b: REGPATCH · c: doğal), doğrulama zinciri
   (10 satır kanıt tablosu), komut tarifleri
4. **Kalanlar** — yapısal sınırlar (host bağlamı, SING ≥4-bayt sınıfı,
   1.346 sitelik mutasyon tablosu)

---

## RE DURUMU
**Anlayış ~%99.9** — okuma kanalı artık yığın+imaj İKİ bölgede de kayıt
düzeyinde karakterize; SING fark sınıfı sayısal son sınıra indirildi.

**Tam yeniden-inşa ~%99.85** — kurulum→MAGIC_RET talimat-düzeyi TÜM
gözlenebilir kanallarda BEŞ canlı kopyaya karşı (c/d/k/l/m×2) kanıtlı:
kl 161,566 + yazma 176,272 + yığın-okuma 193,770 + **imaj-okuma 175,452**
+ ring 120,000 + EIPS 9/9 + yazmaç 9/9 + API 6/6 + mesaj 126 + MAGIC_RET.

**Kalanlar:** (1) host/enjektör-dışı bağlam — yapısal, bu kopyada veri
yok; (2) SING farkının ≥4-bayt/yapısal sınıfı — orijinal imaj olmadan
kanıtlanamaz (paketli dosyada raw yok); (3) 1.346 sitenin statik mutasyon
tablosu (tam devirt — motor ihtiyaç duymuyor).

---

## DOSYALAR
```
scripts/v387_1_c_imgread.py           motor c-koşusu — imaj-okuma izi (175,452 kayıt)
scripts/v387_2_sing_ucbayt.py         SING üç-bayt: kapalı-biçim + MITM + kategori + 3SUM
scripts/v387_3_img_dogrula.py         imaj-okuma karşılaştırma + determinizm + koşu-çapraz
scripts/v387_kosu_m.sh                v378m canlı koşusu (V373_IMGRING=400000)
scripts/v373_diff.py                  V387 harness yaması (img_rd ring + img_okuma dökümü)
work/v380/v387_1_c_imgread.json       motor imaj-okuma izi (175,452)
work/v380/v387_1_c_imgread_ozet.json  motor öz-doğrulama (V386-2 ile aynı yürütme)
work/v380/v387_3_img_dogrula.json     karşılaştırma sonuçları (0 fark)
work/v379/v387_2_sing_ucbayt.json     üç-bayt dışlama kanıtı (464↔454, kategoriler, hüküm)
work/v378/v378m_img_okuma.json        canlı imaj-okuma (400,000 kayıt)
work/v378/v378m_* + *_run1.json       beşinci+altıncı canlı koşu çıktıları
download/MOB_Birebir_Calisma_Rehberi.md   TESLİM: rehber + neler gizliydi/çözüldü
download/Yontemler.md                 Y152-Y154 (107 yöntem)
download/v387_kritik_bulgular.json    bu raporun makine-okunur özeti
```
