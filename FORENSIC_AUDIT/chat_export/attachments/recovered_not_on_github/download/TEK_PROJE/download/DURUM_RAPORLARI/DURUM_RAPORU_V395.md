# DURUM RAPORU V395 — SING δ-DEĞER ÜRETİMİ (3.559 OLAY) + 0x10AA DEĞER KANALI + VMP394 TABLO ANATOMİSİ + JMP-REG ÇÖZÜMÜ

**Tarih:** 4 Aralık 2026 · **Önceki:** V394 (SING bölümü açılışı, geçiş onaylı)
**Hedef (kullanıcı talimatı):** (1) SING δ-değer üretimi — 1.283'lük atama
tablosu + b-kanal anahtar-evrimi modeliyle δ'ların statik üretimi (MOB V389-1b
eşleniği; anahtar-girişi el-sıkışma atomlarından türetilecek — hash-as-key
zinciri); (2) 0x10aa fazının img-ring'li yeniden koşusu — okunan DEĞERLERİN
yakalanması (T8'in negatif sınırını değer-düzeyine taşıma); (3) VMP394 .qWo
gösterici tablosunun çözümlemesi (358K giriş hedef dağılımı + u16 semantiği);
(4) 790 jmp-reg kırığının dinamik-dispatch hedef çözümü.

---

## ÖZET

Dört görev tamamlandı. **(1) SING δ üretimi kapatıldı:** 3.559 δ olayı statik
üretildi ve canlı b-kanal anahtar-evrimiyle doğrulandı — ring emülasyonu
1.343/1.344 (%99,9), keylog-uzantısı 586 çapraz-doğrulama, ters-çapa EDI
zinciri 2.216/2.216 (%100). **(2) 0x10aa değer kanalı yakalandı:** v395a
yeniden koşusu (562 sn, deterministik — v392c ile birebir) 12.253.598 imaj
okuması kaydetti; tablonun **%100 statik** olduğu kanıtlandı (0/888 bayt
değişimi), faz-içi okuma sayısı T4 sayacıyla birebir (25.436), "File
corrupted" metni imaj içinde hiç yok (imaj-dışında çözülüyor) — T8'in
yapısal sınırı değer-düzeyinde doğrulandı. **(3) VMP394 tablosunun gerçek
anatomisi çözüldü** — ve V394-3'ün sayıları düzeltildi: gerçek tablo
345.925 giriş (358.399 değil — fark geçiş-bölgesi yanlış-hizalaması);
işaretler **bayt-dereceli**: her 512KB-aralıklı küme AYNI göreceli 121-BAYT
kod penceresine (ofset 744-864) işaret ediyor. **(4) jmp-reg kırıklarının
27'si** dinamik hedefle envantere katıldı; kalanların %94,4'ü gözlenen
pencerelerde hiç yürütülmemiş (fail-path rezervi). Yöntem kataloğu **Y183'e**
ulaştı.

---

## GÖREV 1 (V395-1) — SING δ-DEĞER ÜRETİMİ: 3.559 OLAY ÜRETİLDİ + DOĞRULANDI

### 1a. .UzA2 statik süpürmesi — ikinci handler popülasyonu (v395_1a)

V395'in açılış keşfi: v392b/c ring pencerelerinde yürütülen δ-boru
olaylarının TAMAMI .UzA2'de (v392c: 120K talimatın %99,99'u .UzA2 EIP'li;
646 olayın .UzA0 envanteriyle eşleşmesi 0). V394-1'in .UzA0 süpürücüsü
.UzA2'ye aktarıldı (`v395_1a_uza2_supurme.py`):

| Ölçüm | Sonuç |
|---|---|
| aday → sınıf | 5.816 → **2.133 dispatch + 1.283 mutasyon** + 2.400 kırılma |
| canlı-bölge (ring EIP ±64B) | 819 site (527 d + 292 m) — kalanlar akım-örtüşmesi/rezerv |
| alfabe | .UzA0 ile **ÖZDEŞ** (10 op: add..xor) |
| imza örtüşmesi | .UzA0↔.UzA2 **%98,5 / %97,8** — aynı çiftliğin İKİ KOPYASI |
| mutasyon sayısı | her iki bölümde TAM **1.283** |

**Bulgu:** SING'in handler çiftliği İKİ bölümde çoğaltılmış (.UzA0 erken
fazlar + .UzA2 son fazlar). En sık boru (`rol 16, xor 907282451, inc, ror 20,
sub 692397738`) her iki bölümde aynı sabitlerle 23 kez görünüyor.

### 1b. Ring emülasyonu — δ üretimi + doğrulama (v395_1b)

