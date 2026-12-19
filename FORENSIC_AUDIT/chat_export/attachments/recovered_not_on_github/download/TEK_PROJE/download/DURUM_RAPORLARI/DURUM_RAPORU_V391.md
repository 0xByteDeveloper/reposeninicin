# DURUM RAPORU V391 — NAME-FAZININ TAMAMI MOTOR'SUZ (227'LÜK SERİ) + EL-SIKIŞMA HASH ALGORİTMASI ÇÖZÜLDÜ + KISA İSİMLER GÜRÜLTÜ İSPATLANDI + SING'E DEVİR

**Tarih:** 3 Aralık 2025 · **Sürüm:** V391 · **Önceki:** V390
**Hedef (kullanıcı onayı — V390 önerisi):** (1) name-fazı idiom kataloğu —
385 adımın TAMAMI motor'suz; (2) eips-log çapalı ikinci segment — el-sıkışma
hesap döngüsünün tam-yazmaç izinden algoritmanın türetilmesi; (3) uzak-zincir
kataloğu + SafVM yöntemlerinin SING (Singularity_final) dökümüne devri —
fark tablosu: boru alfabeleri + tramplen adresleri.
**Ek (kullanıcı sorusu):** kısa isim kayıtlarının (KkW65, Y1I., BYi9, iy8a,
jWwh, ukSJ...) kesin sınıflandırması + geriye dönük boşluk taraması.

---

## ÖZET TABLO (V390 → V391)

| Ölçüm | V390 | V391 |
|---|---|---|
| Motor'suz iniş-birebir | 198/385 | **381/385 · iniş-farklı 183 → 0 · seri [93, 36, 227, 25] — 227'lik seri name-fazının TAMAMINI kapsıyor** |
| k-zinciri | 93/93 | **381/381 — sıfır fark** |
| Name-fazı baytkod | "sınıflama eksigi" | **KAPANDI: 16-bit mini-dispatch idiomları D1-D5 + iki gizli SafVM regex bug'ı düzeltildi** |
| El-sıkışma EDX (V379 gözlemi 0x28381adf) | "sözleşme değeri" | **ÜRETİLİR: ~SBOX-CRC(1653 bayt @0x10719ff1) — algoritma + SBOX + statik≡runtime kanıtı (1652/1652 geçiş)** |
| El-sıkışma sözleşmesi | 4 gözlem değeri | **4/4 bileşen mekanik türetildi: EAX=0, ECX=δ(pipe), EDX=~hash, EDI=hash yuvası (0x2f7104)** |
| Kısa isim kayıtları | "şifreli olabilir?" | **GÜRÜLTÜ İSPATLANDI (H2): 20-SEED kalibrasyonu 1.9σ · 00-önek %36 vs %4 · runtime KDF-okuma 0/165** |
| SING tarafı | yalnız import manifesti (V376) | **TAM STATİK DEVİR: 2.106 dispatch site + 1.283 mutasyon-site · uzak-zincir 316/316 · TEK tramplen 0x1045dd13** |
| Boru alfabesi (aile) | MOB: 11 op | **SING ⊂ MOB: 10 ortak op, yalnız 'and'×2 MOB'da — 16-bit D1-D5 ailesi SING'de DE VAR** |
| Yöntemler | 116 | **120 (Y164-Y167)** |

---

## GÖREV 0 — KISA İSİM KAYITLARININ KESİN SINIFLAMASI (Y164)

Kullanıcı sorusu: `mob_sifreli_isim_tablosu_cozuldu` çıktısındaki kısa
kayıtlar (KkW65, Y1I., BYi9, iy8a, jWwh, ukSJ @ 0x1055-0x105c) gerçek
(ikinci şifre katmanı) mı, gürültü mü?

