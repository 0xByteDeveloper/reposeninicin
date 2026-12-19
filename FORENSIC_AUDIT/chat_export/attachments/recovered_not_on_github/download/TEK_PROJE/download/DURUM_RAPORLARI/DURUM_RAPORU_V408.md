# DURUM RAPORU V408 — SVM AKIŞI TAM DEŞİFRE ((bayt,dword) VM DİLİ) · CRC→VM VERİ-AKIŞI %100 · SING BÜTÜNLÜK DÜZENİ FARKLI (SÜPÜRME YOK)

**Tarih:** 5 Aralık 2026 · **Önceki:** V407 (tek master CRC-32 + 161-bölge
haritası + SING üç-çözücü canlı, commit'ler ae33c3d + c99d47b)
**Hedef (kullanıcı talimatı — "full devam"):** (1) SVM akışı [0x106ea6aa+)
tam deşifresi — xor-anı EBX kanalı + (dword,bayt) semantiği + 77 zincirin
V393 ailesiyle eşlemesi; (2) 161 CRC sonucunun tüketimi — Δk bağlantısı;
(3) SING CRC-bölge haritası; (4) orijinal dosya.

---

## ÖZET

Dört koşu (v408k determinizm-kanıtı + v408k2 IZP + v408s + v408s2 SING)
+ statik dalgalar. Turun dört başlığı:

**(A) SVM AKIŞI TAM DEŞİFRE — 17 AİLE FORMÜLÜ + (bayt,dword) VM DİLİ (Görev 1,
KAPANDI):** 77 okuyucu EIP'si jmp-takipli sembolik çözümle **17 formül
ailesine** indirgendi. Ortak sema: `oku → ilerle → xor hedef,EBX/BL →
dönüşümler → xor EBX/BL,decoded → add ESI,decoded | mov [ebp],r → jmp ESI`.
Her VM adımı = **(bayt,dword) çifti**: bayt/4 = [esp+…] hedef slot (0-15,
**58/58 %100**); dword geçiş-tipiyse ESI'ye işaretli ekleme (bağlı-liste
dispatch, **ESI zinciri 154/155**), değer-tipiyse [ebp]'ye yazım. Anahtar
EBX kalıcı (mov ebx,imm YOK) ve **her adımda bayt VE dword ile XOR'lanır**
(izden 270 anahtar-güncelleme olayı, ΔXOR=decoded). IZP iz-pencere kanalı
(270 tetik × 48 talimat = 7.654 kayıt) formülden-bağımsız KESİN değerler
verdi (talimat-öncesi kayıt + sonraki-satır kuralı). **V407'nin "xor-anı
EBX gerekli" teşhisi düzeltildi:** okuma-anı EBX doğruydu; hata tek formülü
77 aileye uygulamaktı (0xec4-0xec8 kümelenmesi formül-karışım artefaktı).

**(B) 161 CRC'NİN TÜKETİMİ — %100 DESEN + VM VERİ-AKIŞI (Görev 2, KAPANDI):**
Pencere-içi **119/119 CRC yazımı +24 insn sonra [ebp]'den geri okunuyor**
(EIP 0x105f1b25: `mov edx,[ebp]; lea ebp,[ebp+4]`); eşleşmeyen 38'in
tamamı rolling-düşüş (erken yazım). **[0x2f7b58] = SVM EBP-yığın zincirinin
SON halkası:** SVM çerçevesi 0x2f7b2c'den +4 adımlarla CRC slotuna ulaşır;
CRC değeri EDX ile taşınır → [esp+slot] yazımı (0x0X0080XX protokol ailesi
+ küçük tamsayılar). **Δk bağlantısı kapandı:** dosya-bütünlük sonuçları
SVM veri-akışına beslenir — 102 adımlık SVM programı rekonstrükte edildi
(v408_svm_programi.json).

