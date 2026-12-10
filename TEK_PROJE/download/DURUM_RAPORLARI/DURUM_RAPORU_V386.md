# DURUM RAPORU V386 — OKUMA KANITI TAM KAPANIŞ + MISS SINIFI SIFIR + SING İKİ-BAYT SINIFI DIŞLANDI

**Tarih:** 3 Aralık 2025 · **Sürüm:** V386 · **Önceki:** V385
**Hedef (kullanıcı önerisi):** (1) SING 120 iki-bayt adayın anlamsal süzgeci
(gerçek yama oradaysa bulunur), (2) v378l — stack_rd'ye koşu-sonu dökümü
(yazmanın okuma-tamamı), (3) küçük sınıflar (rep-okuma hizalaması, API içi
~1,436 miss).

---

## ÖZET TABLO (V385 → V386)

| Ölçüm | V385 | V386 |
|---|---|---|
| Okuma kanıtı (kanal-sonu) | olay_okuma #128,141,563'te bitiyor (MBW-sonrası KÖR) | **193,770/193,770 insn birebir, 0 fark — v378l koşu-sonu dökümüyle (#128,178,817'ye kadar, son ret dahil)** |
| MBW/FL/MAGIC_RET bölgesi | yazma 1,492/1,492 · **okuma KANITSIZ** | **okuma 1,427/1,427 birebir + 2 API-fazla (kancasız-ortam) — İLK KEZ** |
| Motor 'miss' sınıfı | 1,436 — sınıflanmamış | **1,437 = 1,429 log-sonrası (KAPANDI) + 8 API-içi (model) + 0 KALAN** |
| rep-okuma hizalaması | açık küçük sınıf | **NUMARALANDIRMAYLA KAPANDI: tek rep = bayt-movsb (kurulum), iki logda da n==4 filtresinde görünmez + tüm yazma pencereleri dışında** |
| Yazma kanıtı (tekrar) | 176,272/176,272 (v378k) | **176,272/176,272 (v378l — birebir tekrar)** |
| Canlı determinizm | 3 koşu (c/d/k) | **4/4 log bayt-bayt aynı (v378l ↔ v378k: keylog+yazma+eips+api)** |
| SING çatlağı | iki-bayt tam-değer final 120 aday | **120/120 doğrulandı ama HİÇBİRİ gerçek yama değil: 4'ü koda değiyor (2 bozucu + 1 jmp-akış-kırıcı + 1 nötr), şans-yoğunluğu 120≈122 → İKİ-BAYT SINIFI DIŞLANDI; fark ≥3-bayt/yapısal** |
| Yöntemler | 100 | **104 (Y148-Y151)** |

---

## GÖREV 1 — SING 120 ADAYIN ANLAMSAL SÜZGECİ (Y148-Y149): İKİ-BAYT SINIFI DIŞLANDI

### 1a. Adaylar yeniden sayıldı ve uçtan-uca doğrulandı
MITM yeniden-koşu (0 sn): **120 tekil final adayı** — her biri
(başlangıç-durum ⊕ E1 ⊕ E2 = sentinel) koşulunu sağlıyor; 120/120'ı yamalı
bölge üzerinde **hem keyed-model hem düz-CRC** ile uçtan-uca doğrulandı
(final = 0x6a8864dd).

### 1b. Şans-yoğunluğu testi (Y149): aday sayısında sinyal YOK
Beklenen tesadüfi çözüm sayısı = C(4,017,2)×255²/2³² ≈ **122**; gözlenen
**120** (0.98×). Aday ailesi saf gürültü yoğunluğunda — '120 çözüm var'
olgusu başlı başına hiçbir yama kanıtı içermiyor. (Mid-stream/ara-durum
ailesi için de aynı: beklenti ~1.6×10⁵ ↔ gözlem 3.3×10⁵ — aynı mertebe.)

