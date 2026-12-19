# DURUM RAPORU — V472 (2026-12-10) — BL_07 + BL_08: YÖNTEM KATALOĞU ARAÇ-LAŞTIRILABİLİR ÖZETLER (Aşama E)

## Turun Hedefi (rehber §6, Aşama E)
"BL_06-08 belgeleri (devirt/mutation/ULTRA yöntem kataloğunun araç-laştırılabilir
özetleri)" — kabul kriteri: **her Y-yöntem için girdi/çıktı/algoritma üçlüsü**.
(BL_06 V469'da teslim edilmişti; bu tur BL_07 + BL_08.)

## Sonuç Tek Cümlede
**İki bileşen belgesi de teslim edildi — her biri kanıtlanmış yöntem üçlüleri
(Y13/Y14/Y73 · Y15/Y31/Y32) + Aşama H araç planı + kabul kriterleriyle; test_kb
artık BL_01-08+12'nin TAMAMINI denetliyor; rehber v1.2 · CHANGELOG v0.4.0.**

## 1) BL_07 — MUTASYON (doc/BL_07_Mutasyon.md)

Yöntem üçlüleri (girdi/algoritma/çıktı + kanıt):
- **Y13** (V324): imza = opkod + ÇÖZÜLMÜŞ RIP-hedef (disp baytları değil) ·
  her-hiza çözümleme · semantik eşdeğerlik sınıfları (`add`≡`lea` ailesi) ·
  dal-hedef doğrulama · junk sınıflandırma (ölü-yazmaç/ölü-bayrak/akış-jmp —
  hepsi sonuç-etkisizliğiyle KANITLANIR). Kanıt: **42/42 talimat + 3/3 dal +
  11/11 RIP-hedef birebir**.
- **Y14** (V327-V328): komut→tip semantik etiketleme — 42-tip sınıfı;
  941/941 komut, 4/4 varyant; 3 hata düzeltmesi (dispatch=jmp rbx yalnız;
  RSP-delta=0 GPR; ECX/EDX 32-bit).
- **Y73** (V377): VIP decoder serimi — `xor ebx,edx; add edi,edx` = decode
  edilen dword hem anahtara XOR'lanır hem VIP'ı ilerletir → VIP bağlı-liste
  (doğrusal akış YOK); MOB 49 evrim + 1.346 kopya; SING 1.283 site.

Aşama H planı: tohum_siteleri.json → her-hiza çözümleme → imza eşleştirme →
junk kanıtı → VIP serimi → tip etiketleme → devirt_raporu.json.

## 2) BL_08 — ULTRA (doc/BL_08_ULTRA.md)

Yöntem üçlüleri:
- **Y15** (V325-V327): süperoperatör füzyonu — aynı işlev 51/8/859/23 komuta
  derlenir; complexity = işleyici-birleştirme olasılığı; ultra ~49× katman
  (836/859 ARITH/FUSE); ultra_c100 okuma sırası TRANSPOZE → **sıra-duyarsız
  eşleşme zorunlu**; 3.9.4'te füzyon geçişi VAR, 3.8.1'de YOK → parametre
  dosyadan türetilmeli.
- **Y31** (V325-V326): iç-köprü kırma — görünen `vmenter` gerçek giriş değil;
  köprü adresleri + 5-adım reçete (tuzak-bağışık emülatör · çift-CF senaryo ·
  pushfq+movabs deseni · Y9 zinciri · oracle doğrulaması "0 olay=aldatmaca").
- **Y32** (3_9_4_ALL §13): doğru-giriş kimliği (111.170 adım · 51 dispatch ·
  `jmp rbx` FF E3 · VIP=RSI geriye · VM-yığını RDI monoton) + **sürüm
  taşınmazlığı uyarısı** (reu 3.8.4: VIP=r8/rolling-key=rbp/jmp rsi/%78 junk)
  → işleyici tabloları sürümler-arası geçersiz olabilir; varyant giriş
  adres tablosu.

Kabul kriterleri: oracle doğrulaması (davranış birebirliği) + boyut/parite
denetimi (V346: MovePlayer ULTRA 2.531.840 B = özgünle aynı).

## 3) DİĞER TESLİMATLAR (bu tur)

- **test_kb genişletme:** BL belge denetimi BL_01-08 + BL_12 (9 dosya, >500 B);
- **Rehber v1.2:** Ö27-Ö43 ölçüm tablosu · §5.5 EXE-OEP formülü · §6 D/E ✅ ·
  §12 katman matrisi (L0.5 profil + L2.5 çift-doğrulama + sürüm ekseni satırları) ·
  bileşen 07/08 durumları · IMGUIM altın çifti tablosu;
- **CHANGELOG v0.4.0** (V471+V472 birleşik sürüm notu).

## 4) KABUL DENETİMİ

| Kriter | Sonuç |
|---|---|
| Her Y-yöntem için girdi/çıktı/algoritma üçlüsü | ✅ Y13/Y14/Y73 + Y15/Y31/Y32 — tablo biçiminde, kanıt satırlarıyla |
| BL_06-08 seti tam | ✅ BL_06 (V469) + BL_07 + BL_08 (bu tur) |
| Aşama H planı var | ✅ her belgede 6-adımlı girdi→çıktı hattı + kabul kriteri |
| test_kb belge denetimi | ✅ 9 BL dosyası >500 B |
| Tüm testler | ✅ 72/72 |

## 5) SIRADA
- **Aşama H (L4):** IMGUIM 153 import-koçanı → Y73 serimi → API çözümü →
  IAT geri yazımı (BL_07 §4 bağlantısı);
- **universalAllver:** 12 örnek → sürüm-başına dayanıklılık tablosu (Y32
  taşınmazlık uyarısıyla birlikte);
- **İ6:** kampanya akışta (restart bu tur); λ=0,50; hit gelirse yarı-oto.
