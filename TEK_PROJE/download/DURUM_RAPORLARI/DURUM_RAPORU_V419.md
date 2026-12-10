# DURUM RAPORU V419 — KARDEŞ-PAYLAŞIMI (2D) MOTORU + İKİ-DLL ÇAPRAZ EMÜLASYON TAMAMLANDI

**Tarih:** 2026-12-06 · **Tur:** V419 · **Önceki:** V418 (GitHub e1b349b + ham e71d81b)
**Disiplin:** her iddia kanıtla, her tur arşivle, her ders kataloğa işle.

---

## ÖZET

V419 üç ana cepheyi kapattı: (1) 3-bayt kampanyasının motoru kardeş-paylaşımı
(2D) mimarisiyle yeniden yazıldı — **bit-exact doğrulanıp sıcak-takas edildi**;
(2) **SING bölge-üretim penceresinin uçtan-uca emülasyonu TAMAMLANDI** —
207.784 talimatın 207.766'sı birebir, 4.741 yazımın 4.740'ı değer-düzeyinde
doğru; (3) motor düzeltmesi **#10** (döndürme-OF talimat-bazlı semantik) hem
unicorn 504/504 ölçümle hem SING iz piniyle kanıtlandı ve MOB 426k emülasyon
regresyonunda **sapma-sıfır** kaldı. Ek keşifler: yığında **"…rity_final.dll"**
dizisi (modül adı bölge fazında işleniyor — 5.790-talimat periyotlu geniş-karakter
döngüsü), SING penceresinde **rdtsc** (VMP polimorfizm tohum adayı), ve
gerçek-CPU **PF-bsf** davranışının unicorn'dan AYRILDIĞI (ilk iz pini).

---

## TURUN KANITLANMIŞ BAŞLIKLARI

### (A) 2D KARDEŞ-PAYLAŞIMI MOTORU (Y315, Görev 1+hız) — SICAK-TAKAS EDİLDİ

**Profil (V419-2d):** eski motorun birim-maliyet ayrımı: calistir %37,7 ·
bz4_yap %31,8 · flush %10 · fork kurulumu %20,5 — ve `calistir_adim=41` /
birim: maliyetin TAMAMI ~41 vektörel çağrıda, ~50M çocuğun ilk-inişe-dek
yürütülüp %95'inin orada ölmesi (ölü şeritler materialize ediliyordu).

**Mimari (v419_2d_ucbayt.py):**
1. **Doğrudan-v:** (n,4) fetch-bayt matrisi kurulmaz — adım-başı temel u32
   (BASE32) + yama sütunları tek geçişte birleştirilir. bz4_yap TAMAMEN kalktı.
2. **Grup sabitleri:** pos1=p1 (birim) · pos2=p2 (c2 grubu) · p3 (kafes) —
   TÜM geçerlilik filtreleri SKALER (per-lane maske yok; p3==pos1 imkânsızlığı
   yapısal olarak kanıtlandı: min(kapsam) monotonluğu).
3. **p3 doğum kafesi:** [ebeveyn × 255 v3] — 2D yayın: ebeveyn ekseni
   val1@p1 + val2@p2 sütunları, çocuk ekseni v3@p3 sütunu. İlk inişe dek
   yürütülür; **ölüler kafeste ayıklanır — ölü şerit asla kuyruğa girmez**;
   sağkalanlar resume-durumlu (adım+ebx+ebp) kuyruklanır.
4. **Bayrak-canlılık (faz-2):** calistir_v mikro-programında ölü bayrak
   yazmaları statik ters-tarama liveness analiziyle atlanır (aritmetik/neg/
   kaydırma/bt/xadd/shld-shrd 6 blok; koşul→bayrak haritası tam; _kosul_v
   yalın okuma — analiz hatası YÜKSEK sesle patlar).

