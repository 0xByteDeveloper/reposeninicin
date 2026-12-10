# DURUM RAPORU V394 — SING BÖLÜMÜ AÇILIŞI: STATİK DEVİRT TABLOSU + 0x10AA ÇÖZÜMLEMESİ + ÜÇÜNCÜ-ÖRNEK AİLE SINAVI + FARM KARŞILIĞI

**Tarih:** 4 Aralık 2026 · **Önceki:** V393 (MOB %100 kapanışı, geçiş onaylı)
**Hedef (kullanıcı talimatı):** (0) MOB'da en ufak boşluk/hata kalmadığının geriye
dönük sağlaması; (1) TotalGuided.md — sıfırdan V394'e kronolojik tüm süreç;
(2) Algo.md — nokta atışı algoritma/formüller; (3) SING bölümü: 1.283 mutasyon
sitesinin δ-boru atama tablosu + 0x10aa tablosunun statik çözümlemesi + VMP394
aile-imzası taraması + MOB farm dersinin SING'e taşınması.

---

## ÖZET

Geriye dönük MOB sağlaması **S1-S4 hep GEÇTİ** (KDF yeniden-üretimi 9/9 birebir,
envanter 521 tutarlı, gürültü anlamsız, ayraç yok) — tek bulgu V393 rapor
metnindeki "165 gürültü" eski sayımıydı (doğrusu V392 GetDC düzeltmesi sonrası
**164**; veri zaten tutarlıydı, metin düzeltildi). İki rehber doküman teslim
edildi: **TotalGuided.md** (9 fazlı kronolojik süreç + 12 süreç dersi) ve
**Algo.md** (ADIM 0-9 + 17 satırlık sabit envanteri). SING bölümünde dört görev
tamamlandı: (1) **1.283/1.283 mutasyon sitesi boru atandı** — SING'in ilk TAM
δ-boru tablosu (V389-1b devri, yapısal doğrulama pilleriyle); (2) **0x10aa
bölgesi çözümlendi** — δ-boru katmanından AYRI çekirdek-yorumlayıcı handler ailesi
+ şifreli akış; .UzA2'nin tamamı bayt-bayt bir kez tüketilmiş; 78 mükemmel
5-alt-fazlı çevrim (33.934 insn; MOB mesaj çevriminin %101.3'ü); (3) **üçüncü
örnek (VMP394 motor) aile sınavı geçti** — tasarım sürekliliği kanıtlandı:
~358.399 girişli 6-bayt {RVA,u16} gösterici tablosu (MOB 0x105cd000'ın motor
karşılığı) + Y17≡Y66 kök formül özdeşliği; (4) **SING farm'ın statik karşılığı**
bulundu: dinamik-ulaşılır YAZAR-handler ailesi (canlı 46 talimat kanıtı) — MOB'ın
salt-okunur kod-fetch çiftliğinden farklı varyant, ikisi de anahtar deposu DEĞİL.
Yöntem kataloğu **Y179'a** ulaştı.

---

## GÖREV 0 — GERİYE DÖNÜK MOB SAĞLAMASI (v394_0a)

| Test | İddia | Sonuç |
|---|---|---|
| S1 | KDF formülü `dec[i]=((rol32(SEED,i%32)&0xFF)+i)^enc[i]` SEED=0x37A93A62 | **GEÇTİ** — 6 gerçek isim ham bayttan yeniden üretildi, 9/9 birebir (gürültü 3'ü de deterministik üretiliyor — tarayıcının bulacağı aynen bu) |
| S2 | Envanter 521 kayıt | **GEÇTİ** — dosya: 354 uzun + 3 kısa gerçek (GetDC + Sleep×2) + **164** GÜRÜLTÜ = 521 |
| S3 | Gürültü kayıtları anlamsız | **GEÇTİ** — en uzun çözümlemeleri kelime-filtresini geçmiyor |
| S4 | 00-ayraç ön-eki yok | **GEÇTİ** — 0xa3/0x27/0x1d, ayraç 0 |

**Tek bulgu (metin hatası, veri hatası değil):** V393 raporundaki "165 gürültü"
ifadesi V391 döneminden kalmaydı; V392'nin GetDC düzeltmesi (gürültü→gerçek)
sonrası doğrusu 164. Bu raporla düzeltildi. `mob_sifreli_isim_tablosu_cozuldu.txt`
zaten tutarlıydı. **Hüküm: MOB adımlarında bug/eksiklik YOK — sıradaki adım
onaylı.**

---

## GÖREV 1 (V394-1) — SING MUTASYON-SİTESİ δ-BORU ATAMA TABLOSU (1.283/1.283)

V391-3 envanteri 1.283 mutasyon sitesini SAYMIŞ ama borularını kaydetmemişti.
V389-1b ileri-yürüyüşçüsü (son-yükleme-kazanır) SING'e aktarıldı
(`v394_1_sing_mutasyon_tablosu.py` → `v394_sing_mutasyon_tablosu.json`):

| Doğrulama pili | Sonuç |
|---|---|
| D1 atama kapsamı | **1.283/1.283 (%100)** — 1.280 dolu boru + 3 saf anahtar-karışımı + 0 rot-cl joker |
| D2 alfabe | mutasyon ⊙ dispatch **ÖZDEŞ**: {add, bswap, dec, inc, neg, not, rol, ror, sub, xor} |
| D3 uzunluk dağılımı | mod 4-5 (522+392) — dispatch istatistiğiyle uyumlu |
| D4 xor_eip tekliği | 1.221/1.249 tekil · dispatch-xor ile **çakışma 0** |
| D6 MOB aile payı | SING∩MOB mutasyon alfabesi 8 op (%57) — MOB'un fazlası (and/or/shr) geri-tiling ilk-yazar artefaktı |

Süpürme muhasebesi: 5.611 yükleme adayı → 2.106 dispatch + 1.283 mutasyon +
2.222 kırılma (neden-sınıflı: Rg-ezildi 1.139, jmp-reg 790, adım-limiti 87...).
**SING'in statik devirt üretim tablosu artık dispatch+mutasyon TAMAMINA sahip**
(V389'un %45→%100 yolu SING'de doğrudan %100 atamayla başlıyor; δ-değer üretimi
için anahtar-evrimi girdisi runtime/motor gerektirir — yapısal sınıf notu).

---

## GÖREV 2 (V394-2) — 0x10AA TABLOSUNUN STATİK ÇÖZÜMLEMESİ (v392c hedefi)

`v394_2_sing_10aa.py` → `v394_sing_10aa_cozum.json` — dokuz test (T1-T9):

- **T1 kimlik:** .UzA2+0x59b000, 57.344 bayt, entropi 7.865, dword tekil
  14.027/14.336 — SBOX değil, işaretçi tablosu değil: **şifreli akış yığını**.
- **T2 handler kataloğu:** 44 tekil EIP; idiomlar: akım-yükleme (12),
  VM-yığın [ebp]/[esp+..] (9), bayt-okuma movzx, VIP-ilerleme lea ebp —
  **çekirdek anlamsal yorumlayıcı katmanı**.
- **T3 envanter çaprazı:** bölgede dispatch site **0**, mutasyon site **0** →
  δ-boru katmanından AYRI handler ailesi (iki katmanlı VM yapısı kanıtı).
- **T4 tüketim haritası:** .UzA2'nin **1.754/1.776 sayfası** sayfa-başına ~4.096
  okuma = akışın TAMAMI bayt-bayt BİR KEZ tüketilmiş; 0x10aa1000 sayfası
  **+25.436 ekstra** okuma (127-geçiş fazının çalışma penceresi).
- **T5 geçiş yapısı:** 482 bölge-girişi; fark deseni {12854, 2628, 2128, 2613,
  13711} her biri ~79 kez → **78 mükemmel 5-alt-fazlı çevrim**.
- **T6 aile benzerliği:** çevrim 33.934 insn = MOB mesaj-karakteri çevriminin
  (33.488) **%101.3'ü** — gözlem-düzeyi benzerlik (kanıt değil, işaretli).
- **T7 k-zinciri:** 7.658 EBX değişimi; en sık δ'lar 0x28/0xc/0x24/0x18/0x34 —
  **hepsi 4'ün katı** (dword-girişli tablo programı; VIP adımları).
- **T8 statik çözme denemeleri:** KDF (2 SEED) + tek-bayt XOR + MOB-blob kopya
  arama = **0 isabet** → fazın kaynağı hash-as-key türevli (V392 bulgusuyla
  tutarlı: çatlak .UzA0 → yanlış anahtar → çözülemeyen faz).
- **T9 koşu-sonu sınırı:** savrulma → PE başlık sıfırları (0x100001d7
  "stub" = add [eax],al zincirleri) → 0x15900000 **imaj-dışı** okuma —
  Y157-sınıfı veri-dışı sınır (fail-path host-verisi bekler, gelmez).

**Hüküm:** 0x10aa = son fazın tablo-etkin döngü bölgesi; değer-düzeyi çözümleme
bu kopyada veri-dışı (img-ring'siz koşu + orijinal .UzA0 yok). Yapı, tüketim,
periyot ve sınır TAM karakterize.

---

## GÖREV 3 (V394-3) — VMP394 ÜÇÜNCÜ-ÖRNEK AİLE-İMZASI SINAVI

`v394_3_vmp394_aile.py` → `v394_vmp394_aile.json` — üçüncü örnek: **motorun
kendisi** (VMProtect.exe 3.9.4 ORJ, 64-bit, statik-unpack .qWo 17.763.840 bayt):

- **A1 imza profili:** .qWo: S1=0.6 · S2=12.8 · S3=39.8 · S4=168.4 · S5=170.8
  (yoğunluk/100KB). Profil, tek-fonksiyon referans varyantlarına yakın;
  MOB/SING'in yoğun-S1 sınıfından (10.1/7.9) FARKLI — **motor kendini korurken
  dispatch-yoğun sanallaştırma kullanmıyor** (dürüst ölçek notu).
- **A2 aile tasarım imzası BULUNDU:** .qWo+0x3f000-0x23a000 (2.028KB) periyodik
  bölge = **~358.399 girişli 6-bayt {RVA,u16} gösterici tablosu** (%96,6'sı
  .text-RVA'ya işaret ediyor) — MOB 0x105cd000 gösterici tablosunun (V390)
  motor-tarafı karşılığı. (Sıfır-dolu bloklar hariç tutuldu; başlangıçtaki
  thunk-kod bloğu sınır artefaktı.)
- **A3 64-bit problar:** mov r,[rsi|rdi] 1.116 · xor rbx,r 646 (yazmaç dağılımı
  düzgün) · add rbp,r 0 → 64-bit kuyruk atomu farklı (reu notuyla uyumlu:
  VIP=r8/rolling-key=rbp sınıfı) — yoğunluk ölçüldü, rol iddia edilmedi.
- **A4 SEED-KDF ailesi:** **Y17 (motor EncryptString) ≡ Y66 (loader isim-KDF)
  formül-özdeşliği** kanıtlandı: `enc[i]=pt[i]^uint8(rotl32(key,i)+i)` — tek kök
  formül, iki katman. .rdata/.qWo/.text'te bilinen aile SEED'leriyle isim-KDF
  tablosu taraması: üretilen adayların tamamı anlamsız rastgele → motorun kendi
  ikilisi loader isim-KDF'si KULLANMIYOR (beklentiyle uyumlu: isim-KDF korunan
  UYGULAMALARIN loader özelliği).
- **A5 hüküm:** aile-genellemesi **tasarım sürekliliği** düzeyinde geçti —
  16-bit D-ailesi, bswap/notneg alfabesi, dev periyodik gösterici tablosu ve
  kök KDF formülü üç örnekte ortak; imza yoğunlukları ölçek/klasöre göre farkılı.

---

## GÖREV 4 (V394-4) — SING TERMİNAL-ÇİFTLİĞİNİN STATİK KARŞILIĞI (MOB dersi)

`v394_4_sing_farm.py` → `v394_sing_farm.json` (farm 0x10bee200-0x10bf6200):

- **F1:** sayfa-okuma ekstraları **+4.185** (0x10bee000: +3.060, 0x10bef000:
  +1.077) — MOB'da ekstra 0 idi → SING farm'ı veri-okuma GÖRDÜ.
- **F2:** farm içinde **46 talimat YÜRÜTÜLDÜ** (#141.193.137-141.195.269; 23
  tekil EIP) — 0x10aa tablo-yürüyüşü penceresi içinde. V393-öneri-4'ün "doğal
  akış çiftliğe girmiyor" varsayımı **DÜZELTİLDİ**: giriyor — ama yalnız
  fail-path son fazında, az sayıda.
- **F3:** yürütülen handler gövdeleri: anahtar-evrimi (xor ebx,ecx), akım-geri-
  yazma (mov [esi],ecx), 16-bit D-ailesi karşılaştırmaları (22), VM-yığın
  [ebp] erişimleri (10) → **yazar-handler ailesi**.
- **F4:** statik yürüyüşçüde jmp-reg ile kırılan 790 aday (jmp-esi 302, jmp-edi
  224, jmp-ebp 254, jmp-ebx 10) = farm'ın statik-ulaşılamaz sınıfının üst
  sınırı; 46 canlı talimat bu dinamik-dispatch kanalının kanıtı.
- **F5 hüküm:** SING farm = **dinamik-ulaşılır yazar-handler ailesi** (MOB'ın
  salt-okunur kod-fetch çiftliğinden farklı varyant). Ortak aile noktası: her
  ikisi de "anahtar deposu" DEĞİL — KOD. OK-yolunda farm'ın rolü bu kopyada
  gözlenemez (orijinal .UzA0 gereksinimi — V392 hükmü korunuyor).

---

## TESLİMATLAR

- **TotalGuided.md** — sıfırdan V394'e kronolojik toplam rehber (9 faz, araç
  envanteri, 12 süreç dersi)
- **Algo.md** — nokta atışı algoritma (ADIM 0-9, 17 sabitlik envanter, tool
  haritası)
- `DURUM_RAPORU_V394.md` (bu dosya) · `v394_kritik_bulgular.json`
- Betikler: `v394_0a_geri_saglama.py` · `v394_1_sing_mutasyon_tablosu.py` ·
  `v394_2_sing_10aa.py` · `v394_3_vmp394_aile.py` · `v394_4_sing_farm.py`
- Çıktılar: `work/v380/v394_0a_geri_saglama.json` + `v394_sing_mutasyon_tablosu.json`
  (1.283 site) + `v394_sing_10aa_cozum.json` + `v394_vmp394_aile.json` +
  `v394_sing_farm.json`
- `Yontemler.md` → **Y176-Y179** eklendi (katalog Y179'a ulaştı) · V393 metin
  düzeltmesi: gürültü sayısı 165→**164** (V392 GetDC düzeltmesinin yansıması)

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | Önceki (V393) | V394 sonrası |
|---|---|---|
| MOB | %100 (elde-edilebilir bilgi) | korundu + sağlama S1-S4 geçti, 165→164 metin düzeltmesi |
| SING statik devirt | site-envanter (2.106+1.283 sayım) | **δ-boru atama tablosu TAM (1.283/1.283)**; altyapı %45→%100 modeline doğrudan %100 atamayla girdi |
| SING 0x10aa | gözlem (127 geçiş) | **tam karakterizasyon** (T1-T9): ayrı handler ailesi + şifreli akış + 78 çevrimli yapı + veri-dışı sınır |
| Aile genellemesi | 2 örnek (MOB↔SING) | **3 örnek** — VMP394 motor tasarım-sürekliliği kanıtı (358K-girişli tablo + kök KDF formülü) |
| SING farm | "akış girmiyor" varsayımı | **düzeltildi**: dinamik-ulaşılır yazar-handler ailesi (46 canlı talimat) |

---

## SIRADAKİ ADIMLAR (V395 ÖNERİSİ)

1. **SING δ-değer üretimi:** 1.283'lük atama tablosu + b-kanal anahtar-evrimi
   modeliyle SING δ'larının statik üretimi (MOB V389-1b eşleniği; SING'e özgü
   anahtar-girişi el-sıkışma atomlarından türetilecek — hash-as-key zinciri).
2. **0x10aa fazının img-ring'li yeniden koşusu** (V373_IMGRING açık, pencere
   140.3M+): 127-geçiş fazının okuduğu DEĞERLERİN yakalanması → T8'in negatif
   sınırını değer-düzeyine taşıma (opsiyonel; yapısal sınır zaten kanıtlı).
3. **VMP394 .qWo gösterici tablosunun çözümlemesi:** 358.399 girişin hedef
   dağılımı + u16 alanının semantiği (üçüncü örneğin dispatch modeli).
4. (taşıma) SING yazıcı-handler ailesinin envantere katılımı: 790 jmp-reg
   kırıklığının dinamik-dispatch hedef çözümü (statik jmp-reg hedef izleme).
