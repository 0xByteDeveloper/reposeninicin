# DURUM RAPORU — V488 (2026-12-13) · STRING MODELİ KIRILDI + KALKAN V488 + VM DENEYLERİ

**Tur emirleri:** (x1) "Şifreli string 15 değil 100'den fazla var, hepsini çöz;
'#13 0x181847 · 6a7e42233a27 → ??????' böyle bir şey olamaz, yanlış çözmüşsündür";
(x2) "VMware'de Mobware menüyü panelde göstermeyi dene, Singularity pmenüyü de öyle;
birden fazla formu varsa onları da gör + her formun ss'ini al"; (x3) "NtTerminate
veya ne kapanmasına/çökmesine sebep oluyorsa kontrolü ele al, oralara gitmesini engelle".

---

## 0) ÖZET TABLO

| İş | Durum |
|---|---|
| x1 → String modeli | **KIRILDI (kanıtlı)**: `şifreli[VA] = S(düzmetin) ⊕ CYCLE[VA % 8]` — V481/V485/V486/V487'nin TÜM modelleri çürütüldü; '??????' sorununun kök nedeni yanlış modeldi |
| x1 → S-kutusu | 9 kanıtlı çift (çıpa: '%s, %.0fpx' ×2 faz-hizalı konum) + 19 aday; havuz karakterlerinin %23.2'si artık karakter-düzeyinde çözülüyor |
| x2 → pmenu ekran görüntüleri | 18 ekran görüntüsü alındı (Singularity + Mobware, 6 tuş varyantı) — ancak süreç ekran görüntüsü anından önce öldüğü için menü GÖRÜNTÜLENEMEDİ (dürüst) |
| x2 → Mobware | temiz hostta denendi — süreç Mobware yüklenirken/dedikten sonra öldü (enjeksiyon S5-S6 arasında kesildi) |
| x3 → Ölüm kontrolü | NtTerminate park + çökme-İPTAL KANITLANDI (13 CRASH/GUARD satırı canlı log) — ama süreç yine de sonradan öldü: ölüm yolu yakalanamayan bir anında-ölüm (fast-fail şüphesi) — dürüst kalan |
| Kalkan V488 | **YAZILDI + DERLENDİ** (A7 tarayıcı-HWBP izleyicisi + A8 aralığa otomatik bahçe) — ancak VMP anti-debug DR-denetimi tespit edildi: DR0 kurulumu süreç ölümüne yol açıyor (kanıtlı bulgu) |

---

## 1) x1 — STRİNG MODELİ: NEDEN '??????' ÇIKIYORDU VE GERÇEK MODEL NE?

**Kullanıcı haklıydı: '??????' doğru bir sonuç değildi — model yanlıştı.**
V487'nin mono-F tablosu (`14 06 2b 01` = "Name") yanlış bir hizalamadan türetilmişti.

### Kanıt zinciri (bu turda)
1. Havuzda `32 16 14 06 22 26 34 36` (CYCLE) koşuları her yerde — bu bir "anahtar"
   değil, **null-dolgunun şifreli hali** (S(0)=0 ⊕ CYCLE = CYCLE).
2. Tablo 0x101be264 (12 slot) çözüldüğünde: slot[0] @ VA 0x101be281 (faz 1) =
   **"s, %.0fpx"** ve slot[6] @ VA 0x101be2c0 (faz 0) = **"%s, %.0fpx"** — aynı
   10 baytlık şifreli sonek (`22 26 35 34 36 3f 01 16 15 14`), iki farklı konumda,
   faz-hizalı VA'lar sayesinde AYNI düzmetine çözünüyor. .rdata'daki düzmetin
   kopyasıyla ('%s, %.0fpx' — ImGui font stringi) birebir.
3. Model: **`şifreli[VA] = S(düzmetin) ⊕ CYCLE[VA % 8]`** — VA = ImageBase(0x10000000)+RVA.

### Kanıtlı S çiftleri (9)
`%`=16 `s`=34 `,`=32 `boşluk`=33 `.`=10 `0`=0b `f`=37 `p`=24 `x`=03

### Aday çiftler (19 — doğrulanMADI, dürüst liste)
'SKHYNIXP31M2' @ 0x105b2d08 ve 'fcmovnbe' @ 0x106996ac desen-eşleşmesi; bölgede
başka SSD markası bulunamadığı için çapraz kanıt YOK — bu yüzden araçta ayrı listede.

### Kaç string var gerçekten? (kullanıcı sorusunun cevabı)
- 70 gerçek tablo (01xx00 başlıklı) · 364 slot · **500 null-sonlu segment** · 8636 karakter
- Ek şifreli bölgeler: 0x105b2xxx (donanım ailesi), 0x106996xx (CPU ailesi) —
  bunlar tablo DIŞI, VA-modelle çözülür (SKHYNIXP31M2/fcmovnbe adayları buradan)
- Kullanıcının 15'i bu 500'ün içinde — hepsi TEK modelle çözülecek (S tamamlanınca)

### Neden %100 değil? (dürüst)
S-kutusunun ~95 görünür karakterden 9'u kanıtlı. Kalanı için iki yol:
(a) **çalışma-zamanı havuz dökümü** — menü inşası decryptor'u tetikler (V487 planı);
(b) yeni doğrulanmış çıpalar (ImGui kaynak sözlüğü + faz-hizalı çapraz arama).
Araç (string_sifre.py v0.10.0) her iki yola hazır: `coz_va/sval_oku/segmentlere_bol`.

### Kullanıcının 15'i yeni modelle (kanıtlı 9 çiftle bile)
```
#7  0x101817e2: '·s··%.·'   ← 's' ve '%.' artık görünüyor
#13 0x10181847: '···f··'    ← 'f' artık görünüyor ('??????' DEĞİL — model kanıtı)
```