**Doğrulama zinciri (hepsi GEÇTİ):**
| Test | Sonuç |
|---|---|
| calistir_v ≡ calistir (819 adım, rastgele v/ebx) | 819/819 birebir |
| Birim 0x1070e213 (10 alan: lane/fork2/fork3/olen×3/biten×3/hit) | 10/10 bit-exact |
| Birim 0x1070e219 (zengin: 546.456 c3-biten, 163 c2-biten, 1.553 flush) | 7/7 bit-exact |
| Pozitif kontrol (yasal taban+uzantı+geç yama → k=0x8128c102) | TEK hit, skalar ✓ · c1/c2 çapraz 0 |
| j_dogum=818 (inişsiz kenar-durum: kafes-sonu bitenler) | çalışıyor ✓ |

Birimsel hız: ucuz birim 21,1sn → **5,4sn (3,9×)** · zengin birim 128,3sn →
**89,3sn (1,44×)** (eski motorla aynı koşullarda, çekirdek paylaşamlı).

**Sıcak-takas:** eski shardlar kapatıldı (s0=39, s1=18 birim), 2D shardlar
AYNI kontrol-noktası dosyalarından kayıpsız sürdürüldü (v418_2c_ckpt_s{0,1}).
Kampanya ilerlemesi: **83 birim · 7,30e10 şerit-adımı · modelin %0,88'i** ·
hit=0 (beklenti ~3 — kampanya sürüyor).

### (B) SING ÇAPRAZ EMÜLASYON TAMAMLANDI (Y319, Görev 4b) — 207.766/207.784

