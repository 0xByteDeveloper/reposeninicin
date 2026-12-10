# DURUM RAPORU V396 — .UzA1 KATMANI + VMP394 TÜKETİM-KODU + SING REZERV HARİTASI + MESAJ KÖPRÜSÜ

**Tarih:** 4 Aralık 2026 · **Önceki:** V395 (SING δ-üretimi 3.559 olay + 0x10aa değer kanalı)
**Hedef (kullanıcı talimatı):** (1) .UzA1 katmanı (1.892 bayt, runtime 120 bayt fark =
IAT bölgesi) — üçüncü bölümün devirt katkısı; (2) VMP394 tablosunun motor tüketim-kodu
analizi (121-bayt pencere semantiği — u16'in ne seçtiği); (3) MOB yapısal rezerv
3.845KB bölgesinin SING karşılığı (V389-3/V390-2 rezerv haritası aktarımı); (4) heap
yazma kanalı eklentisi — "File corrupted" mesajının imaj-dışı çözüldüğü belleğe yazma
izleme, 0x10aa fazından mesaja giden köprü.

---

## ÖZET

Dört görev tamamlandı. **(1) .UzA1 kapatıldı:** 236 slotluk 8-bayt-adımlı tembel-çözümlemeli
IAT; 120-bayt runtime farkı = 25 slotun stub/shim adresleriyle dolması; 6 okumanın
tamamı .UzA2 VM kodu call-through; devirt katkısı **0 site** (salt veri). **(2) VMP394
tüketim-kodu arandı:** statik başvuru YOK (pdata silinmiş, rip-göreli 0, imm 0 — tüketim
bağlam-göstericileriyle); ama **kayıt-biçimi aile-sürekliliği değer-düzeyinde
kanıtlandı**: SING'in mesaj-yazıcı handler'ı (`mov ecx,[edi]; mov ax,[edi+4]; add
edi,6; mov [ecx],ax`) 6-bayt **{u32 hedef, u16 değer} yaz-kaydı** tüketiyor — VMP394
tablosunun 345.925 girişi AYNI biçim. **(3) SING rezerv haritası çıkarıldı:** .UzA0'da
parçalı **3.028 KB** okunmamış-rezerv (41 bölge; MOB'un tek-parça 3.845 KB'ına benzer
ölçek) + 512 blokta commit-yazarı (kod/akış ince ayrışım); .UzA2 bu koşuda tüketilmiş
(5.752 KB akış). **(4) Mesaj köprüsü POZİTİF kapatıldı:** "File corrupted" mesajı
**yığında** çözülüyor (0x2f6eac — heap değil); üretim = **karakter başına bir
33.934-talimat T-çevrimi** (V394-2'nin 5-alt-fazlı çevrimi!) × 126 karakter; şifreli
şablon **statik dosyada bulundu** (0x10ae1b4a, 126 u16, imleç çevrim-başı +2 bayt).
T8'in "negatif sınırı" değer-düzeyi **pozitif** köprüye dönüştü. Yöntem kataloğu
**Y187'ye** ulaştı.

---

## GÖREV 1 (V396-1) — .UzA1 KATMANI: ÜÇÜNCÜ BÖLÜM KAPATILDI

`v396_1_uza1_katman.py` — statik anatomı + runtime farkı + süpürme + okuyucular:

| Ölçüm | Sonuç |
|---|---|
| yapı | 1.892 bayt = **236 slot × 8-bayt adım** · entropi 0,558 |
| statik dolu | 89 nonzero bayt (çözülmemiş gösterici-artıkları) |
| runtime farkı | **120 bayt** = 25 slot (slot 0-24; ofset 0x0-0xc3) |
| çözülen değerler | 11 sahte-DLL stub (0x77xxxxxx) + 9 API shim (0xF001xxx) + 5 diğer |
| süpürme (V394-1 yürüyüşçüsü) | **0 dispatch + 0 mutasyon** — δ-boru sitesi yok |
| runtime okuyucular | **6 okuma** — tamamı .UzA2 EIP'li call-through |

Okuyucu eşlemesi (v396a oku_pencere kanalı — yeni): LocalAlloc@#54.726 (0x10758912) ·
GetModuleHandleA@#101.192/114.608/140.337.532 (0x10775c0a) · GetModuleFileNameW@#132.1M
(0x1063f5f3) ve @#139.8M (0x105b7719) — api_insn kanalının 7 çağrısıyla birebir uyumlu.

**Hüküm:** .UzA1 = SING'in tembel-çözümlemeli IAT'ı. Üç bölümen oluşan SING haritası
tamamlandı: **.UzA0 (çiftlik-kopya 1 + rezerv) · .UzA1 (IAT — veri) · .UzA2 (çiftlik-kopya
2 + tüketilmiş akış)**. Devirt envanteri değişmedi (6.832 giriş).

---

## GÖREV 2 (V396-2) — VMP394 TABLOSUNUN MOTOR TÜKETİM-KODU

`v396_2_vmp394_tuketim.py` — tablo yeniden-inşa + yapı testleri + tüketici arama +
pencere karşılaştırma:

### 2a. u16 yapısı (yeni ölçümler)

- **u16 ardışık %90,1 ARTAN** (311.812 artan / 33.607 azalan) — ama global ileri-sayaç
  değil (toplam ilerleme 737M ↑ = 737M ↓ — simetrik salınım).
- **48.204 faz** (|sıçrama|>10K sınırları): ort 7,2 giriş/faz; faz-içi monoton artış
  (adım 4-25), faz-sınırlarında sıçrama.
- Aynı-bayt koşularında u16 artan; **aynı görece-ofsetin çapraz-blok girişleri tablo
  sırasında komşu** (0x80312 → 0x100312 → 0x18030c...).
- Küme ofset-histogramları orantılı DEĞİL (Pearson 0,44-0,55) — her kümenin kendi
  ziyaret dağılımı.
- Pencere-disiplin MÜKEMMEL: 345.925 girişin tamamı kendi 121-bayt penceresi içinde
  (yalnız 2 gürültü).

### 2b. Hipotez elemeleri (hepsi ölçümlü)

| Hipotez | Test | Sonuç |
|---|---|---|
| sarılı konum-sayacı (olay-günlüğü) | u16[i+1]=u16[i]+1 mod 2¹⁶ | %0,01 → RED |
| tablo-indeks türevi | u16 = i mod 2¹⁶ | %0,00 → RED |
| tur-atlamalı pencere taraması | ofset-fark dağılımı | simetrik ±k → RED |
| ölçekli şablon (küme-histogram orantısı) | Pearson | 0,44-0,55 → RED |
| u16 = yazılan SON değer (son-yazma testi) | u16 == .text[RVA:RVA+2] | %0,00 (düşük bayt %0,85 = rastgele) → RED |

### 2c. Tüketici arama (negatif sonuç = kanıt)

- **.pdata tamamen silinmiş** (79.934 giriş, 0 geçerli — kendi-korumasında unwind
  dizini boşaltılmış).
- .text → tablo rip-göreli başvuru: **0**. .qWo → tablo: 4 (tamamı tablo-içi bayt
  gürültüsü). .rdata qword gösterici: 1 → **dize yanlış-pozitifi** (UTF-8 isim).
- imm32/imm64 taraması (tablo-baş RVA, giriş-sayısı 0x54815, bayt-uzunluğu): **0**.
- **Motor düzeni çözüldü:** thunk bölgesi (.qWo+0x2c000-0x3f424: `push rbp; sub
  rsp,0x20; mov rbp,rdx; call <motor>`) → motor işlevleri .qWo+0x0-0x2c000'de
  (+0xf5b0, +0x1fbd8, +0x17300, +0x21ca0...); motor işlevleri tabloya rip-göreli
  BAŞVURMUYOR — erişim **bağlam-yapısı göstericileriyle** ([rax+0xc0] sınıfı),
  çalışma-zamanında hesaplanıyor.

### 2d. Kayıt-biçimi aile-sürekliliği (GÖREVİN BEKLENMEDİK MEYVESİ)

V396-4'ün SING mesaj-yazıcı handler'ı (aşağıda) tablonun biçimini açıkladı:
`mov ecx,[edi]; mov ax,[edi+4]; add edi,6; mov [ecx],ax` — **6-bayt {u32 hedef, u16
değer} yaz-kaydı** akışı. VMP394 tablosu = aynı biçimin 345.925 girişlık statik
 örneği. u16 = yazılacak değer — ama son-yazma testi negatif olduğundan **yazım anında
anahtar-dönüşümü** uygulanıyor (SING'de kayıtlar çözülüp yığına kurulduktan sonra
yazılıyor — VMP394'te aynı mimarinin motor-tarafı varyantı).

**Hüküm:** tüketim-kodu statik-başvurusuz (mutasyonlu motor + bağlam-göstericileri) =
dürüüst sınır; {adres, u16} **yaz-kaydı mimarisi aile-genelliği değer-düzeyinde
kanıtlandı** (MOB mini-IAT / SING yaz-kaydı handler'ı / VMP394 345K tablo — ölçekten
bağımsız aynı slot ailesi).

---

## GÖREV 3 (V396-3) — SING REZERV HARİTASI (Y163 aktarımı)

`v396_3_rezerv_harita.py` — 4KB ızgara: site yoğunluğu (6.832 envanter) × entropi ×
sıfır-oranı × runtime-okuma (v396a sayfa sayaçları):

**Kalibrasyon (v396-4 bulgularıyla — gerçek akış blokları):** 0x10aa1000 (29.532
okuma) · şifreli-şablon sayfası 0x10ae1000 (4.350 okuma) · mesaj-fazı 3 sayfası
(44-61K okuma) — hepsi "akış-tüketilen" sınıfına düştü ✓.

| Bölüm | okunmamış-rezerv | akış-tüketilen | handler-havuzu | diğer |
|---|---|---|---|---|
| .UzA0 (847 blok) | **757 (3.028 KB, 41 bölge)** | 0 | 41 (164 KB) | 49 |
| .UzA2 (1.777 blok) | 0 | 1.438 (5.752 KB) | 338 (1.352 KB) | 1 |

- .UzA0 rezerv bölgeleri: en büyükler 0x101e1000-0x1021e000 (244 KB) ·
  0x10376000-0x103ae000 (224 KB) · 0x103b9000-0x103ec000 (204 KB) — entropi 7,81-7,89.
- **Rezerv bloklarının 512/757'sinde commit-yazarı (xor_eip) var** — handler
  yazarları rezerve uzanıyor: MOB'un "kod ve akış coğrafi ayrışımı" dersi SING'de
  ince-ölçekli varyantla geçerli.
- **MOB ↔ SING:** MOB tek-parça 3.845 KB (949/961 blok akış-adayı, ent 7,954) ↔ SING
  parçalı 3.028 KB (.UzA0) — benzer ölçek, farklı coğrafya; SING'in .UzA2'si bu
  koşuda tüketilmiş durumda (%80,8 — V395-2).

---

## GÖREV 4 (V396-4) — HEAP YAZMA KANALI + MESAJ KÖPRÜSÜ: POZİTİF KAPANIŞ

`v396_kosu_a2.sh` → **v396a koşusu** (543,2 sn; v395a ile birebir deterministik —
crash/olay/keylog/sayfa-sayaç/img-kuyruğu tamamı doğrulandı) + üç yeni kanal
(yaz-pencere, oku-pencere, heap-ring; `v373_diff.py` yamaları).

### 4a. Mesaj nerede çözülüyor? — YIĞIN

- NtRaiseHardError @#141.307.785 parametreleri: UNICODE_STRING-1 = **0x2f6eac**
  (252 bayt = 126 wchar = mesaj), UNICODE_STRING-2 = 0x2f6dfc (42 bayt = modül adı,
  GetModuleFileNameW #2 çıktısı).
- **Heap yazma kanalı: 1.080 kayıt** (KSD 952 · TEB 115 · 0x401000-24'te VM defterleri
  12 · sahte-DLL 1) — **mesaj-yazması 0**. Mesaj heap'te değil, yığında üretiliyor.

### 4b. Üretim mekaniği — KARAKTER BAŞINA BİR T-ÇEVRİMİ

Yaz-pencere kanalı (#135,5-136,25M TÜM yazmalar, 30.320 kayıt) mesaj tamponuna
**2-bayt yazmalar** yakaladı:

```
#135.500.250 · 0x2f6eac = 'F'      (eip 0x10781d01)
#135.534.184 · 0x2f6eae = 'i'      (+33.934 talimat)
#135.568.118 · 0x2f6eb0 = 'l'      (+33.934)
...  her karakter TAM +33.934 talimat ...
```

**33.934 = V394-2'nin T-çevrimi** (5-alt-faz: 12.854+2.628+2.128+2.613+13.711 —
"MOB mesaj çevriminin %101,3'ü" ölçümüyle aynı)! 126 karakter × 33.934 = 4,27M talimat
= mesaj-fazı (#135,5-139,75M). **5-alt-fazlı çevrim = bir UTF-16 karakterin
şifre-çözme çevrimi.**

### 4c. Yazıcı handler — yaz-kaydı mimarısı

`0x10781cf3-d01` (.UzA2): `mov ecx,[edi]; mov ax,[edi+4]; add edi,6; mov [ecx],ax`
— VM çalışma-belleğinde kurulan 6-bayt {hedef, değer} kaydını işler (V396-2 ile
aile-kanıtını oluşturur).

### 4d. Şifreli şablon — STATİK DOSYADA BULUNDU

Çevrim-1 ↔ çevrim-2 img-okuma differansiyeli: **1.217 ortak adres + TAM OLARAK 1
ilerleyen adres** (0x10ae1b4a → 0x10ae1b4c) = **şifreli akış imleci**. Şablon:
0x10ae1b4a'dan 126 u16 — **statik dosyayla birebir aynı** (ilk 16 birim: 0x7bec,
0xf766, 0xee71, 0xdc07...).

### 4e. Anahtar yapısı

- **Keylog (202.104 EBX değişimi, #135M+) çevrimler-arası TAM PERİYODİK** (çevrim
  başına 1.157 kayıt, birebir) → karakter farkı girdiden (şifreli birimden) akar.
- ks[k] = ct[k]^pt[k]: faz-yerel-monoton yapı + 8-çevrim-yakın yineleme — 32-bit
  boru zincirinin 16-bit görünümü; sabit-XOR, rotl-KDF ailesi, 8-bit şerit, tek-op
  dönüşümlerinin hepsi RED (ölçümlü).

### 4f. 0x10aa fazıyla ilişki + hüküm

0x10aa1000 okumaları: #67-72M'de 57.440 (erken denetim) + #140-141,3M'de 25.436 (son
denetim); **mesaj-fazında 0**. Yapı: **aynı 33.934-çevrim makinesi** iki ayrı iş için
çalışıyor — mesaj-fazı (126 çevrim = şifre çözme) + 0x10aa fazı (~78 çevrim =
dosya-bütünlük kapısı denetimi) → denetim başarısız → NtRaiseHardError(hazır mesaj).

**T8 köprüsü DEĞER-DÜZEYİNDE ve POZİTİF kapatıldı:** mesajın şifreli şablonu bu
kopyada MEVCUT (imajda, statik); üretim tamamen bu kopyada izlendi (şablon → T-çevrim
makinesi → yığın → API). "Girdi verisi yoksa negatif sınır kesinleşir" sorusunun
cevabı: **girdi verisi VAR — köprü kuruldu**; kalan tek açık nokta anahtar-evrim
formülü (V397: TRACE-pencereli koşu + Y180 emülatörüyle yeniden-oynatma).

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V395 | V396 |
|---|---|---|
| SING .UzA1 | "üçüncü bölüm" (sınıf bilinmiyordu) | **IAT — 236 slot, 6 okuyucu, 0 devirt sitesi — kapatıldı** |
| SING rezerv | (yok — MOB'da vardı) | **.UzA0 3.028 KB parçalı rezerv + kod/akış ayrışımı ölçüldü** |
| SING 0x10aa/mesaj | tablo statik, mesaj imaj-dışı | **şifreli şablon statik (0x10ae1b4a) · 1 karakter/T-çevrimi · yazıcı handler · köprü POZİTİF** |
| VMP394 tablo | 345.925 giriş, u16 bilinmiyor | **u16 yapı testleri + 5 hipotez elemesi + motor düzeni + {adres,u16} yaz-kaydı aile-ortaklığı** |
| Koşu altyapısı | img-ring (12M) | **+ yaz-pencere/oku-pencere/heap-ring kanalları (env-kapılı) + RINGEIP kapısı** |

---

## TESLİMATLAR

- `DURUM_RAPORU_V396.md` (bu dosya) · `v396_kritik_bulgular.json`
- Betikler: `v396_1_uza1_katman.py` · `v396_2_vmp394_tuketim.py` ·
  `v396_3_rezerv_harita.py` · `v396_json_yaz.py` · koşu: `v396_kosu_a.sh` /
  `v396_kosu_a2.sh` / `v396_kosu_zaman.sh` (+ `v373_diff.py` V396 kanal yamaları:
  yaz-pencere/heap-ring/oku-pencere/olay-buf/RINGEIP-kapısı)
- Çıktılar: `work/v380/` → `v396_uza1_katman.json` · `v396_vmp394_tuketim.json` ·
  `v396_rezerv_harita.json` · `v396_mesaj_koprusu.json` · `v396_kritik_bulgular.json`;
  `work/v379/` → v396a koşu kanalları (yaz_pencere 30.320 · oku_pencere 6 ·
  olay_buf 2 · heap_yaz 1.080 · keylog 202.104 · img_okuma 12.253.604)
- `Yontemler.md` → **Y184-Y187** eklendi (katalog Y187'ye ulaştı)

---

## SIRADAKİ ADIMLAR (V397 ÖNERİSİ)

1. **Mesaj anahtar-evrimi formülü:** TRACE-pencereli koşu
   (V373_TRACE_FROM=135400000, ~1M satır) + Y180 yazmaç-emülatörüyle mesaj-fazının
   tam yeniden-oynatması → ks formülü (ct→pt dönüşümü) — 126 karakterlik doğrulama
   seti hazır.
2. **0x10aa fazının ikinci dizisi:** #67-72M'deki 57.440 erken tablo okumasının
   karakterizasyonu (ilk denetim mi? aynı çevrim makinesi mi?) — img kanalında
   verisi hazır.
3. **VMP394 motor-işlev deobfuskasyonu:** .qWo+0x0-0x2c000 motor işlevlerinin
   (thunk hedefleri) bağlam-yapısı çözümlemesi — tablo tüketim talimatının bulunması.
4. **SING .UzA0 rezervinin δ-üretimiyle ilişkisi:** 41 rezerv bölgesinin hangi
   fazlarda (hangi anahtar-zincirleriyle) tüketileceği — rezerv = bekleyen şifreli
   akış hipotezinin sinanması.