Yeni altyapı: **yazmaç-zinciri emülatörü** (None-yayılımlı; keylog her
EBX-yazımında EBX/ESI/EBP'yi yeniden senkronlar — sürükleme sayaçlı) +
olay makinesi (mov R,[esi|edi] → keymix `xor R,ebx` → boru → commit
`xor ebx,R` [+ `add ebp,R`]):

```
v392b: 747 olay  — TAMAMI mutasyon sınıfı, EDI-kaynaklı
        → 7 çapa + 740 ileri-doğrulama = 747/747 BİREBİR (%100)
        → statik tablo: 747/747 sitede kayıtlı, 747/747 boru uyumlu
v392c: 596 olay  — 518 dispatch + 78 mutasyon, ESI-kaynaklı
        → 595/596 BİREBİR (%99,8; 1 olay ESI-adres-bilinmiyor)
        → statik tablo: 588/596 kayıtlı, 588/588 boru uyumlu
```

δ formülü (aile, MOB ⊙ SING): `δ = boru([akış_dword] ⊕ k_keymix)` — akış
dword'u runtime dökümünden (statik dosyayla %0 fark), k = keylog EBX zinciri.

### 1c. Keylog uzantısı — ring metni OLMADAN üretim (v395_1c)

Keylog kayıtlarının EIP'si bilinen bir xor_eip ise: statik tablodan boru +
keylog ESI'sinden akış adresi (yükleme→commit ilerlemesi ölçüldü: 630/635'te
+4) + önceki kayıt EBX'sinden k → δ. **586 olay** ring-içinde bu TAMAMEN
farklı veri yoluyla cross-doğrulandı (hepsi birebir; ilerleme dağılımı 586×4).

### 1d. Ters-çapa EDI zinciri — ring DIŞINDAKİ olaylar (v395_1d)

EDI keylog'da yok; ring metni de yok (yalnız son 120K talimat). Çözüm:
**ters-çapa** — `flow_calc = boru⁻¹(δ_obs) ⊕ k` (boru alfabesi 32-bit
bijeksiyon) + ringden ölçülmüş adım kümesi {0,±4,±8,+5,+6,±12} ile imajda
zincir oturtma:

```
v392b: 709/709 ring-dışı olay zincirlendi (7 zincir: 24..130 uzunluk)
v392c: 1.507/1.507 ring-dışı olay zincirlendi (15 zincir: 20..168)
TOPLAM: 2.216/2.216 (%100)
```

Kanıt gücü: yanlış çapa uzun zincir üretemez (her olay 32-bit eşleşme,
168-olaylı zincirin rastgele doğma olasılığı ~(2⁻³²)¹⁶⁷). Dairesellik yalnız
çapa olaylarında (22 adet) — ayrı işaretlendi.

### 1e. Birleşik hüküm

**3.559 δ olayı** (ring 1.343 + zincir 2.216) üretildi ve doğrulandı —
gözlenen keylog pencerelerinin (140,55M-140,70M + 141,0M-141,31M) tamamı.
SING'in δ akışı artık **emülasyonsuz statik üretilebilir** (statik boru
tabloları + imaj akış dword'ları + b-kanal anahtar girdisi). El-sıkışmadan
türeyen İLK anahtar hâlâ yapısal sınırdır (hash-as-key; çatlak .UzA0 →
yanlış hash — V392 hükmü korunuyor): zincir KEYLOGDAN başlatılır, MOB V389-1b
c-kanal doğrulamasının birebir eşleniği.

---

## GÖREV 2 (V395-2) — 0x10AA FAZININ DEĞER KANALI (img-ring yeniden koşu)

`v395_kosu_imgring.sh` → v395a: v392c'nin birebir eşleniği + yeni
**array-tabanlı img_rd kanalı** (12M kapasite, .UzA2 bölge filtresi — 3GB
RAM uyumu için koşucuya yama; değer doldurma koşu-sonuna ertelendi).
Koşu: **562,4 sn, deterministik** (aynı crash #141.315.897, aynı keylog
7.659, aynı faz yapısı). `v395_2_10aa_degerler.py`:

| Test | Sonuç |
|---|---|
| img-ring | **12.253.598 kayıt** (insn 25,7M-141,3M; boyut 1/2/4 bayt) |
| 0x10aa okuma | 82.876 = faz-öncesi 57.440 (#67,6M'den!) + **faz-içi 25.436** — T4 sayfa-sayacıyla BİREBİR |
| değer sabitliği | **0/888** çoklu-okunan bayt değişiyor → tablo %100 STATİK (ilk testteki "316 değişim" okuma-boyutu artefaktıydı — düzeltildi) |
| imaj yazma | 5 yazmanın TAMAMI koşu-sonu savrulmada (PE-stub EIP'leri) — **faz boyunca imaj YAZMASIZ** |
| mesaj arama | "File corrupted" runtime dökümünde VE statik dosyada YOK (UTF-16+ASCII) → **imaj-dışında** (heap) çözülüyor |
| XOR aileleri | 5 basit b-kanal modeli (EBX baytları ⊕ akım, rotl-KDF) → 0 isabet |
| .UzA2 tüketim | bayt-düzeyi **%80,78** (T4 sayfa-ölçeği 1.754/1.776 sayfa) |

**Hüküm:** 127-geçiş fazının okuduğu tüm değerler artık kayıtlı; tablo
salt-okunur ve statik; mesajın kaynağı bu kopyada imaj-dışı → T8'in negatif
sınırı DEĞER-DÜZEYİNDE doğrulandı (yapısal sınır + değer kanıtı).

---

## GÖREV 3 (V395-3) — VMP394 .qWo TABLOSUNUN GERÇEK ANATOMİSİ (düzeltme + derinleşme)

`v395_3_vmp394_tablo.py` (2 sürüm) — V394-3'ün A2 ölçümleri DÜZELTİLDİ:

**Düzeltme:** ".qWo+0x2c000" başlangıcı yanlıştı — 0x2c000'de 4-6 thunk
sarmalayıcı (push rbp; sub rsp,0x20; ...; call; ret; int3-dolgu — yalnız
call hedefi değişiyor), 0x2c0c0-0x3f424 arası sisli geçiş bölgesi (entropi
5,93; VMP-tipi obfuscation). Bu önek, yanlış hizalamayla "tablo girişi"
sanılmıştı. **Gerçek tablo: .qWo+0x3f424-0x239fc2 (2.027 KB).**

| Ölçüm | V394-3 (düzeltilecek) | V395-3 (doğru) |
|---|---|---|
| giriş sayısı | 358.399 | **345.925** |
| .text oranı | %96,6 | **%99,84** |
| tekil RVA | 8.196 | **1.565** |
| hedef doğası | "talimat adresi" | **BAYT-dereceli — 121 ardışık baytlık pencere** |

**Yapı (kararlı testlerle):**
- 26 küme, 512KB aralıklı sayfalarda (0x80000, 0x100000, 0x180000, ...) —
  küme giriş sayıları geometrik sönümlü: **144.371 → 97.178 → 53.482 →
  27.085 → 12.759 → 5.613 → 2.488 → 1.079**.
- **Her küme AYNI göreceli 121-BAYT pencereye işaret ediyor** (blok+744 ..
  blok+864 — 120×+1 ardışık ofset, kümeler arası örüntü BİREBİR aynı).
- Pencereler bloklar arasında FARKLI gerçek kod parçaları (fonksiyon gövdesi
  içi x64 kod; en sıcak blok 0x802e8-0x80361: yığın çerçevesi kuran ~40
  talimatlık ayırıcı işlev).
- u16: giriş-başı seçici — RVA-türevi DEĞİL (RVA/k, RVA&0xFFFF, index
  testleri %0-1), koşu-sayaç DEĞİL (0/48.822), (RVA,u16) çiftleri **%99,8
  tek-geçiş**; her sıcak adres ~1.200-1.400 farklı u16 ile geçiyor (u16
  neredeyse tam 16-bit aralığını tarıyor).
- uint64-diff sarması dersi: np.diff uint64'te azalmaları sarmalayıp
  "sıralı" sanılır — int64'e çevirmeden sıralama testi YAPILMAZ.

**Hüküm:** bayt-dereceli işaret tablosu — her 121-baytlık kod parçası
için yüzlerce (bayt-konumu, u16-seçici) eşleşmesi. Üçüncü örneğin
tablo-etkin VM tasarımının motor-tarafı karşılığı (MOB 41-slot mini-IAT /
SING .UzA2 şifreli akış / VMP394 345K-giriş bayt-işaret tablosu — ölçekten
bağımsız {RVA,u16} slot ailesi). Kesin semantik (u16'in ne seçtiği) motor
tüketim-kodu analizi gerektirir — dürüst sınır olarak işaretlendi.

---

## GÖREV 4 (V395-4) — 790 JMP-REG KIRIĞININ DİNAMİK-HEDEF ÇÖZÜMÜ

`v395_4_jmpreg_cozum.py` (regex hatası düzeltildi: ops yalnızca yazmaç adı):

- **Dinamik jmp-reg haritası** (ring'lerden): 796 yürütme · 135 tekil
  jmp-site · **60 çoklu-hedefli** (gerçek dinamik-dispatch kanalları) ·
  hedefler: .UzA2 273 / .UzA0 162 (site×yol).
- **Kırık adaylar:** 1.565 (790 .UzA0 — V394-1 ile birebir + 775 .UzA2).
- **Çözüm:** **27 site tamamlandı** (21 mutasyon + 6 dispatch) — dinamik
  hedeften yürüyüşe devamla boru kapandı. 60 aday hedeften de kırıldı
  (ikinci jmp-reg/kırılma). **1.478 aday (%94,4) gözlenen pencerelerde hiç
  yürütülmedi** — fail-path rezervi (MOB V389'un 2.360 hiç-yürütülmemiş
  sitesinin SING karşılığı).
- **Farm:** çözülen sitelerin 0'ı farm bölgesinde; dinamik jmp-reg
  hedeflerinin 0'ı farm'a düşüyor → V394-4'ün "farm = fail-path only"
  hükmü korundu.

**SING statik envanteri son durum: 6.832 site→boru girişi** (.UzA0 3.389 +
.UzA2 3.416 + jmp-reg çözümlü 27).

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V394 | V395 |
|---|---|---|
| SING statik devirt | δ-boru atama tablosu (1.283/1.283) | **+ .UzA2 kopya çiftlik (3.416 site) + jmp-reg 27 → 6.832 giriş** |
| SING δ üretimi | yapısal sınıf notu | **3.559 olay statik üretildi+doğrulandı** (%99,9+ ring, %100 zincir) |
| SING 0x10aa | sayfa-sayaçlı karakterizasyon | **kayıt-düzeyi değer kanalı (12,25M); tablo %100 statik; T8 değer-düzeyinde doğrulandı** |
| VMP394 tablo | ilk keşif (358.399 giriş sanısı) | **düzeltildi+derinleşti: 345.925 giriş, 121-bayt pencere örüntüsü, geometrik sönümlü kümeler** |
| SING farm | dinamik-ulaşılır sınıf | **hedef-çözümüyle teyit: fail-path only, rezerv %94,4** |

---

## TESLİMATLAR

- `DURUM_RAPORU_V395.md` (bu dosya) · `v395_kritik_bulgular.json`
- Betikler: `v395_1a_uza2_supurme.py` · `v395_1b_ring_delta.py` ·
  `v395_1c_keylog_uzantisi.py` · `v395_1d_edi_zincir.py` ·
  `v395_kosu_imgring.sh` · `v395_2_10aa_degerler.py` ·
  `v395_3_vmp394_tablo.py` · `v395_4_jmpreg_cozum.py` (+ `v373_diff.py`
  img_rd kanalı yaması: array-tabanlı + bölge filtresi + ertelenmiş değer
  doldurma)
- Çıktılar: `work/v380/` → `v395_uza2_tablo.json` (3.416 site) ·
  `v395_sing_delta.json` · `v395_sing_delta_keylog_uzanti.json` ·
  `v395_sing_delta_edi_zincir.json` · `v395_10aa_degerler.json` ·
  `v395_vmp394_tablo.json` · `v395_jmpreg_cozum.json`; `work/v379/` →
  `v395a_img_okuma.npz` (12,25M kayıt) + v395a koşu kanalları
- `Yontemler.md` → **Y180-Y183** eklendi (katalog Y183'e ulaştı)

---

## SIRADAKİ ADIMLAR (V396 ÖNERİSİ)

1. **SING δ üretiminin .UzA1 katmanına genişletilmesi:** .UzA1 (1.892 bayt,
   runtime'da 120 bayt fark = IAT bölgesi) — .UzA0/.UzA2 dışında kalan üçüncü
   bölümün devirt katkısı.
2. **VMP394 tablosunun motor tüketim-kodu analizi:** 121-bayt pencere
   semantiği — .qWo VM yorumlayıcısının tabloyu nasıl tükettiği (u16'in ne
   seçtiği).
3. **MOB yapısal rezerv 3.845KB bölgesinin SING karşılığı:** V389-3'ün
   rezerv haritası yönteminin SING'e aktarımı (δ-tablosu hazır bekliyor).
4. **(opsiyonel) heap yazma kanalı eklentisi:** "File corrupted" mesajının
   imaj-dışı çözüldüğü belleğe yazma izleme — 0x10aa fazından mesaja giden
   köprü (giriş verisi bu kopyada yoksa negatif sınır kesinleşir).