### 1c. Yürütme kapsaması + kırıcı profil (Y148)
v377c ring'inin bölgede (0x1036b5e0+4,017) yürüttüğü **30 talimat / 90 bayt**
haritası çıkarıldı (insan gözüyle 'kod+Junk' karışımı bölgenin %2.2'si).
Yürütülen her bayt için 255 delta'nın tamamı uygulandı: **bayt başına
ortalama 145/255 delta talimatı bozuyor** (opcode baytları ~255, immediate/
displacement baytları ~0). Sonuç:
- **116/120 aday yürütülmeyen bölgede** (junk/handler-gövdesi — anlamsal
  ayırt edici yok; her değer mümkün)
- **4 aday yürütülen koda değiyor:**
  - #3 konum 3974: `jmp 0x103bb5b7` bayt 3/5 — displacement değişir =
    **AKIŞ-KIRICI** (jmp hedefi bozulur; 'nötr' görünümlü ama değil)
  - #5 konum 2546: `stc` — **TALİMAT BOZULDU**
  - #70 konum 2569: `cmp edi,0x2d2543b1` bayt 6/6 — immediate değişimi
    (TEK gerçek nötr — ama tesadüf yoğunluğu içinde ayırt edilemez)
  - #71 konum 2545: `not edx` bayt 2/2 — **TALİMAT BOZULDU**
- Çift-yapı: mesafe min 24 / medyan 1,034 / max 3,548 — **≤4 baytlık (aynı
  dword/talimat) çift 0** → 'tek yerelleşmiş 2-bayt yama' deseni yok

### 1d. Mid-stream kısıtlı taraması
V377 mekanizması (her iterasyonda `cmp edx, sentinel`) için ara-durum
çiftleri **yürütülen bayta deyenlerle kısıtlanarak** tarandı: 5,291 tekil
(adım,çift) — 3,206'sı talimat BOZUCU, 2,085'i operand-nötr. Nötr olanlar da
şansıl yoğunluk içinde ve ayırt edici özellik taşımıyor.

### 1e. Kaynak analizi: fark yapısal sınıfta
Paketli Singularity_final.dll'de **.text/.rdata/.data/.UzA0 bölümlerinin
raw-boyutu RSZ=0** — tüm içerik runtime'da .UzA2'den kuruluyor ⟹ bölgenin
TEK kaynağı eldeki UNPACKED dökümü (ikinci bağımsız kopya yok;
SINGULARITY_dst1b6000.bin aynı dökümün kopyası: 3,467,776/3,467,776 bayt
örtüşüyor). Runtime dökümünde bölge sıfırlanmış (anti-dump).

### HÜKÜM
**İki-bayt sınıfında gerçek yama kanıtı YOK.** Bizim kopya ile sentinel'i
sağlayan orijinal arasındaki fark, anlamsal süzgeçten geçen 2-bayt yama olarak
açıklanamıyor → fark **≥3 bayt / blok bozulması / dış-çözücü .UzA0 yeniden
yapılandırma hatası** sınıfında. App-check bu durumda TASARIMI GEREĞİ
çalışıyor: *"File corrupted! This program has been manipulated and maybe
it's infected by a Virus or cracked."* — elimizdeki kopya gerçekten
değiştirilmiş/onarılamaz biçimde farklı bir döküm.

---

## GÖREV 2 — v378l: OKUMA-TAMAMI (Y150) — YAZMANIN OKUMA EŞİ

### 2a. Harness yaması + dördüncü canlı koşu
`stack_rd` deque boyutu env'e taşındı (V373_OKRING) ve **koşu-sonu
`{TAG}_son_okuma.json` dökümü** eklendi (olay_okuma OLAY ANINDA — MBW
@#128,141,565 — döküldüğünden kanal-sonu okumaları orada YOKTU; v378c'nin
okuma ring'i #128,141,563'te bitiyordu). v378l koşusu: c-kanalı (yamasız),
**128,178,817 talimat, 488 sn** — son_okuma **200,000 kayıt #121,949,412 →
#128,178,817** (kanalın gerçek ucu: son `ret` okuması DAHİL).

### 2b. Motor c-koşusu okuma iziyle yeniden üretildi
`v386_2_c_okuma.py`: V385-1 c'nin TAM yeniden üretimi (aynı IV/tohum/kanca
sırası) + okuma izi dökümü + miss bağlam kaydı + rep/API kayıtları.
Öz-doğrulama: **kl 161,566/161,566 · yazma 60,000+60,000 (0 fark) · ring
120,000/120,000 · EIPS-ring 9/9 · API 6/6 · mesaj 126 karakter TAM ·
MAGIC_RET #128,178,817 ✓** — 62 sn (saf-python).