**(C) SING BÜTÜNLÜK DÜZENİ MOB'TAN FARKLI — SÜPÜRME YOK (Görev 3):** 70
hash-döngüsü fetch-EIP'si dinlendi (v408s 141.6M + v408s2 156M): yalnız
**5 aktif döngü / 7.120 fetch** (0x10ac678a 2.878 · 0x10ad8ca4 1.319 ·
0x1076e177 1.277 · 0x10b55bbe 1.251 · 0x10525e4c 395); el-sıkışma
(#141.3M) sonrası **tek fetch bile yok** — budget 156M'e uzatmak hiçbir
yeni fetch getirmedi. SING'de MOB'un 161-bölge süpürmesinin karşılığı YOK;
bütünlük hash2-akümülatör (V377 bulgusu) merkezli, CRC'ler destekleyici.
Aynı master tablo (V407) + farklı kullanım düzeni.

**(D) ORİJİNAL DOSYA — YENİ KAYNAK (Görev 4):** metin2resources.com thread
762 (İtalyanca forum, 30 Temmuz 2025, yazar "RESOURCES HUB"): **"mobware-v3-loader.exe"
+ "mobware-external" klasörü dağıtımı** — analizdeki DLL'nin en yakın aday
aynası; indirme KAYIT-GİZLİ. Diğer duvarlar sürüyor (UC JS / elitepvpers CF
/ metin2hub CF / Discord-kapılı). İnsan oturumu hedef listesi +1.

---

## GÖREV 1 — SVM AKIŞININ TAM DEŞİFRESİ

### Yöntem zinciri
1. **Statik (v408_0b/0c):** 77 okuyucu EIP → jmp-takipli, junk-ayıklı,
   sembolik yürüyüş (Y243). İki kritik düzeltme: (a) sayı operandları '0x'
   öneksiz ayrıştırılır (capstone 'rol eax,3' yazar — 7 aile bu yüzden
   bozuktu); (b) tek-operand işlemleri (not/neg/inc/dec/bswap hedef).
2. **Offline deşifre (v408_1a/1b/1d):** OKPREG okuma-anı EBX + aile
   formülü → decoded. İki-geçiş determinizmi 135/135; bayt değerleri
   {0,4,…,60} — %100 4'ün katı; DEĞER-aileleri ESI-sabit 12/12.
3. **Canlı IZP (v408k2):** OKP okuması tetikler → sonraki 48 talimat TAM
   yazmaçlarla (talimat-ÖNCESİ kayıt; X talimatının etkisi X+1. satırda).
   270 tetik → 7.654 iz → 892 olay (272 XOR + 270 anahtar-güncelleme +
   156 ESI-ilerleme + 126 VM-yazım + 68 [ebp] geri-okuma).

### Aile envanteri (17 formül — v408_aile_envanteri.json)
| Sınıf | Adet | Örnek formüller |
|---|---|---|
| GECİŞ-dword | 12 aile | `xor→add 0x43cb2bf6→rol1→inc→not→ror1` · `xor→neg→rol3→xor 0x11e86f63→rol3` · `xor→ror1→sub 0x31b03663→bswap→dec` |
| DEĞER-dword | 1 aile | `xor→ror1→add 0x7f6bac→rol1→not` (ESI sabit, [ebp]'ye yazım) |
| BAYT | 4 aile | `xor bl→ror1→inc→xor 0x8b→sub 0x68→xor 0xb→neg→add 0x91→ror1` · `xor bl→not→neg→sub3→xor 0x73` |

### Kanıt tablosu
| Test | Sonuç |
|---|---|
| vm_yazin eax = slot×4 (iz↔offline) | **58/58 %100** |
| ESI zinciri ardışık-tutarlı (iz) | **154/155** |
| Anahtar-güncelleme ΔXOR=decoded (iz) | **270 olay, birebir** |
| İki-geçiş determinizmi (adres,EBX,decoded) | **135/135** |
| DEĞER-aileleri ESI-sabit | **12/12 %100** |
| V377 VIP-decoder seması eşleşmesi | sema-birebir (aşağıda) |

### V377/V393 ailesiyle eşleme
V377 Y73 (1.346 mutasyon): `xor ebx,edx; add edi,edx; jmp/push-ret` —
advance-by-decoded + anahtar-XOR. V408: aynı sema, işaretçi **ESI**,
dispatch **jmp esi**, İKİ-kanallı genişletme (bayt-slot seçimi + dword
geçiş/değer) + vm_yazin tüketicileri ([ebp] / [esp+slot]).

### SVM dili (rekonstrüksiyon: 102 adım — v408_svm_programi.json)
```
adım_k: bayt  → dec_b = slot_k×4 (slot 0-15); k' = k ^ dec_b
        [ebp] geri oku → EDX (önceki değer / CRC @ son halka)
        dword → dec_d; k' = k ^ dec_d
          GECİŞ: ESI += sign32(dec_d) → jmp ESI (sonraki zincir)
          DEĞER: [ebp] ← değer; EBP += 4 (çerçeve ilerler)
        [esp+dec_b] ← EDX (slot-a taşıma)
```

---

## GÖREV 2 — 161 CRC SONUCUNUN TÜKETİMİ

| Ölçüm | Sonuç |
|---|---|
| Pencere-içi CRC yazımı → +24 insn geri-okuma | **119/119 %100** |
| Eşleşmeyen | 38 — tamamı rolling-düşüş (#10.8M öncesi yazım) |
| Okuma noktası | 0x105f1b25 `mov edx,[ebp]; lea ebp,[ebp+4]` |
| CRC slotu [0x2f7b58] | SVM EBP-yığınının SON halkası (0x2f7b2c→+4×→0x2f7b58) |
| Slot genel profili | 10.163 okuma: imaj-adres 2.637 / küçük 2.254 / diğer 5.263 |

**Δk bağlantısı:** CRC değerleri SVM veri-akışına EDX kanalıyla girer;
taşınan değerler 0x0X0080XX (V382 protokol ailesi) + küçük tamsayılar +
yığın adresleri. Bütünlük kapısı ↔ verdict köprüsü SVM adımları üzerinden
izlenebilir hale geldi (program JSON'u).

---

## GÖREV 3 — SING CRC-BÖLGE HARİTASI

| Ölçüm | v408s (141.6M) | v408s2 (156M) |
|---|---|---|
| Toplam fetch | 7.120 | **7.120 (birebir aynı)** |
| Aktif EIP | 5 | 5 (aynı) |
| El-sıkışma (#141.3M) sonrası | — | **0 fetch** |

5 döngünün bölgeleri: 0x10ad8ca4 → [0x10706d02, 0x10707229) 1.319 bayt;
0x10b55bbe → [0x10ad8cc4, 0x10ad8d1e) 90 bayt + [0x1051ad4e, 0x1051b1d7)
1.161 bayt; diğer üçü ardışıl-değil (dağınık okuma = hash/S-box kullanımı).

**Hüküm:** SING bütünlük düzeni = hash2-akümülatör (V377) merkezli; CRC'ler
destekleyici küçük döngüler. MOB'un 161-bölge CRC süpürmesi SING'de yok —
iki DLL aynı master tabloyu (V407) FARKLI mimaride kullanıyor.

---

## GÖREV 4 — ORİJİNAL DOSYA

| Kaynak | Durum |
|---|---|
| **metin2resources.com/threads/…762** | **YENİ:** "mobware-v3-loader.exe" + "mobware-external" dağıtımı (30 Tem 2025, RESOURCES HUB); indirme kayıt-gizli |
| unknowncheats id=40993 | JS duvarı |
| elitepvpers 5149223 / 5248669 | CF duvarı |
| metin2hub 3096 | CF Ray-ID |
| singu.space | Discord-kapılı |

---

## DÜZELTMELER (bu tur)

1. **V407 "anahtar-zamanlama kayması"** → okuma-anı EBX doğruydu; asıl hata
   tek formülün 77 aileye uygulanmasıydı (0xec4-0xec8 = formül-karışım
   artefaktı). Zincir içinde EBX'e yazan yok (77 zincir tarandı).
2. **V407 "(dword,bayt) kaydı"** → sıra **(bayt, dword)**: bayt-okuyucu
   zinciri baytı çözer ve KENDİ içinde dword okumasına köprülenir.
3. **v408k pencere kaybı (Y248):** dar OKP penceresi [0x106e4b00,
   0x106e5200) SVM bölgesini [0x106ea6aa+] dışarıda bıraktı; determinizm
   kanıtı (CRC 161/161 birebir) sorunun kanalda olduğunu gösterdi;
   v407k2'nin geniş penceresi [0x106e4000, 0x106f0000) kullanıldı.
4. **Ortam olayı:** unicorn paketi silinmiş (sandbox geri-dönüşümü) —
   yeniden kuruldu; koşu determinizmi etkilenmedi (161/161 CRC birebir).

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V407 | V408 |
|---|---|---|
| SVM akışı | "[0x106ea6aa+) 76 kayıt, taşima-cebirli, deşifre V408 hedefi" | **TAM DEŞİFRE: 17 aile formülü + (bayt,dword) dili + anahtar-evrimi + 102 adım program + iz-kanıtı** |
| CRC tüketimi | "161 sonuç [0x2f7b58]'e" | **%100 +24-insn geri-okuma deseni; CRC = EBP-yığın son halkası; SVM veri-akışına EDX taşınması** |
| SING CRC | bilinmiyordu | **5 döngü / 7.120 fetch; süpürme yok; hash2-merkezli düzen — MOB'tan mimari ayrım** |
| Orijinal dosya | duvarlar | **+ metin2resources.com (kayıt-gizli dağıtım)** |

**Anlayış payı:** MOB **~%99,995+** (SVM dili + CRC-akışı kapalı; kalan:
SVM programının üst-düzey semantiği + orijinal dosya) · SING **~%99+**
(üç çözücü canlı; bütünlük düzeni karakterize; kalan: SING SVM akışı +
k_design + Δk).

---

## TESLİMATLAR

- `DURUM_RAPORU_V408.md` (bu dosya) · `v408_kritik_bulgular.json`
- Emülatör çıktıları: work/v387 (v408k + v408k2 — izp_tetik/izp_iz/
  izp_olaylar/svm_programi/zincir_sembolik/aile_envanteri/desifre_sonuclar)
  · work/v388 + work/v389 (v408s + v408s2 — crc_fetch)
- Betikler: v408_0b/0c (statik zincir) · v408_1a-1g (deşifre/semantik/
  aile/sınıf/envanter/IZP-analiz/rekonstrüksiyon) · v408_2a (CRC tüketim)
  · v408_5a (JSON) · koşular: v408_kosu_k/k2/s/s2.sh
- Emülatöre yeni kanal: **IZP** (iz-pencere: OKP-okuma tetikli N-talimat
  tam-yazmaç izi; EIP/insn filtreli)
- `Yontemler.md` → **Y243-Y249** · `TotalGuided.md` → V408 bölümü

---

## SIRADAKİ ADIMLAR (V409 ÖNERİSİ)

1. **SVM programının üst-düzey semantiği:** 102 adımın opcode-anlamları —
   slot-kullanım desenleri + taşınan değerlerin VM durum makinesindeki
   rolleri; EBP-yığını 58 slotun tamamının soyu (0x2f7b2c-0x2f7b58+).
2. **SING SVM akışı:** MOB [0x106ea6aa+) aynasının SING karşılığı (aynı
   IZP yöntemiyle SING koşusu — hash2-SVM'in kendi dili).
3. **Orijinal dosya:** metin2resources.com kayıt-gizli indirmesi (insan
   oturumu) → Δk tam bayt-atfı.
4. **V408k2 iz-arşivinin derin madenciliği:** 7.654 iz kaydındaki diğer
   olay türleri (dispatch geçişleri, CMP noktaları) — SVM içi verdict
   dallanmalarının tam haritası.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
