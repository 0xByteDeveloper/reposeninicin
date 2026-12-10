# STRING ŞİFRESİ ÇÖZÜM ANALİZİ — SINGULARITY (V480 · İş-1)

**Hedef:** `Singularity.vmp.UNPACKED.dll` `.data` menü tablolarındaki şifreli stringlerin çözülmesi.
**Durum:** Yapı %100 çözüldü; şifre **kısmen** kırıldı (aşağıda kanıt zinciri); tam düzmetin
çözümü için VM tarafındaki tablo-anahtar türetmesinin tersine mühendisliği gerekiyor.

---

## 1) TEK_PROJE İLE DENENENLER (kullanıcı talimatı gereği ilk adım)

| Yöntem | Kaynak | Sonuç |
|--------|--------|-------|
| Y463 konumsal-XOR (IAT isim şifresi) | `vmp394/asama_okv.py` | ❌ .data stringleri için K türetilemedi (düzmetin çapası yok) |
| Y464 K-önyüklemesi (çapa-oylaması) | `vmp394/asama_okv.py::k_onyukle` | ❌ kayıt-blob biçimi farklı (isim-blob değil tablo-havuzu) |
| Y458 referans ölçümü | `vmp394/asama_okv.py` | — (uygulanabilir değil: referanssız yapı) |
| Tek-bayt XOR/ADD kaba kuvvet (256×) | bu oturum | ❌ |
| Afin (a·c+b, 128×256) + XOR-öncesi afin | `scripts/afin_sbox.py` | ❌ |
| 256-bayt S-box pencere kaydırma (.data/.rdata) | `scripts/sbox_tara.py` | ❌ (S-box statik değil) |
| Tekrarlayan-anahtar IoC/Kasiski (k=1..32) | `scripts/sifre_teshis.py` | IoC≈0.0497 düz — periyot yok |
| Tek-yanıt tepe-tırmanma (49 sembol) | `scripts/ikame_kirici.py` | İngilizce n-gram skorları anlamsız |
| Crib-dragging (.rdata sözlüğü × tüm hizalamalar) | `scripts/crib_drag.py` | çelişkili vuruşlar (rastlantı düzeyinde) |
| Desen-imzası eşleştirme (uzunluk+tekrar) | `scripts/desen_esle.py` | SSD adayları çelişkili |
| Maksimum-tutarlı-küme (300 aç-gölü restart) | `scripts/maks_tutarli.py` | 5 zayıf eşleşme — tutarsız |

## 2) YENİ KEŞİFLER (bu oturum — kanıt zinciri)

### 2.1 Yapı (KESİN)
- 70 menü/config tablosu: `[01][xx 00][uint16 ofset dizisi][00 00][havuz][ikili kuyruk]`
- Havuz: 8.097 bayt, ~808 kelime; **0x01 = ayraç (NULL benzeri, frekans %12,3)**
- İkili kuyruk şifresiz: koordinatlar 320/336/-320/-384 (int16) + RGBA renkleri

### 2.2 Alfabe ve frekans (KESİN)
- 49 sembol; ilk 9: `01 26 06 16 22 36 14 34 32` → %60+ korpus
- Büyük harf/küçük harf eşleşmesi: 0x20-bit korunumlu çiftler (ör. 04/24, 14/34, 16/36)

### 2.3 Baskın 8-bayt döngü (KESİN)
```
32 16 14 06 22 26 34 36
```
- Tüm rotasyonları korpusa işlemiş (54× `14 06 22 26 34`, 46× `32 16 14 06 22`, …)
- **Boş-dolgu koşuları** bu döngünün rotasyonları: tabloların null-dolgulu alanları
  konumsal-XOR ile şifrelenmiş → döngü = XOR anahtar akışının kendisi
- Faz kuralı: `faz = (havuz_ofseti + tablo_baz_fazı) mod 8` — iki tabloda doğrulandı:
  - tablo 0x1018076c: havuz[0:7]⊕K(faz0)=0²... ✓, havuz[7:15]⊕K(faz7)="2"+0⁷ ✓
  - tablo 0x101859ac: havuz[0:7]⊕K(faz4)=0⁷ ✓, +7 bayt kaydırma faz uyumu ✓