### 2c. Karşılaştırma: OKUMA-TAMAMI
Pencere #123,200,051-#128,178,817 (motor kurulum IV'sinden kanal sonuna):
**193,770 insn birebir, 0 fark** — yalnız-gerçek 0, yalnız-motor 0 (kümeler
tam eşit); kancasız-ortam (API-anı) motor-fazla 10 okuma, gerçek⊆motor
kuralıyla beklenen.

**MBW/FL/MAGIC_RET bölgesi (#128,141,565+): 1,427 insn birebir, 0 fark** —
motor 1,429 okma üretti (1,427 birebir + 2 API-fazla: MBW ve FreeLibrary
ret-adresi okumaları). Bu bölgenin okuma kanıtı tarihte İLK KEZ.

### 2d. Determinizm (dördüncü canlı kopya) + yazma tekrarı
v378l ↔ v378k: **keylog 3,190/3,190 · son_yazma 200,000/200,000 ·
eips 1,656/1,656 · api 6/6 — hepsi bayt-bayt aynı (4/4)**.
Yazma: v378l son_yazma ↔ motor **176,272/176,272** (V385-3 v378k sonucunun
birebir tekrarı).

---

## GÖREV 3 — KÜÇÜK SINIFLAR: MISS = 0 KALAN (Y151)

### 3a. 1,437 miss'in tam sınıflaması
| Sınıf | Sayı | Kapanış kanıtı |
|---|---|---|
| log-sonrası bölge (#128,141,563+) | **1,429** | v378l son_okuma ile 1,427 birebir + 2 API-fazla → KAPANDI |
| API-emülasyon içi (kancasız-ortam) | **8** | motor api_emule stack'i cpu.mem_read'la okur; gerçek ortamda API kancasız okur (uc.mem_read kancayı tetiklemez) — 6 çağrıda 10 işaretli okuma (ret-adresleri + argümanlar), 8'i log penceresinde; akış-etkisiz |
| kalan | **0** | açıklanamayan tek okuma YOK |

(V385'in '1,436 miss = API-emülasyon içi okumalar' okuması düzeltildi:
%99'u log-sonrası bölgeydi, API-içi yalnız 8.)

### 3b. rep-okuma hizalaması: NUMARALANDIRMAYLA KAPANDI
c-kanalının TAMAMINDA tek rep talimatı var: `rep movsb byte ptr es:[edi],
byte ptr [esi]` ECX=64 @#123,217,777 (kurulum fazı; 0x2f7a64 → 0x2f6f1c).
- Okuma tarafı: bayt-boyutlu (n=1) → hem gerçek hem motor logu **yalnız
  n==4** kaydeder → pencerede iki tarafta da 0 kayıt (doğrulandı: 0/0)
- Yazma tarafı: 64 bayt-yazması gerçek logda per-yineleme numaralanırdı,
  motor tek insn'de toplardı — ama rep penceresi (#123,217,778-#123,217,842)
  **tüm yazma loglarının ilk kaydından ÖNCE** (v378a: #126,649,817 · v378c:
  #126,701,538 · v378k/l son_yazma: #123,441,655) → hiçbir karşılaştırma
  penceresi rep'i kesmiyor; çelişki imkânsız.

---

## RE DURUMU

**Anlayış ~%99.9** — okuma kanalı tamamen karakterize: log-sonrası bölge
hilesi (olay-anı dökümü kör bölgesi), kancasız-ortam modeli (API içi okumalar
iki tarafta farklı görünürlükte), rep görünürlüğü (n==4 filtresi + pencere
kesişimi). SING bölge farkı iki-bayt sınıfından arındırıldı.

**Tam yeniden-inşa ~%99.8** — kurulum→MAGIC_RET talimat-düzeyi artık TÜM
gözlenebilir kanallarda dört canlı kopyaya karşı kanıtlı:
kl 161,566 + **YAZMA 176,272** + **OKUMA 193,770** + EIP-ring 120,000 +
EIPS 9/9 + yazmaç durumu 9/9 + API 6/6 + mesaj 126 karakter + MAGIC_RET.

**Kalanlar:** (1) host/enjektör-dışı bağlam — yapısal, bu kopyada veri yok;
(2) SING .UzA0 bölgesel farkının ≥3-bayt/yapısal sınıfı — orijinal imaj
olmadan kanıtlanamaz (paketli dosyada raw verisi yok; üç-bayt MITM yine de
sayısal sınır koyabilir: V387 önerisi).

---

## V387 ÖNERİSİ

1. **İmaj-bölge okuma dökümü (v378m)**: kanca yalnız yığın (0x2f6000-0x2f8000)
   penceresinde — motorun img_read modelinin canlı karşıtı için imaj-bölge
   okuma kaydı (sayfa-düzeyi sayaçları zaten var; kayıt-düzeyi yok).
2. **SING üç-bayt MITM**: iki-bayt MITM'nin genelleştirmesi (255³ kat;
   ~10⁷ arama) — farklı-yapı hipotezinin son sayısal dayanağı: üç-bayt final
   çözüm ailesi de tesadüf yoğunluğunda çıkarsa sınıf kesin ≥4-bayt/yapısal.
3. **MOB birebir çalışma rehberi**: tek-yazmaç yaması + üç-kanal üretimi +
   doğrulama zincirinin kullanıcıya teslim edilebilir özeti (doküman).

---

## DOSYALAR

```
scripts/v386_1_sing_suzgec.py        SING anlamsal süzgeç (kapsama+kırıcı+istatistik+kısıtlı ara-durum)
scripts/v386_2_c_okuma.py            motor c-koşusu — okuma izi + miss bağlamı + rep/API kaydı
scripts/v386_3_v378l_dogrula.py      v378l ↔ motor okuma-tamamı + determinizm + yazma tekrarı
scripts/v386_kosu_l.sh               v378l canlı koşusu (V373_OKRING + koşu-sonu okuma dökümü)
scripts/v373_diff.py                 V386 harness yaması (son_okuma + V373_OKRING)
work/v379/v386_1_sing_suzgec.json    120 aday tam analiz + hüküm
work/v380/v386_2_c_okuma.json        motor öz-doğrulama (kl/yazma/ring/EIPS/API/mesaj/MAGIC_RET)
work/v380/v386_2_c_okuma_tam.json    193,780 okuma izi kaydı
work/v380/v386_2_c_miss.json         1,437 miss (insn, addr, değer, eip, talimat)
work/v380/v386_2_c_rep.json          rep + API-okuma işaretleri
work/v380/v386_3_v378l_dogrula.json  doğrulama sonuçları
work/v378/v378l_son_okuma.json       200,000 kayıt #121,949,412 → #128,178,817
work/v378/v378l_* + log/v378l.log    dördüncü canlı kopyanın tüm çıktıları
download/Yontemler.md                Y148-Y151 (104 yöntem)
download/v386_kritik_bulgular.json   bu raporun makine-okunur özeti
```
