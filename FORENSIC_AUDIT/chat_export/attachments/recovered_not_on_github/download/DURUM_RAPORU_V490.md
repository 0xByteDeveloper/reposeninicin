# DURUM RAPORU — V490 (2026-12-13) · DOSYA-HATASI DÜZELTMESİ + A17 TF/DR NÖTRALİZASYONU + TAM PAKET + MOBWARE STRING TESLİMİ

**Tur emirleri (kullanıcı):** "noktalı stringler anlamsız — hepsini çöz, algoritması
bulunur; Mobware decryptor çıktısını ver kontrol edeyim; öldüren/kapattıran yolları
kontrol altına al (VMP 3.5.1 kaynağına göre); MENÜYÜ görmek istiyorum (Singularity +
Mobware + formlar); bin\d3...exe hatası — hiç panel açmamışsın."

---

## 0) ÖZET TABLO

| İş | Durum |
|---|---|
| x1 → V489 HATALARI DÜZELTİLDİ | (1) V489 YANLIŞ DOSYA kullanmış (work/Singularity_final yerine download/Singularity.vmp) — VA etiketleri 0x21000 kayık; (2) S çıpaları yanlış kopyalanmış (,=32 ' '=33 .=10 doğru; V489 20/21/0A yazmış) → V489'un %33.6 kapsaması SANALDI. İkisi de V490'da kanıtla düzeltildi |
| x1 → model yeniden doğrulandı | `cipher[VA]=S(plain)⊕CYCLE[VA%8]` — `%s, %.0fpx` ÜÇ slot'ta birebir (tablo 0x101be264: 0x101be281/0x101be2c0/0x101be2a0) |
| x1 → S-kırımı | 4 yöntem denendi: 4-gram hill-climbing, 2-gram+SA (60 restart), geniş sözlük+desen (300K kelime), tablo-bazlı faz analizi — sonuç: **havuz dil metni değil** (X entropisi 5.85 bit; kayıtlar format şablonları + sayı listeleri + kısa etiketler); mono-S istatistiği kalan 208 S-girişini kesin AÇAMAZ → tam çözüm decryptor'un runtime davranışına kilitli (A13 altyapısı kurulu, menü anında otomatik besler) |
| x1 → Mobware TESLİM | **COZULMUS_STRINGLER_MOBWARE_V490.md** — 2371 runtime-havuz stringi (imagehlp/Detours API'leri, TrueType tabloları) + 2370 dosya-havuz stringi + 15558 seçilmiş genel metin = kullanıcı kontrolüne sunuldu |
| x2 → EKSİK EXE KÖK NEDENİ | **kanıtlandı:** deploy489.zip'te YALNIZ kalkan489.dll vardı; bat'ların çağırdığı d3dx_host.exe/zbx_inject.exe/dump_host2.exe/dll'ler PAKETTE YOKTU → kullanıcının "bin\d3.....exe yoktu" hatası birebir bu. **deploy490.zip: TAM PAKET** (7 exe/dll + 2 hedef DLL + ImGui demo + 3 orkestra bat + OKUBENİ) |
| x2 → SS pipeline | d3dx_host_v490: F9/F10 = PrintWindow→BMP panel SS; bat'lar SendKeys ile INSERT/F12/HOME/END turları + F9; deney_v490c = VMP'siz ImGui demo ile pipeline KANIT SS (ss_imgui_demo.png) |
| x3 → A17 (yeni) | VMP 3.5.1 loader.cc:2438-2456 TF+DR tuzağının TAM karşısı: int1'de DR0-3=0 + TF=0 + RF=1 → VMP __except filtresi temiz kayıt görür → tuzak etkisiz ("DR0 anında öldürüyor" yolunun kapatılması) |
| x3 → A18 (yeni) | NtSetInformationThread(ThreadHideFromDebugger) YUTULUR + NtQueryInformationProcess(DebugPort=7/DebugObjectHandle=30/DebugFlags=31) çıkışı sıfırlanır — loader.cc:1810-1830 ailesi kalkan elinde |
| Testler | **177 geçti + 1 atlandı** — yeşil |

---

## 1) x1 — STRINGLER: BU TURUN DERİN ANALİZİ

### V489'daki iki sessiz hata (kullanıcının noktalı-çıktı şikayetinin KÖKÜ)
1. **Yanlış dosya:** v489_10_s_saldiri.py `work/binaries/Singularity_final.UNPACKED.dll`
   (.data RVA 0x159000) taradı ama VA etiketlerini 0x1017A000 bazlı yazdı — 0x21000
   kayık (fazlar şans eseri 8'e bölünebilir kaymayla doğru kaldı, etiketler ve
   segment-eşleşmeleri çöptü; kullanıcının `0x10186F6F %13` örneği bu sanal veriden).
2. **Yanlış çıpa kopyası:** v488_S8.json kanıtı `,=0x32 ' '=0x33 .=0x10`; V489 scriptine
   `,=0x20 ' '=0x21 .=0x0A` yazılmış — 3 çıpa bozuk → oylama/kapsama sanal.

### V490 yeniden-doğrulama (temiz zemin)
- Doğru dosyada `'%s, %.0fpx'` X-dizisi `[16 34 32 33 16 10 0B 37 24 03]`
  0x101be2c0'ta TAM eşleşti; aynı tablonun 3 slot'unda aynı string doğrulandı.
- **Kanıt-bigram testi:** `%.` 28 (beklenti 7.4), `0f` 9 (1.7), `fp` 13 (5.0),
  `px` 14 (3.9) — kanıt karakterleri havuzda gerçekten bu rollerde: model sağlam.
- **Karşı-kanıt (dürüst):** X entropisi 5.85 bit — İngilizce ~4.1; üst-12 X yalnız
  %40 (İngilizce'de ~%85) → plaintext KELİME/CÜMLE değil. Kayıt 0x10242cf4: 15-periyotlu
  `%s0.%` şablon blokları (31 tekrar) = sayı-listesi; kanıt-tablosu = ImGui pencere-boyut
  formatları. Havuz = format+sayı+etiket verisi; düz İngilizce menü cümleleri .rdata'da
  zaten açıkta (şifresiz).
- **Dolgu-gürültü keşfi:** 853 CYCLE-koşusunun 790'ı VA%8'e uymuyor — yazarın
  anti-analiz GÜRÜLTÜ dolgusu (yanlış rotasyonlarda CYCLE koşuları); V481'in
  "null-dolgu kanıtı" kısmen bu gürültüymüş.
- **Sonuç:** istatistik kırımı bu veri üzerinde matematiksel olarak kapanıyor
  (4 yöntem, hepsi sınandı). S'nin kalan 208 girişi şifreleyen decryptor VMP VM'i
  içindedir; menü inşasında yazılır → A13 havuz dökümcüsü o an tam S'yi diske akıtır.
  x1'in %100'ü menüye (x2) bağlı — dürüst kayıt.

### Mobware (x1'in teslim edilen yarısı)
- `imagehlp.dll, SymInitialize, SymLoadModule, BindImage, .detour` → **Microsoft Detours**
- 2371 runtime string + 2370 dosya stringi + font tabloları →
  **COZULMUS_STRINGLER_MOBWARE_V490.md** (kullanıcı incelemesi için teslim edildi)

## 2) x2 — MENÜ/PANEL: EKSİK-EXE DÜZELTMESİ
- deploy489.zip İÇERİĞİ (kanıt): `bin/kalkan489.dll` TEK dosya. Bat'ların istedikleri:
  `bin\d3dx_host.exe, bin\zbx_inject.exe, bin\dump_host2.exe, dlls\*.dll` → YOK.
  Kullanıcının "bin\d3.....exe yoktu" hatası birebir kök neden.
- **deploy490.zip (19MB, 17 dosya):** bin/ (kalkan_v490.dll, d3dx_host.exe + v490,
  zbx_inject, dump_host2, zbx_pencere), dlls/ (Singularity.vmp.dll,
  metin2-mobware-v3.dll), demos/ (ImguimDemo.exe), 3 bat, OKUBENI_V490.md.
- **deney_v490c_imgui.bat:** VMP'siz ImGui demo → INSERT/HOME → tam-ekran SS
  (ss_imgui_demo.png) = SS-pipeline'ın PC'de çalıştığının KANIT adımı (önce bunu çalıştır).
- **deney_v490a_sing.bat:** kancalar=acık (A17/A18 devrede) + otomatik menü turları
  (INSERT/F12/HOME/END → her turda F9 SS → tools\ss_host_*.bmp).
- **deney_v490b_mob.bat:** temiz mod + A17 VEH + A13 delta + menü turları.

## 3) x3 — KALKAN V490 (kaynak: work/tools_src/kalkan_v490.c → kalkan_v490.dll)
- **A17:** int1/STATUS_SINGLE_STEP geldiğinde (tarayıcı-adresi hariç): DR0-3=0,
  Dr6/Dr7=0, TF=0, RF=1 → CONTINUE_EXECUTION. VMP 3.5.1 loader.cc:2438-2456
  tuzağı (TF kur → __except → DR kontrol → LOADER_ERROR) zinciri bizde kesilir.
- **A18:** NtSetInformationThread(0x11) yutma + NtQueryInformationProcess(7/30/31)
  çıkış sıfırlama kancaları (kancalar=acık modunda kurulur).
- A9/A10/A11/A12/A13/A14/A15/A16 korunuyor; kancalar=kapalı (Themida temiz) modda
  A17 VEH yine devrede (VEH = bayt yaması değil).

## 4) DOSYALAR
- `download/deploy490.zip` — TAM PAKET (eksik-exe hatasının sonucu)
- `download/COZULMUS_STRINGLER_MOBWARE_V490.md` — Mobware çözülmüş stringler (kullanıcı kontrolü)
- `download/COZULMUS_STRINGLER_SINGULARITY_V490.md` — dürüst kısmi çözüm + model-düzeltme kaydı
- `work/tools_src/kalkan_v490.c` (A17/A18) · `work/tools_src/d3dx_host_v490.c` (F9/F10 SS)
- Çözümleyiciler: scripts/v490_0_korpus … v490_5_kirici_sa (kırım denemeleri, kanıtla)
- Testler: 177 + 1 skip yeşil (205 sn)

## 5) SONRAKİ TUR İÇİN NET YOL (dürüst)
1. **Kullanıcı eli 2 dakika:** deploy490.zip'i tools\ altına aç → önce deney_v490c
   (SS-pipeline kanıtı) → sonra a/b. SS'ler + A13 deltaları kanıtla döner.
2. Menü görüntülenirse: A13 havuz deltası S-kutusunun tamamını otomatik verir →
   500 stringin kalanı O TURDA kesin çözülür.
3. Singularity init ölümü sürerse (oyun verisi yok): A14 bahçe aralığına oyun-istatistik
   blokları dikimi (bir sonraki kalkan aşaması) veya gerçek istemci kurulumu.