### 2.4 Anahtar türetmesi VM'de (KESİN)
- `.text` → tablolara sıfır referans (taramalar: imm32, rip-göreli, reloc — 0 vuruş)
- Zincir: `.data 0x10186xxx işaretçileri → tablolar`; üst katman yalnız `.fyb0/.fyb2`'de
- Anahtar döngüsü dosyada gömülü değil (56 desen taraması: yalnız kendi dolguları)
- → **tablo-baz-fazı + muhtemelen tablo sabiti, VMProtect bytecode'u içinde üretiliyor**

### 2.5 Düzmetin sözlüğü (KESİN — .rdata 0xaa4e00-0xaa6200)
Cheat'in tam menü/HWID/auth kelime dağarcığı düzmetin (bkz. envanter MD §4).
Bu, ilerideki bilinen-düzmetin saldırılarının sözlüğüdür.

### 2.6 Kısmi çözüm durumu
- **Dolgu stringleri çözülebilir durumda** (döngü + faz kuralıyla → null/"2" örnekleri çözüldü)
- **Metin stringleri**: döngüyle XOR sonrası anlamsız çıkıyor → metinlerde ek dönüşüm
  (tablo sabiti XOR'u / ADD'ı veya VM-özel karışım) var. Per-tablo ek-sabit kaba kuvveti
  (256×) ayrıca denendi: tutarlı metin çıkmadı → dönüşüm basit XOR-sabit değil.

## 3) ÇÖZÜM YOL HARİTASI (V481+ için sıralı)

1. **VM çözücü bulma:** .fyb0 içinde 0x101816xx bölgesine en yakın işaretçi
   (0x10a80874 → 0x1018167c) çevresindeki VM handler'ını çözümle — tablo döngüsünün
   (imza `01 xx 00`) `xx` baytı faz/sabit taşıyor olabilir (a0, c0 gözlemlendi).
2. **İkili-kuyruk hizalama:** şifresiz koordinat/renk alanlarının tablo içindeki
   konumları, string başlangıç fazlarını kısıtlar — her tablo için faz uzayını 8'den
   daha aza daraltabilir.
3. **Karşılıklı hizalama:** 70 tablo aynı menünün varyantları; iki tablonun aynı
   düzmetin stringini farklı anahtarla içerdiği yerler anahtar-farkı denklemi verir
   (tablo-baz-fazları arasındaki ilişkiyi çözer).
4. **Dinamik doğrulama (insan):** DLL'i x64dbg/cheat-engine ile açıp stringin
   çözülmüş halini bellekten okumak — 1 vuruş, tüm tabloların anahtarını verir.

## 4) DÜRÜST KALANLAR

- Metin stringlerinin tam düzmetini **statik olarak henüz çözülemedi** (VM anahtar türetmesi).
- Kullanıcının 15 stringi tablo havuzlarının parçası; çözümleri aynı kilide bağlı.
- "K sabiti / üçgen / matematik formülü" sorusunun cevabı: IAT isimleri **Y463 konumsal-XOR**
  (K-akışı, çapa-oylaması ile türetilmiş) ile çözülmüştü; .data stringleri ise **farklı ve
  daha karmaşık** bir şema (8-periyotlu anahtar döngüsü + tablo-bazlı VM türetmesi).

**Üretilen araçlar:** `scripts/string_tablo_cikar.py`, `menu_ayristir.py`, `sifre_teshis.py`,
`ikame_kirici.py`, `afin_sbox.py`, `sbox_tara.py`, `desen_esle.py`, `crib_drag.py`,
`kelime_coz.py`, `kisit_cozucu.py`, `maks_tutarli.py`, `anahtar_test.py`,
`sozluk_tarama.py`, `tablo_coz.py`, `envanter_cikar.py` (15 analiz aracı — tekrarlanabilir).
