# BL_08 — ULTRA (V+M birleşik: süperoperatör füzyonu + iç-köprü)

**Bileşen:** 08/12 · **Durum:** yöntem-kataloğu → Aşama H (araç-dışı, kanıtlanmış) ·
**Kaynak yöntemler:** Y15, Y31, Y32 (V325-V327, V337, V346, V393)

## 1. Problem tanımı

**ULTRA** = sanallaştırma + mutasyon AYNI ANDA (koruma sınıfı "üçü birden
ultra" teşhis edildi). İki katman birleşince statik çözüm iki yeni engelle
karşılaşır: (a) **süperoperatör füzyonu** — pcode derleyicisi işleyicileri
BİRLEŞTİRİR, komut sayısı ve OKUMA SIRASI değişir; (b) **iç-köprü** — dosyanın
görünen `vmenter`'ı gerçek giriş DEĞİLDİR, gövdeye gömülü şifreli köprüye
gider.

Ölçülmüş ölçek: ultra'da 836/859 komut ARITH/FUSE sınıfı = **~49×
obfuscasyon katmanı**. MovePlayer ULTRA çıktısı **2.531.840 B = özgünle TAM
AYNI boyut/parite** (V346/V393) — dolgu yok, tam yoğunluk.

## 2. Yöntem üçlüleri (girdi / algoritma / çıktı)

### Y15 — Süperoperatör füzyonu keşfi [V325-V327]

| | |
|---|---|
| **Girdi** | aynı özgün işlevin farklı complexity ayarlarıyla derlenmiş 4 varyantı (DEFAULT/c100/ultra/ultra_c100) |
| **Algoritma** | komut sayıları karşılaştırılır (51/8/859/23); füzyon örnekleri tekil komut içinde çözülür (aşağıda) |
| **Çıktı** | complexity↔işleyici-birleştirme modeli + sıra-duyarsız eşleştirme gereksinimi |
| **Kanıt** | 4/4 varyant; derin örnekler tekil komutta kanıtlandı |

**Derin örnekler (tek komutta füzyon):**
- komut#14 = dx+dy İKİ tablo okuması TEK komutta;
- komut#24 = 2×WrapPos TEK komutta;
- komut#38 = maze-yaz + g_dots TEK komutta.

**Model:** complexity parametresi işleyici-birleştirme OLASILIĞINI
sıkılaştırır. ultra_c100'de okuma sırası TRANSPOZE olur → **füzyon yeniden
sıralar** → çözücü eşleşmeyi SIRA-DUYARSIZ yapmalı. 3.9.4 pcode
derleyicisinde süperoperatör geçişi VAR, 3.8.1'de YOK → **çözücü bu
parametreyi dosyadan türetmeli** (imzalar-v2 sürüm ekseni).

### Y31 — İç-köprü giriş kırma (c100/ultra/ultra_c100) [V325-V326]

| | |
|---|---|
| **Girdi** | varyant EP'sindeki `jmp` (0x14C0) hedefi + gövde baytları |
| **Algoritma** | 5-adım reçete (aşağıda) |
| **Çıktı** | GERÇEK vmenter adresi + köprü dönüşüm zinciri |
| **Kanıt** | 42 satır, 4 sanallaştırılmış varyantın TÜMÜNDEN iz-kanıtıyla üretim (20/20 koşu) |

**Köprü anatomisi (ölçülmüş adresler):**
- c100: köprü 0x140001530 — `push anahtar; pushfq; shr/sub/mov [rsp+8]` +
  **`jae` junk-tuzaklı** (yanlış dal → HLT);
- ultra: 0x140001520 → 0x1400094DF — `pushfq; push r9; mov r9,[rsp+0x18]` —
  **anahtar-göreli yığın erişimleri** `[rsp+r9-0x2d0e2d89]`
  (istatistiksel çözümlemez — kaba kuvvete KAPALI);
- ultra_c100: 0x140094163 (birleşim).

**5-adım reçete:**
1. Emülatörü tuzak-bağışık kur (tüm bayrak yazmaçları geçerli;
   `hlt/int3` yakalanır);
2. `jae`-tipi tuzaklarda HER İKİ CF senaryosunu dene;
3. Köprü çıkışında `pushfq + movabs anahtar` desenini ara (gerçek vmenter);
4. Bulunan girişten Y9 zincirini koş;
5. Oracle doğrulaması (**0 olay = aldatmaca** — Y20 dersi).

### Y32 — Yanlış-giriş aldatmacası anatomisi + sürüm taşınmazlığı [3_9_4_ALL §13]

| | |
|---|---|
| **Girdi** | uzun koşu izleri (doğru + yanlış giriş) + sürümler-arası iz karşılaştırması |
| **Algoritma** | doğru koşunun sayısal kimliği çıkarılır: adım sayısı · dispatch sayısı · dispatch opkodu · VIP yazmacı · VM-yığını davranışı |
| **Çıktı** | doğru-giriş doğrulama kriteri + sürüm-düzeyi uyarı tablosu |
| **Kanıt** | doğru koşu: 111.170 adım, 51 dispatch, dispatch=`jmp rbx` (`FF E3`), **VIP=RSI (geriye yürür)**, VM-yığını=RDI (monoton azalan, komut başına 5-16 B); ilk ~46 komut = giriş/şifre-çözme fazı |

**Sürüm taşınmazlığı (kritik uyarı):** reu (3.8.4): VIP=r8,
rolling-key=rbp, dispatch=`jmp rsi`, %78 junk → **işleyici tabloları
sürümler-arası TAŞINMAZ** (reu'nun kendi uyarısı: "Version/config changes
may invalidate all prior handler descriptions"). Bu, imzalar-v2 sürüm
ekseninin (universalAllver) ULTRA çözücü için de zorunlu olmasının nedeni.

**Varyant giriş adres tablosu (3.9.4 ölçümü):** VARSAYILAN 0x14007602F ·
c100 köprü 0x140001530 · ultra 0x140001520→0x1400094DF ·
ultra_c100 0x140094163 · mutation 0x1400062EB · ALL EP 0x12B5F2F.

## 3. Aşama H araç planı (ULTRA yol haritası)

```
girdi  : ultra varyant dosyası + tohum_siteleri.json (BL_06)
          + sürüm parametresi (imzalar-v2 ekseni — Y15 türetme)
adım 1 : giriş doğrulama — Y32 kimliği (dispatch opkodu, VIP yönü,
          yığın davranışı); uyuşmazsa Y31 köprü reçetesine düş
adım 2 : köprü çözümü — tuzak-bağışık çift-senaryo yürüyüş (Y31);
          gerçek vmenter = pushfq+movabs deseni
adım 3 : komut akışı çıkar (Y9 zinciri; BL_07 adım-5 VIP serimiyle)
adım 4 : SIRA-DUYARSIZ komut eşleştirme (Y15 ultra_c100 dersi)
adım 5 : füzyon-ayrıştırma — birleşik komutları temel işlemlere aç
          (komut#14/#24/#38 örnek sınıfları)
adım 6 : Y14 tip etiketleme → özgün mantık yeniden-inşa
çıktı  : ultra_devirt_raporu.json (gerçek vmenter + komut dizisi
          + füzyon haritası + özgün mantık + kanıt referansları)
```

**Kabul kriteri:** (a) oracle doğrulaması — üretilen mantık izi, özgün
varyantın gözlemlenen davranışıyla birebir (0 olay = aldatmaca reddi);
(b) boyut/parite denetimi — ultra çıktısının özgünle aynı boyut/parite
ölçüsü (V346: 2.531.840 B).

## 4. V471 bağlantısı (IMGUIM profili)

IMGUIM'de sanallaştırma katmanı MİNİMAL (162 bölge; %99,5 .text özgün) —
bu profil ULTRA DEĞİLDİR: koruma = paketleyici + import-koruma. ULTRA
teşhisi profil parmak iziyle otomatikleştirilir: yüksek mutasyon-site
yoğunluğu (tohum aşaması ölçümü) + füzyon belirteci (komut sayısı
sapması) ULTRA sınıfını işaretler. imzalar_v2 profilleri genişledikçe
ULTRA satırı doldurulur (universalAllver ekseni).

## 5. Bilgi tabanı bağları

- `knowledge/tohum.yaml` — dispatch-site envanteri (girdi üretimi)
- `knowledge/imzalar_v2.yaml` — profil/sürüm ekseni (Y15 parametre türetme
  girdisi; sürüm taşınmazlığı uyarısı Y32)
- `doc/BL_06` — dispatch anatomisi · `doc/BL_07` — mutasyon omurgası (Y73)
- Kaynak katalog: `download/Yontemler.md` Y15, Y31, Y32, Y20, Y9;
  `download/KAPASITE_ENVANTERI.md` satır-8