**Beş bağımsız kanıt — hepsi H2 (gürültü) lehine:**
1. **E1 yanlış-SEED kontrol kalibrasyonu:** 20 sahte SEED ile aynı tarama —
   gürültü ortalaması 130.3 (sd 19.3); doğru SEED'in ürettiği 167 isabet
   yalnız **1.9σ** (bir kontrol SEED'i 174 üretti!). Fazlalık istatistiksel
   olarak anlamsız.
2. **E2 mekânsal dağılım:** kısıtların %58-70'i gerçek isim bloklarından
   >16KB uzakta — gürültü profiliyle aynı.
3. **E3 00-önek yapısı (belirleyici):** gerçek isimlerin 9/10'u öncesinde
   ham `00` (önceki dizenin sonlandırıcısı) taşır — uzun isimlerde %36 vs
   kısa isabetlerde **%4** (9× ayrım).
4. **E4 runtime çapraz-referans:** 165 kısa kaydın HİÇBİRİ runtime KDF
   döngüsü tarafından OKUNMADI (0/165); gerçek isimler okundu.
5. **E5 tek katman (V376):** KDF döngüsünün yapısı zaten tek geçişli.

**Hüküm:** 521 kayıt = **354 gerçek uzun isim + 2 gerçek kısa (Sleep ×2) +
165 tarama gürültüsü. İkinci şifre katmanı YOK.** Kullanıcının beğendiği
MoveWindow/CreateEventW listesi tamamdır; kısa kayıtlar tarama yan-etkisidir.

## GÖREV 1 — NAME-FAZI IDIOM KATALOĞU + SafVM2 (Y165)

### 1a. Kök neden (v391_1a_teshis)
Sapma ring-olay #780'de (site 0x10563761) başlıyordu. Ring penceresi eksik
idiomu net gösterdi:
```
movzx ecx, word ptr [esi]   ← 16-bit akış yükleme (SafVM'de YOK)
xor cx, bx                  ← 16-bit keymix (SafVM'de YOK)
xor bx, cx                  ← 16-bit ANAHTAR EVRİMİ (SafVM'de YOK)
```
Name-fazının **16-bit mini-dispatch** döngüsü varmış: kelime yükle → k16
ile karıştır → cx borusu → `k16 ^= cx_final`.

### 1b. İki gizli SafVM bug'ı
`_anahtar_evrim`'in 16-bit satırındaki `.replace(' ', '')` deseni bozuk
(asla eşleşmiyor) ve `_akis_yukle`'in 16-bit formu aynı hatayı taşıyordu —
bu kod yolları name-fazına kadar hiç çalışmadığı için bug'lar gizli kalmıştı.

### 1c. SafVM2 idiom kataloğu (D1-D5)
```
D1  xor/add/sub bx,{ax|cx|dx|si|di}   16-bit anahtar evrimi (yazmaçtan)
D2  xor/add/sub {rg16},bx             16-bit keymix
D3  16-bit neg/inc/dec/not
D4  mov word/byte ptr [esi|edi],{16}  geri-yazma overlay
D5  mov {16},word ptr [esi|edi]       yükleme (regex düzeltmesi)
```

### 1d. Sonuç
```
385 adım:  381 iniş-birebir · 3 yapısal köprü-resync · 1 VM-çıkışı (ret)
seriler:   [93, 36, 227, 25] — 227'lik seri #780-#963 arası,
           yani name-fazının TAMAMINI motor'suz kapsıyor
k-zinciri: 381/381 EŞİT (V390'da 93/93'tü)
```
Kalan tek 'hata' adımı `ret 0x106c8023` bir **VM çıkışı**: çıkıştan hemen
sonra native kodda `mov eax, 0x37a93a62` — V376'da çözdüğümüz isim-KDF'nin
SEED'i. Zincir: VM → register geri-yükleme → ret → native isim-çözümleme.
**385 adım = c-kanal penceresinin TAM motor'suz yeniden-inşası.**

Üç köprünün kaynağı: (1) `cmovbe esi,ecx` bayrak-bağımlı, (2) `mov esi,edx`
bağlam devri, (3) SBOX döngüsü `esi = [esi*4 + 0x10572628]` + `pop esi`
yığından geri-yükleme.

### 1e. Yeni artefakt
**0x10572628 = 256 girişli bire-bir permütasyon SBOX** (el-sıkışma hesap
döngüsünün tablosu — Görev 2'nin anahtarı).

## GÖREV 2 — EİPS-LOG ÇAPALI İKİNCİ SEGMENT: EL-SIKIŞMA HASH (Y166)

### 2a. Keşif
V378k/l/m eips-log'larının 1.653 kaydı, 0x105824ee'deki SBOX döngüsünün
tam-yazmaç dökümü — SafVM köprü-3'ün kaybettiği el-sıkışma hesap döngüsünün
birebir izi.

### 2b. Algoritma (tam çözüldü)
```
hash = 0
her bayt için:  hash = ((hash >> 8) ^ SBOX[(bayt ^ hash) & 0xFF]) ^ SBOX[0]
```
0x10572628'deki 256 girişli SBOX'la çalışan **CRC-tipi yuvarlanan hash** —
V379'da gözlemlediğimiz el-sıkışma sözleşme değerlerini ÜRETEN mekanizma.

### 2c. Doğrulama
- Runtime adım-adım: **1652/1652 geçiş birebir** (kayıt EDX'leri ile).
- Bağımsız statik yeniden-üretim (UNPACKED imaj baytları @0x10719ff1,
  1653 bayt): final hash **0xd7c7e520** — statik ≡ runtime.
- Döngü sonrası: `not edx` → **0x28381adf = V379 sözleşme EDX değeri**;
  `mov [edi], edx` → hash, sözleşme EDI'sinin gösterdiği yuvaya (0x2f7104)
  yazılıyor; sayaç bitti → EAX=0.

### 2d. Sözleşme türetimi (v391_2c — 4/4 EŞİT)
| Yazmaç | Türetim | V379 gözlemi | Sonuç |
|---|---|---|---|
| EAX | döngü sayacı bitti → 0 | 0 | ✓ |
| ECX | δ = pipe([esi]^k) (V388 üretimi) | 0xf36f0eea | ✓ |
| EDX | ~SBOX-CRC(akış) | 0x28381adf | ✓ |
| EDI | hash yuvası | 0x2f7104 | ✓ |

**El-sıkışma protokolü mekanik olarak KAPANDI** — gözlenen sözleşme
değerleri artık girişten türetilebilir.

## GÖREV 3 — SING'E DEVİR: FARK TABLOSU (Y167)

### 3a. Keşif (ön sondaj)
SING'in .UzA0 bölümü (3.47MB, EP 0x5408d3 burada) MOB'un .retard1'iyle
AYNI VM modelini taşıyor: `mov R,[esi/edi]` ×5.611 · `xor ebx,R` ×6.042 ·
`add ebp,R` ×1.932 · `jmp ebp` ×425 · `lea ebp,[imm]` ×21. (Runtime kanal
YOK — taşıma tamamen statik; meşruiyet: v389_1a MOB'da statik-dosya ≡
runtime-dump eşitliğini kanıtlamıştı.)

### 3b. Site→boru envanteri (Y159 taşıması)
```
5.611 [esi/edi] yükleme adayı → 2.106 DISPATCH site + 1.283 mutasyon-only
kuyruk tipleri: push-ebp-ret 1.224 · jmp-ebp 566 · uzak-zincir 316
tekil boru: 212
```

### 3c. Uzak-zincir kuyruk kataloğu (Y161 taşıması)
```
316/316 kuyruk çözüldü · hepsi TEK ortak tramplene yakınsıyor:
  (push-ebp-ret, 0x1045dd13) × 316   ← %100 yoğunlaşma
kuyruk sabit-katkısı: 0 (K=0) · iç-içe δ-segment: 0 · kesin-jcc: 316/316
```
MOB iki tramplen kullanıyordu (0x1070aab2 ×329 + 0x10bc5cd8 ×304); SING
tekle tasarlanmış.

### 3d. MOB ↔ SING fark tablosu (ana teslim — v391_mob_sing_fark.json)
| Ölçüm | MOB (.retard1, 7.01MB) | SING (.UzA0, 3.47MB) |
|---|---|---|
| dispatch site | 2.822 | 2.106 |
| yükleme adayı | 6.882 | 5.611 |
| tekil boru | 299 | 212 |
| kuyruk (pbn/jmp/uzak) | 1.373/816/633 | 1.224/566/316 |
| tramplen | 2 adet (%100) | **1 adet 0x1045dd13 (%100)** |
| boru alfabesi | add·and·bswap·dec·inc·neg·not·rol·ror·sub·xor | aynı eksi 'and' (⊂ MOB) |
| lea ebp,[imm] / kendi-adres | 48 / 4 | 21 / 3 (0x1021c1b7, 0x10269e1a, 0x1040ec87) |
| 16-bit D1-D5 ailesi | VAR (xor bx,R16 ×116...) | **VAR (xor bx,R16 ×112, keymix ×131, mov R16 ×677)** |

**Sonuç:** aynı derleyici/VM çekirdeği, iki ayrı program — SING, MOB'un
katı alt kümesi alfabesiyle tek-tramplen kurulumu. V391-1'de keşfedilen
16-bit mini-dispatch ailesi (D1-D5) aile-geneli bir mekanizma — SafVM2
SING'e doğrudan taşınabilir durumda.

---

## GERİYE DÖNÜK BOŞLUK TARAMASI (kullanıcı önerisi)
Tüm raporlar (V376-V390) ertelenmiş/eksik işler için tarandı. Kalan boşluklar:
1. ~~name-fazı idiom eksikleri~~ → **V391-1 ile KAPANDI** (asıl geri-dönük iş)
2. ~~eips-log ikinci pencere~~ → **V391-2 ile KAPANDI** (el-sıkışma hash'i)
3. ~~SING ≥4-bayt sınıfı (orijinal imaj gerekir)~~ → statik devir V391-3 ile
   ilerledi; yama-sınıfı dışlaması V387-V388'de tamamdı
4. **host bağlamı + dump-sonu 960 bayt** — yapısal/veri eksiği, bu kopyada
   ÇÖZÜLEMEZ (V388 hükmü değişmedi)

## RE DURUMU
**Anlayış ~%99.95 (arttı):** c-kanal penceresinin tamamı (385 adım) motor'suz
yeniden-inşa edildi; el-sıkışma sözleşmesi mekanik üretilebilir; kısa isim
meselesi kapandı; aile (SING) aynı çekirdeği paylaşıyor.
**Tam yeniden-inşa ~%99.93 (arttı):** kalanlar yapısal: (1) host bağlamı
(~516 tembel isim — payload ayrı program, bu kopyada giriş verisi yok);
(2) dump-sonu 960 bayt (veri eksiği); (3) SING runtime kanalları
(koşulursa SafVM2 hazır — V392 önerisi).
**Koşacak yer KALMADI:** tüm MOB kanalları (7 canlı koşu + 5/5 determinizm)
tüketildi; yeni koşu yeni bilgi getirmez.

---

## DOSYALAR
```
scripts/v391_0*.py                    kısa isim sınıflaması (8 betik: kalibrasyon+çapraz+karar)
scripts/v391_1a_teshis.py             kök neden teşhisi (#780 16-bit mini-dispatch)
scripts/v391_1b_safvm2.py             SafVM2 (D1-D5) — 25KB
scripts/v391_1c_kdogrula.py           k-zinciri tam doğrulama (381/381)
scripts/v391_2_elsikisma_hash.py      hash algoritması + 1652/1652 runtime doğrulama
scripts/v391_2b_hash_statik.py        statik≡runtime bağımsız kanıtı
scripts/v391_2c_sozlesme_turetim.py   sözleşme 4/4 türetim tablosu
scripts/v391_3_sing_devir.py          SING'e devir + fark tablosu
work/v380/v391_kisa_isim_karar.json  521 kaydın kesin sınıfı (5 kanıt)
work/v380/v391_safvm2_sonuc.json      381/385 + seriler + idiom kataloğu
work/v380/v391_k_zinciri_dogrulama.json  381/381
work/v380/v391_elsikisma_final.json   algoritma + SBOX + sözleşme türetimi
work/v380/v391_sing_site_boru.json    SING 2.106 sitelik envanter
work/v380/v391_sing_uzak_zincir.json  SING 316/316 kuyruk kataloğu
work/v380/v391_mob_sing_fark.json     MOB↔SING fark tablosu (ana teslim)
download/DURUM_RAPORU_V391.md         bu rapor
download/v391_kritik_bulgular.json    makine-okunur özet
download/Yontemler.md                 Y164-Y167 (120 yöntem)
```

---

## V392 ÖNERİSİ
1. **SING canlı koşusu:** V367 emulator kurulumunu V378 tarzı kanallarla
   (ring + keylog + img-okuma + eips) donat → SafVM2 + uzak-zincir kataloğu
   SING'e doğrudan uygulanır; el-sıkışma sözleşmesinin SING karşılığı
   türetilir (SBOX-CRC çekirdeği ailede ortaksa tek denemeyle görülür).
2. **SING isim-fazı:** MOB'daki name-KDF (SEED 0x37a93a62) ↔ SING KDF
   (SEED 0x343c3dc2, V376) — 16-bit mini-dispatch döngüsünün SING
   karşılığı statik olarak aranabilir (D1-D5 imzaları .UzA0'da sayıldı).
3. **MOB rehberine SING bölümü:** fark tablosu + tek-tramplen tasarımı +
   aile ortak çekirdeği (kullanıcı teslimi PDF).
