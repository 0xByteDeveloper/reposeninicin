# METRİK DENETİMİ — V487 (2026-12-13)

## 1) DEV_PROJECT_GUIDE
| Bölüm | V486 | V487 | Kanıt |
|---|---|---|---|
| Mimari | %100 | %100 | değişiklik yok |
| M12 strings | F 18 çift (rapor) | **mono-F KAYNAK KODA GEÇTİ** | vmp394/string_sifre.py v2 (v0.9.0) · 17/17 test · CLI uçtan uca |
| Ölçümler | 26-bayt iddiası | **düzeltildi**: tekrar satırlar gerçek (460 grup), sabit periyot YOK; HWID tablo adresi 0xaa3940→**0x10171934** | satir_tekrar_analiz ölçümü |
| Araç kaynak envanteri | tools_src dışarıda | **TEK_PROJE içine alındı** (kalkan/d3dx_host/dump_host2/imza_bahce/zbx_*) | TEK_PROJE/work/tools_src/ |

**Puan: ~%96,5 → ~%97.** (Düzeltme kültürü + kod entegrasyonu; F-tamamlaması
kaleme gelince %97,5+.)

## 2) GOD_SSS_TIER
| Dilim | V486 | V487 | Kanıt |
|---|---|---|---|
| a tespit | TAM | TAM | — |
| b unpack | TAM | TAM | binary bütünlük kanıtı (4 hash grubu, mtime) — yeniden unpack YOK |
| c çalıştırma | TAM+ | **TAM++** | süreç yaşatma KANITLANDI: V487a 15+ dk canlı (NtTerminateProcess park 60+ tur); ölüm zinciri tam teşhis (Event1000 + GEC + kayıt dökümü); kalkan FIX1-5 + IPTAL hızı + güvenli-okuma; F12 gönderimi |
| d derin analiz | ◐++ | ◐++ | tarayıcı anatomi çözüldü (0x5cda0 + 55 imza + çağıran zincir); tarama ARALIĞI kaynağı VMP-kilitli kaldı |

**Puan: ~%97 → ~%97,5.** %100'e dürüst kalan: (1) tarama aralığının
çalışma-zamanı çözümü (0x940861 virtualize), (2) menü inşası → havuz
decryptor tetiği, (3) F'nin ~20 girişi.

## 3) TUTARLILIK
- Yöntem kataloğu: 478 → **486** (+8: Event1000 retrospektifi, çökme kayıt
  dökümü, IPTAL hız limiti, güvenli-okuma sayfa bağlama, imza bahçesi üreteci,
  çevrimdışı tarayıcı simülasyonu, çok-adresli/yığın bahçesi, F12 tetikleyici)
- Düzeltme disiplini: V486'daki iki yanlış ölçüm (26-bayt periyot, 0xaa3940
  adresi) bu turda açıkça düzeltildi ve koda sabitlendi.
- Kullanıcı 15: envanter TAM + kanıtlı-çift çözümü — V486 ile birebir aynı
  (dürüst; F büyümedi).

## 4) KULLANICI SORULARI (bu tur) — CEVAP DURUMU
| Soru | Cevap | Kanıt |
|---|---|---|
| Akıllı tersine çevirici güncellendi mi (kaynak kodlar)? | **EVET (bu tur)** | string_sifre.py v2 + 17 test + CHANGELOG v0.9.0 |
| Singularity binary'si değiştiriliyor mu? | **HAYIR** | 4 hash grubu; mtimes 12-09/10; analiz salt-okunur |
| Yeniden unpack ediliyor mu? | **HAYIR** | UNPACKED.dll = V47x artefaktı, dokunulmadı |
| VMP bozan her şey çözüldü mü? | **EVET (V-Rapor kuralları geçerli)** | tüm V487 zincirlerinde VMP yüklemesi temiz (0x724C0000, ~2 sn) |
| Panel DLL'in d3dx sürümünde mi? | **EVET: D3DX9_43/D3D9** | import analizi + host EndScene 42-50 fps |
| Süreç yaşaması engelleri kontrol altında mı? | **BÜYÜK ÖLÇÜDE** | yaşatma kanıtlı; her ölüm artık teşhisli+loglu; menü tetiği sürüyor |