## 2) x2 — VM: MENÜLER + EKRAN GÖRÜNTÜLERİ

### Alınan kanıt (18 ekran görüntüsü)
- Singularity serisi: sing_bos/f12/insert/home/f12b (5)
- Mobware serisi: mob_bos/f12/insert/home/end/f11/f10 (7)
- İlk deney serisi: v488a_sonrasi/f12b/insertb/homeb/f11b/endb (6)

### Sonuç (dürüst): menü GÖRÜNTÜLENEMEDİ
- Singularity zinciri: host → kalkan488 (HWBP'siz güvenli mod) → Singularity →
  30 sn → tuşlar → ss. Kalkan logu kanıtı: +075364 çökmesi 2 kez İPTAL edildi,
  NtTerminate park'ta — AMA süreç ss anından önce öldü (log aniden kesiliyor:
  yakalanamayan anında-ölüm yolu). Ekran görüntülerinde yalnızca masaüstü + eski
  hata diyaloğu (ilk deneyden kalma 'd3dx_host_v487f.exe bulunamadı' — bat adı
  düzeltildi ama diyalog kapatılmamış).
- Mobware zinciri: TEMİZ host (kalkansız — Themida kanca tespiti nedeniyle) →
  Mobware enjeksiyonu S5'te kesildi; 20 sn sonra süreç yok — Mobware yüklenme
  sırasında/sonrasında hostu düşürdü (V483 bulgusuyla tutarlı: Themida fast-fail).

### Menünün görünmemesinin kök dizisi (analiz)
1. İmza taraması başarısız (havuzlar çözülmedi) → menü inşası tetiklenmiyor (V487 bulgusu);
2. Süreç, çökme-İPTAL sonrası VMP'nin sanal kodunda ölüm yoluna giriyor;
3. F12 tuşu doğru pencereye gitse bile menü kodu hiç kurulmamış durumda.

## 3) x3 — ÖLÜM/KAPANMA KONTROLÜ

### Kanıtlanan (kalkan488 canlı log — kalkan_sing_son.log)
```
KANCA ntdll.dll!NtTerminateProcess kuruldu (guard=736E37B9)     ← x3: park aktif
CRASH kod=C0000005 eip=Singularity.vmp.dll!+075364 [1. kez]     ← yakalandı
IPTAL Singularity.vmp.dll!+075364 çalışmadan sonlandırıldı — çağıran +069DA0'a 0 döndü
CRASH ... [2. kez] → IPTAL (özel-yığın kurtarması devrede)
```
Toplam 13 CRASH/GUARD satırı — çökme zinciri KIRILDI, NtTerminate çağrılamıyor.

### Dürüst kalan
- Süreç yine de ~30 sn içinde sessizce öldü; kalkan logu 06:22:06'da kesildi —
  ölüm anında LOGLANABİLİR tek bir guard tetiklenmedi → **yakalanamayan yol**:
  __fastfail (int 29h — kullanıcı modunda durdurulamaz) veya VMP içi ölümcül
  dallanma şüphesi. Çökme kayıtlarında ipucu: EDX=01630000 (V487'deki
  0x000F0000-0x1770000 ailesiyle uyumlu — tarama aralığı ipucu).
- Sonraki tur: RtlExitUserProcess + NtTerminateThread kancaları + ölüm anı
  yakalama (watchdog thread EIP dökümü) — kalkan488 altyapısı hazır.

## 4) KALKAN V488 (yeni araç — derlendi)

- **A7 — tarayıcı-HWBP izleyicisi**: cfg `tarayici_rva=5cda0` → hedef yüklenince
  DR0=base+rva tüm thread'lere kurulur; tarayıcı girdiğinde VEH this/this+4/this+8
  (tarama aralığı) loglanır, RF ile sürdürülür.
- **A8 — otomatik bahçe**: ilk geçerli aralıkta (this+4..this+8) 55 imzalık bahçe
  VirtualAlloc ile aralığa dikilir (slot/rel-ret yamalarıyla).
- **Derleme**: zig 0.14.1 (i686-windows-gnu) — work/tools_src/kalkan_v488.c →
  kalkan_v488.dll (43 KB, PE32 i386). Zig toolchain sandbox'a kuruldu
  (work/zig14 — 49 MB, derleme kanıtlandı).
- **ANTI-DEBUG BULGUSU (kanıtlı)**: A7 ile koştuğunda süreç Singularity yüklenir
  yüklenmez ÖLDÜ (izole testte kalkan sorunsuz, DR0 kurulunca ölüm) — VMProtect
  DR-denetimi yapıyor. Bu yüzden nihai zincirde HWBP KAPALI koşuldu (güvenli mod).
  Tarama aralığı için alternatif: çökme anı bağlam analizi (EDX ipucu) — DR'siz.

## 5) DOSYALAR
- Araç: TEK_PROJE/vmp394/string_sifre.py v0.10.0 (VA-model) ·
  tests/test_string_sifre.py (8 test — 8/8 yeşil) · CHANGELOG v0.10.0
- Kalkan: work/tools_src/kalkan_v488.c (A7+A8) · work/tools_bin/kalkan_v488.dll
- Kanıt: scripts/v488_sdumps/ (18 PNG + kalkan_sing*.log) ·
  scripts/v488_1..17_*.py (analiz + deney zinciri) · scripts/v488_S*.json
- Rapor: DURUM_RAPORU_V488.md (bu dosya) · COZULMUS_STRINGLER_V488.md · METRIK_DENETIMI_V488.md
