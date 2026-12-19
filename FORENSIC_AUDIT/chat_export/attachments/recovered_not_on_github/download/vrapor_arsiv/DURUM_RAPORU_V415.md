# DURUM RAPORU V415 — Δk ATFÜZYONU: MOTOR SERTİFİKALI, UZAY 1.149→100 BAYT, ≤2-BAYT SINIFLARI KESİN HARİÇ · GEÇİŞ PROGRAMI SABİT FONKSİYON (199/199) · MİKROSKOPİK MAKİNE ANATOMİSİ · HEDEF KİMLİKLERİ (GF-2023 / RODNIA)

**Tarih:** 6 Aralık 2026 · **Önceki:** V414 (GitHub 7c45fb7..91697ec)
**Hedef (kullanıcı V415 önerisi):** (1) Δk bayt-atfüzyonu — v414_1b'nin
361-delta kaydıyla tam-bilgili MITM; (2) geçiş programının 80 kayıt tam
devirtü; (3) ~~SING bypass ampirik kapanışı~~ (V414 s4'te tamamlandı); (4)
host EXE/orijinal dosya insan-oturumu; (5) v413_6a sütun düzeltmesinin türev
analizlere uygulanması.
**Talimat:** "full devam + neresi eksikse nereler geliştirilmeliyse ne
yapılması gerekiyorsa devam".

---

## ÖZET

Bir analiz dalgası + altı koşu (m1/m2/m3 MEMPATCH sertifikası + v415t1
mikroskopik tam iz + m3 yörünge) + statik taramalar. Turun başlıkları:

**(A) İZ-DOĞRULAMALI REPLAY MOTORU KURULDU VE SERTİFİKALANDI (Görev 1 çekirdeği):**
361 adımlık anahtar yürüyüşünün her adımı fetch→boru→yazar olarak geri-dilimle
modellendi (v415_1a):
- **360/360 adım sıfır yazmaç hatasıyla izle birebir** (14 modellenmeyen
  talimat iz-geçişi — hepsi soy-dışı); **361 delta keylog birebir;
  k=0xf3faa6e0 birebir**;
- Soy-duyarlılık analizi (v415_1a2): **360/360 adım KESİN** — yamalı replay
  exact (stale taşıyıcı okuma yok, soy içi iz-geçişi yok);
- **Emülatör MEMPATCH üçlü sertifikası:** m1 (etkili bölge yaması): yürüyüş
  TAMAMLANDI, k = **0xf3faa488 = öngörü BİREBİR**; m2 (temizlenen bölge):
  adım-1 EBX = 0x89d099b6 = öngörü BİREBİR; m3 (orta zincir): **343/343 adım
  yörüngesi birebir** (çöküşe kadar). Motor üç granülaritede deneysel kanıtlı.

**(B) ÖZ-EŞİTLENEN ANAHTAR TAKVİMİ — UZAY 1.149→100 BAYT (Y288):** Yürüyüş
KENDİ-KENDİNE-EŞİTLENEN (CFB-benzeri) bir takvim: **9 REKEY adımı** (90, 106,
249, 252, 264, 267, 314, 326, **329**) — bu adımlarda delta = G(D)⊕EBX
formunda (rastgele EBX maskesi testiyle kanıt) ve anahtar farkı yazara kadar
TAMAMEN iptal olur. Son rekey (329) öncesi akış baytları k'yı etkilemez
(yamalar ~90 adımda "unutulur"). Atfüzyon uzayı: **[0x10615b67, 0x10615bca] —
100 bayt** (son 31 fetch).

**(C) Δk=0x8a231d78 ATFÜZYONU — ≤2 BAYT SINIFLARI KESİN HARİÇ (Y103/Y147
mirasının anahtar-yolu kapanışı):**
- **Tek-bayt:** 25.500 aday → **0 hit** (şans beklentisi 5,9×10⁻⁶);
- **Aynı-fetch 2-bayt:** 9.043.968 aday (vektör derleyici, skalar motorla 0
  uyumsuzluk) → **0 hit** (şans 0,0021);
- **Çapraz-fetch 2-bayt:** ε-MITM 0 aday (ε-oranı 0/400 — kaskat tam
  doğrusal-dışı) → **KESİN tarama: 319.379.346 aday → 0 hit** (şans 0,0744).
- **HÜKÜM:** Δk, anahtar-akışı VERİ yamasıyla **≥3 bayt veya yapısal** bir
  farktır. ≥3-bayt sınıfında şans-çözüm beklentisi ~626 — yalnız orijinal
  dosya ayırt eder. Orijinal dosya geldiğinde uygulanacak aday-aile taraması
  KALMADI (≤2-bayt ailesi kanıtla boş).

**(D) DISPATCH-EŞLEŞMESİ KEŞFİ (Y289):** Her yürüyüş adımının deltası HEM
anahtara (xor ebx,ecx) HEM VIP zincirine gider (**add ebp,ecx; jmp ebp** —
m2 çöküş anatomisinden doğrudan okundu). Anahtar-akışı baytları aynı zamanda
**dispatch programıdır**: herhangi bir akış baytı yaması kontrol akışını
saptırır (m2: 0xaa6ce8dd FETCH-UNMAPPED; m3: adım ~344 INSN_INVALID). Çatlak
"yeniden-imza" modelini destekler: tutarlı bir akış yeniden üretimi gerekir.

**(E) GEÇİŞ PROGRAMI SABİT FONKSİYON (Görev 2):** 199/199 geçiş yürüyüşü üç
katmanda ÖZDEŞ: okuma dizisi (135 okuma: 86 dword + 49 byte), giriş durumu
(EBX=0x10741184, ESI=0x10753097), **sonuç (EBX=0xd2b25e32, ESI=0x10bf925b)**.
Mikroskopik tam iz koşusuyla (v415t1 — 1M bütçe, ~120 sn, 999.999 satırlık
tam iz) yürüyüş-1'in 3.777 talimatı iz-doğrulamalı replay ile oynatıldı:
**son durum birebir üretildi**; kayıt kataloğu: 134 fetch, 78 VIP dispatch,
kayıt-başı boru kataloğu (v415_2b).

**(F) YÜRÜYÜŞ-SONRASI MAKİNE ANATOMİSİ (Y290):** Makine = **16.901 talimat,
3.979 benzersiz EIP, 694 okuma + 750 yazma — TAMAMI YIĞIN** (imaj erişimi
YOK): saf VM-durum makinesi. Bölge-1 parametreleri (bas=0x105d9984,
son=0x105ddedd, boyut=0x4559, crc=0xba42e463) yuvalarda ancak **#551k-556k'da**
görünür — bölge kodu YÜRÜTME fazında. +20.697 kadansı yerinde doğrulandı:
crc_write@#840.757 → yürüyüş@#861.454. V414'ün "makinede hesaplanıyor"
hipotezi daraltıldı: makine durum-hazırlayıcı, param üretimi bölge-fazında.

**(G) HEDEF KİMLİKLERİ (Görev 4):** DLL içi dizgeler hedefleri netleştirdi:
**MOB = Gameforge resmi istemcisi ~2022-2023** (GF harita adları:
metin2_map_BayBlackSand/dawnmistwood/Mt_Thunder + 08-02-2023 font damgası);
**SING = RODNIA özel sunucusu** (d:/rodnia_pack_dump_py +
HEADER_CG_CLIENT_VERSION + Python Injector). Joe 1413717: **6. kez 403/login**.
UC (mobware-metin2.dll, id=40993 — ORİJİNAL dosya adayı!), elitepvpers
(5149223 Mobware / 5248669 Singularity), metin2hub, metin2.download: oturum
duvarları. archive.org metin2-clients koleksiyonu VAR (111 istemci, 2005-2023)
— sandbox ağı reddi; **operator alışveriş listesi** hazırlandı (v415_4a).

**(H) SÜTUN DÜZELTMESİ TÜREV DENETİMİ (Görev 5):** 7 betik sınıflandı:
v414_1b **etkisiz** (360 fetch'in tamamı ESI-tabanlı — programatik teyit);
v414_1a değerleri yerinde doğrulandı (EBP=0x10bca97f → iniş 0x106da258);
etkilenen yalnız anlatı etiketleri (v413_6a/1f/1g/6c + v412 keşif çıktıları).
**Nicel sonuçların tamamı ayakta** (Y292). Ek: V414 SING tamamlanma
güncellemesinde anahtar uyuşmazlığı (Tetikleyici/hüküm ≠ Kapı) bulunup
düzeltildi — kapı anatomisi kazanımı (95) artık işlendi.

---

## KANIT TABLOSU

| Test | Sonuç |
|---|---|
| Replay motoru — iz doğrulama | 360/360 adım SIFIR hatayla birebir |
| Replay motoru — delta/k | 361 delta keylog birebir · k=0xf3faa6e0 birebir |
| Soy-duyarlılık | 360/360 adım KESİN (kırılgan 0; 14 iz-geçişi soy-dışı) |
| m1 MEMPATCH (etkili bölge) | k = 0xf3faa488 — öngörü BİREBİR (uçtan-uca) |
| m2 MEMPATCH (temizlenen bölge) | adım-1 EBX = 0x89d099b6 BİREBİR; dispatch çöküşü 0xaa6ce8dd |
| m3 MEMPATCH (orta zincir) | 343/343 adım yörüngesi BİREBİR; ~adım 344 INSN_INVALID |
| REKEY adımları | 9 adım: 90, 106, 249, 252, 264, 267, 314, 326, 329 |
| Atfüzyon uzayı | 1.149 → 100 bayt ([0x10615b67, 0x10615bca]) |
| Tek-bayt tarama | 25.500 aday → **0 hit** (şans 5,9×10⁻⁶) |
| Aynı-fetch 2-bayt | 9.043.968 aday → **0 hit** (şans 0,0021) |
| Çapraz-fetch 2-bayt (kesin) | **319.379.346 aday → 0 hit** (şans 0,0744) |
| Vektör derleyici doğrulama | skalar motorla 0 uyumsuzluk (31 adım × 30 × 64 örnek) |
| Geçiş yürüyüşleri | 199/199 üç-katman özdeş (okuma+giriş+sonuç) |
| Geçiş replay | 3.777 talimat; son durum birebir (EBX/ESI) |
| Makine | 16.901 talimat · 3.979 EIP · %100 yığın erişimi |
| Bölge-1 param görünümü | #551k-556k (bölge-fazı); +20.697: 840.757→861.454 |
| Hedef kimlikleri | MOB=GF ~2023 · SING=Rodnia |
| Joe 1413717 | **403** (6. kez) |

---

## DÜZELTMELER (bu tur)

1. **"ε-MITM yeterli" (bu turun ilk tasarımı):** ε-oranı ölçümü 0/400 çıktı —
   kaskat tam doğrusal-dışı; lineerleştirilmiş MITM kapsamı ~0. Çapraz-fetch
   sınıfı için KESİN tarama zorunlu hale geldi (yapıldı: 319.379.346 aday).
2. **"TRACE_FROM=0 = baştan" (v415_kosu_t1 ilk koşu):** 0 = KAPALI demek —
   tam iz yazılmadı. TRACE_FROM=1 ile yeniden koşuldu (Y290 dersi).
3. **V414 SING tamamlanma anahtar uyumsuzluğu:** 'Tetikleyici/hüküm' güncellemesi
   SING bileşen listesindeki 'Kapı (NtRaiseHardError)' ile eşleşmemiş — 95 hiç
   uygulanmamış (depo 40'ta kalmış). V415 kanıtlanmış değeri işledi (Y292).
4. **V413 "ESP=akış imleci" ailesinin türev denetimi:** etiket düzeyi etkilenen
   6 betik + etkisiz 2 betik sınıflandı; nicel sonuçların tamamı doğrulandı.

---

## TAMAMLANMA ANALİZİ (V414 modeli güncellemesi)

| DLL | V414 | **V415** | Değişim |
|---|---|---|---|
| MOB | %78,2 | **%79,3** | Atıf 85→96 (motor+sertifikat+≤2-bayt kapanışı) · Statik üretim 60→72 (sabit fonksiyon+tam replay) · SVM gramer 95→96 (dispatch-eşleşmesi) |
| SING | %67,1 | **%69,6** | Kapı 40→95 (V414 düzeltmesi — geç turun alacağı) · Tanımlayıcı akışlar 50→53 · Atıf 85→88 (metodoloji transferi) |
| **GENEL (MOB %60 + SING %40)** | %73,8 | **%75,4** | +1,6 (bu tur ~+0,7 + V414 düzeltmesi ~+0,9) |

**Yapısal tavan notu:** DLL-taraflı RE tavanı sürüyor: atfüzyon motoru ve
≤2-bayt kapanışı ile ANAHTAR-YOLU analitik olarak kapandı; kalan: (1) post-OEP
payload ~%15 etkin — host EXE (kimlikleri net: GF-2023/Rodnia) + oyun süreci;
(2) ≥3-bayt atfüzyon — orijinal dosya gerekli (motor hazır, doğrudan uygulanır);
(3) makine bölge-fazı — param üretim zincirinin tam devirtü (mikro koşu verisi
elde); (4) SING yürüyüş modeli — v415 motorunun transferi. Bileşen tablosu:
`v415_tamamlanma_analizi.json`.

---

## TESLİMATLAR

- `DURUM_RAPORU_V415.md` (bu dosya) · `v415_kritik_bulgular.json` (8 bulgu) ·
  `v415_gorev_ciktilari.json` · `v415_tamamlanma_analizi.json`
- Emülatör çıktıları: work/v393 (v415m1/m2/m3 MEMPATCH sertifikaları · v415t1
  mikroskopik tam iz 999.999 satır + halkalar)
- Analiz çıktıları: `v415_1a_boru_programlari.json` (361 adım boru) ·
  `v415_1a_dogrulama.json` · `v415_1a2_duyarlilik.json` ·
  `v415_1b_etki_haritasi.json` (9 REKEY + 100 bayt) ·
  `v415_1b_tarama_ozet.json` + `v415_1b_tekbayt_tablo.json` (25.500 aday) ·
  `v415_1b2_kesin_cift.json` (319.379.346 aday) ·
  `v415_2a_yuruyus_anatomi.json` · `v415_2b_kayit_katalogu.json` (134 kayıt) ·
  `v415_2b_replay_sonuc.json` · `v415_4a_av_raporu.json` ·
  `v415_5a_sutun_denetimi.json`
- Betikler: v415_1a/1a0/1a2/1b/1b2/1b_tahmin (motor+atfüzyon) · v415_2a/2b
  (geçiş devirt) · v415_45a/6 (teslimat) · koşular: v415_kosu_mempatch.sh ·
  v415_kosu_t1.sh
- `Yontemler.md` → **Y287-Y292** · `TotalGuided.md` → V415 bölümü

---

## SIRADAKİ ADIMLAR (V416 ÖNERİSİ)

1. **Orijinal dosya operasyonu (en yüksek getirisi):** operator alışveriş
   listesi (v415_4a): UC mobware-metin2.dll (id=40993) + elitepvpers ekleri +
   GF-2023 istemcisi (metin2client.bin — 0x42bb869 statik analizi) + Rodnia
   istemcisi. Dosya geldiğinde: (a) ≥3-bayt atfüzyon doğrudan sınama (motor
   hazır — yürüyüş son 100 bayt karşılaştırması); (b) host el-sıkışma
   protokolünün statik tarafı; (c) V388 mini-host sürücüsüyle payload senaryoları.
2. **SING yürüyüş modeli:** v415 motorunun SING anahtar akışına transferi —
   Δk_sing=0x862a063d atfüzyonu (aynı REKEY/etki-haritası yöntemi).
3. **Makine bölge-fazı devirtü:** #551k-556k param üretim zinciri (mikro koşu
   verisinden) — bölge listesinin üretim formülü; SING'e çapraz.
4. **Derleyici tabanlı tam-sayı uzayı:** 100 baytlık uzayda 3-bayt sınıfının
   yapısal kısıtlarla (dispatch-tutarlılık + kayıt yapısı) daraltılması —
   orijinal dosya gelmezse şans-gürültüsünden ayırt edilebilir aile kalmayabilir
   (dürüst sınır: ~626 beklenen çözüm).
5. **Geçiş kataloğunun SING aynası:** SING tablosunun da sabit-fonksiyon testi
   (Y291) — 197 bölge üretim zincirinin iki DLL'de karşılaştırması.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