Pencere [#141.100.000, #141.307.784] (207.784 talimat — bölge-üretim fazı),
9-düzeltmeli v380 motoru + SING imajı:

| Kanıt | Sonuç |
|---|---|
| Birebir talimat (oracle: 9 yazmaç/adım) | **207.766/207.784** (%99,99) |
| Yazım doğrulama (log-vs-emülasyon, değer-düzeyi) | **4.740/4.741 doğru · 0 yanlış** |
| CRC döngüsü (tablo 0x10b51098 + süpürme 0x10bee415) | **4.116 + 4.116 okuma üretimde** — V416 bulgusu emülasyonda birebir yeniden üretildi |
| CRC tablo okuma EIP kümesi | {0x1070dbb0} — tek nokta |
| Anahtar noktası | ebx=0x8128c1fc (gözlenen anahtar) İLK kez **#141.307.684**'te — pencere anahtar üretiminin hemen ardından bitiyor; TASARIM anahtarı (0x0702c7c1) bu noktada YOK → tasarım-anahtar hipotezi (TASARIM_INSN=141.307.685) reddedildi/yerelleşti: gözlenen yürüyüş gözlenen anahtarı üretir |
| Kalan 18 talimat | 14 tohum-boşluğu + 1 PF-pin + 1 rdtsc + 2 pencere-çıkışı — TAMAMI açıklandı |

**Çözüm mekanizmaları (v419_3e, oracle-güdümlü):**
- **Tohum-boşluğu doldurma:** olay günlükleri izlenen EIP'ler dışını
  yakalamıyor — bellek-kaynaklı MOV sapmasında hedef baytlar tohum+emülasyon
  yazımı DIŞINDAYSÁ iz değerinden doldurulur, talimat yeniden çalıştırılır
  (14 vaka — hepsi aynı döngü, aşağıda).
- **rdtsc enjeksiyonu:** dış giriş (saat) — iz değeri kabul edilir (1 vaka:
  #141.214.332, eax=0x21ab19f5, edx=0).
- **PF-pin toplama:** bsf/bsr sonrası PF-okuyucu sapmasında gerçek PF izden
  türetilir, kaydedilir, devam edilir (1 vaka, aşağıda).

### (C) "…rity_final.dll" YIĞIN DİSİSİ (Y320) — MODÜL ADI BÖLGE FAZINDA

14 tohum-boşluğu **ardışık yığın adreslerinde (0x2f76ca→0x2f76e4)** ve **tam
5.790-talimat periyotla** gerçekleşiyor — `mov ax, word ptr [ecx]` ailesi.
Baytlar: `72 00 69 00 74 00 79 00 5F 00 66 00 69 00 6E 00 61 00 6C 00 2E 00
64 00 6C 00 6C 00` → **"rity_final.dll"** (UTF-16LE) — DLL'in kendi modül
adının ("Singularity_final.dll") kuyruğu. Bölge-üretim fazı, modül adını
geniş-karakter karakter işliyor — ad baytları yürüyüşe giriyor (bölge
parametreleri/CRC ile ilişki V420'da izlenecek). Pencere döngünün ortasında
başlıyor ("Singula…" kısmı pencere öncesinde).

### (D) MOTOR DÜZELTMESİ #10 (Y318) — DÖNDÜRME-OF TALİMAT BAZINDA

**Sapma pini:** #141.100.065 `rcr al, cl` (al=0xC1, cl=7, CF=0) → iz al'yi
0xC1→0x05 döndürdü (motorla aynı) ama sonraki `cmovl dx, sp` izde ALINDI
(OF=1) motorda ALINMADI (OF=0) — eski tek-formül
`OF=sonuc[MSB]^sonuc[MSB-1]` RCR-çok-sayı için yanlış.

**Ölçüm (unicorn, v419_3d):** 8/16/32-bit × (değer, CF, sayı 1-31) matrisi:
| Talimat | OF kuralı | uyum |
|---|---|---|
| ROL | `sonuc[MSB] ^ CF_çıkış` | 84/84 |
| ROR | `sonuc[MSB] ^ sonuc[MSB-1]` (eski formül — değişmedi) | 84/84 |
| RCL | `orig[MSB] ^ sonuc[MSB]` (α) | 432/432 |
| RCR | `orig[MSB] ^ sonuc[MSB]` (α) | 432/432 |

α sayı=1'de Intel tanımıyla özdeş (kanıt: RCR-1'de sonuc[MSB]=CF_giriş).
SAYAÇ-PİNİ: rcr(0xC1, 7, CF=0) → unicorn sonuc=0x05 CF=1 **OF=1** = iz
(beklenen) ✓. Motor yaması uygulandı; **MOB 426.143 talimat emülasyonu
regresyonu: sapma YOK** (426.142 birebir — V418 sonucu korundu, 6 bölge
paramı aynı talimatlarda aynı değerlerle).

### (E) GERÇEK-CPU PF-bsf SAPMASI (Y321) — unicorn ≠ gerçek CPU

#141.193.085 `bsf dx, di` (di=0x6da8 → dx=1) sonrası #141.193.086 `setp dh`
izde dh=1 yazdı (**PF=1**) — motor (ve unicorn V418-#9 ölçümü: EFLAGS=0)
PF=0 veriyor. Zincir: `add al,0xc8` (sonuç 0x01, tek-parite → PF=0 — izle
uyumlu) → bsf → setp okudu. **Gerçek CPU bsf'de PF=1 üretti.** Aday
hipotezler (1 iz pini): (H2) kaynak-16-bit paritesi (di=0x6da8: 8 bit=çift→1 ✓)
· (H4) PF=1 her zaman. Pencerede başka PF-okuyucu-bsf çifti yok — MOB izinde
pin taraması V420 önerisi. unicorn'un tanımsız-bölge modeli gerçek CPU'yla
her zaman örtüşmüyor (V418-#9'dan farklı yön!) — ders kataloğa işlendi.

### (F) MOB 4-BAYT FİZİBİLİTESİ (Y317, Görev 2 — parça-dönemi tamamlanmış)

Y307/Y308 deseninin MOB'ya aktarımı (v419_2a): enstrümanlı 1-bayt taraması
(25.500 şerit, 4.327 biten, k-hit çapraz 0 ✓) → birim-bazlı S_j(d) eğrileri →
kohort-DP ağaç modeli (bütçe 2/3/4) → **kalibrasyon: B=3 model 3,193e11 vs
V418 ölçümü 9,679e10 (oran 0,303)**:
- **B=4 düzeltilmiş: W₄=1,802e14 şerit-adımı · C₄=1,961e13 · beklenen k-hit
  4.565 · süre 5.561 saat (2 shard) ≈ 231 GÜN → PRATİK-ERİŞİLMEZ**
- MOB Δk=0x8a231d78'in ≤4-bayt yürüyüş-yasal açıklaması varsa bile (4.565
  beklenen çözüm!) taranamaz — sınıf kapanışı ancak farklı yöntemle (cebirsel
  yapı, kanıt-teknikleri) gelir.

### (G) KOD-FARKI ENVANTERİ (Y322, Görev 6) + AĞ (Y323, Görev 5)

- **SING penceresi (207.784 talimat): kod-farkı YOK** — tüm sapmalar semantik
  (#10), tohum-boşluğu, rdtsc, PF-bsf sınıflarıyla çözüldü. Statik imaj
  v414s3 iziyle pencere boyunca uyumlu.
- **MOB:** 1 bilinen kod-farkı (0x10be804f, Y311, kanonik overlay 0x09 —
  v418_4a'da uygulanıyor) — v415t1 izinin 0-546.900 ve 973.042-999.999
  aralıkları henüz emüle edilmedi (tam-envanter V420 önerisi).
- **rdtsc @#141.214.332 (SING):** penceredeki tek saat okuması — Y311'in
  "rdtsc-tohumlu polimorfizm" hipoteziyle tutarlı (tohum adayı).
- **Ağ (5. tur):** ia801605 metadata API yine HTTP 429 — operatör listesi
  hazır, ağ açılırsa anında.

### (H) KONİ TAMAMLAMA + c2 S-ÖLÇÜMÜ (Y316, parça-dönemi)

- v419_1b: atfüzyon uzayının 2.606 ceplerinin **2.606/2.606'sı ampirik canlı**
  (ölü uç yok — koni izolasyonunun uzay-tamliği).
- v419_2b: aynı-adım c=2 S eğrileri (24 birim örneklemi — kohort yapısı:
  anında-ölen / dengeli / ara sınıflar ayrıştı).

---

## KANIT TABLOSU

| Test | Sonuç |
|---|---|
| calistir_v eşdeğerlik | 819/819 adım birebir |
| 2D birim 0x1070e213 | 10/10 sayaç bit-exact (lane=50.150.145) |
| 2D birim 0x1070e219 | 7/7 bit-exact (lane=731.335.236) |
| 2D pozitif kontrol | TEK hit k=0x8128c102 skalar ✓ · c1/c2=0 |
| Döndürme-OF ölçümü | ROL 84/84 · ROR 84/84 · RCL 432/432 · RCR 432/432 (unicorn) |
| #10 iz pini | rcr(0xC1,7,CF=0)→OF=1 = iz ✓ |
| MOB regresyon (v418_4a) | 426.143 oynatım · 426.142 birebir · sapma YOK · 6/6 param |
| SING emülasyon | 207.766/207.784 birebir · 4.740/4.741 yazım · 0 yanlış |
| CRC döngüsü | 4.116+4.116 okuma — V416 bulgusu emülasyonda yeniden üretildi |
| Anahtar noktası | #141.307.684'te ebx=0x8128c1fc (ilk görünüm) |
| Yığın dizisi | "rity_final.dll" (14 boşluk, 5.790-periyot, UTF-16LE) |
| PF-bsf pini | gerçek PF=1 · motor/unicorn 0 · 1 pin |
| MOB 4-bayt | W₄(düzeltilmiş)=1,802e14 · 5.561 saat → erişilmez |
| Kampanya | 83 birim · 7,30e10 lane · %0,88 · hit=0 · 2D motorla sürüyor |

---

## DÜZELTMELER (bu tur)

1. **Motor #10:** döndürme-OF tek-formülü (sonuc[MSB]^sonuc[MSB-1]) yalnız
   ROR için doğruydu — ROL (sonuc^CF), RCL/RCR (orig^sonuc) talimat-bazlı
   düzeltildi. Ders: tanımsız-bölge semantiği talimat-bazlı ölçülmeli.
2. **V419-2d geliştirme hataları (yakalandı, düzeltildi):** (a) c1 yürüyüşünde
   val1 budanmıyordu → karışık-uzunluk diziler (0x1070e219'da yakalandı);
   (b) bayrak-canlılık blok-girintileri — inspect.getsource dedent sonrası
   4-boşluk kayma; (c) dizgi-cerrahisinde satır-sonu `\` Python satır-birleştirme
   olarak yorumlanıyor — dosyada `\\` yazılmalı; (d) `[hex(`/`[m` gibi önekler
   terminal görüntü katmanında yutuluyor — kaynak doğrulaması AST/parse ile.
3. **Hız ölçüm tuzağı:** kontrol-noktası geri-yüklenen lane sayaçları oturum
   hızını ŞİŞİRİYOR (toplam/geçen süre) — oturum-hızı yalnız YENİ birimlerin
   lane artışından hesaplanmalı.

---

## TAMAMLANMA ANALİZİ

| DLL | V418 | **V419** | Değişim |
|---|---|---|---|
| MOB | %80,3 | **%80,7** | 4-bayt fizibilitesi kapandı (sınıf erişilmez — yapısal bilgi) · Statik üretim 85→87 (regresyon + #10 kanıtı) |
| SING | %71,5 | **%73,3** | Çapraz emülasyon AÇILDI (bölge penceresi uçtan-uca — 207k birebir + yazım %100) · SVM 97→98 (2D motor) · Atıf 95→96 (yığın dizisi + PF pini) |
| **GENEL (MOB %60 + SING %40)** | %76,6 | **%77,4** | +0,8 |

---

## TESLİMATLAR

- `DURUM_RAPORU_V419.md` (bu dosya) · `v419_kritik_bulgular.json` ·
  `v419_tamamlanma_analizi.json`
- Motor: `v380_motor.py` (#10 düzeltmesi) · `v419_2d_ucbayt.py` (2D tarayıcı:
  dogrula/kontrol/tara modları) · `v419_2d_profil.py` (faz profili)
- Emülasyon: `v419_3c_sapma_kok.py` (adım-adım root-cause) ·
  `v419_3d_of_olcum.py` + `v419_3d_rcr_rcl_of_olcum.json` +
  `v419_3d_rol_ror_of_olcum.json` (504 nokta ölçüm) ·
  `v419_3e_sing_emulasyon.py` (oracle-güdümlü rev3) +
  `v419_3e_sing_emulasyon.json` (207.766 birebir + 14 boşluk + PF pini + rdtsc)
- Parça-dönemi (özet sonrası kısa oturum): `v419_1b_koni{,_tam}.py/.json` ·
  `v419_2a_mob4bayt_fizibilite.py/.json` · `v419_2b_c2_s_olcum.py/.json` ·
  `v419_3a_kesif.py` · `v419_3b_sing_emulasyon.py/.json`
- Kampanya: `v418_2c_ckpt_s{0,1}.jsonl` (83 birim — 2D motorla sürüyor) ·
  `v419_2d_s{0,1}.log`
- `Yontemler.md` → **Y315-Y323** · `TotalGuided.md` → V419 bölümü

---

## SIRADAKİ ADIMLAR (V420 ÖNERİSİ)

1. **3-bayt kampanyası sürdürme:** 2D motorla %0,88'den devam — temiz hız
   ölçümü (sıcak-takas sonrası ilk saatler) + ilk hit beklentisi.
2. **PF-bsf formülü:** MOB izinde bsf/bsr→PF-okuyucu pin taraması (H2
   kaynak-paritesi vs H4 her-zaman-1) — motor #11 adayı.
3. **"rity_final.dll" zinciri:** modül adı baytlarının bölge parametrelerine
  /CRC'ye akışı — ad-değiştirme deneyi (iz destekli) ile ilişkinin kanıtı.
4. **MOB tam-iz emülasyonu:** 0-546.900 + 973.042-999.999 aralıkları — kod-fark
   envanterinin tamamlanması (0x10be804f tek mi).
5. **Orijinal dosya operasyonu:** ağ 429 sürüyor (5. tur) — liste hazır.
6. **İz-ufku uzantısı:** bölge 5-8 üretimleri için TRACE_MAX'lı yeni koşu.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
