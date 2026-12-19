# Kanonik Kaynak Seçimi — Tek C++ Projesinin Temeli

## 1. Karar

**Kanonik temel: `TEK_PROJE/` (commit 37e74b0, 10.12.2026).** Gerekçeler:

1. Tek giriş noktası var (Project.py → vmp394.cli), aşamalı boru hattı modüler (tespit→sürüm→LZMA→bölüm→import→OEP→tohum→devirt→OKV→idata).
2. **Bugün çalışıyor:** bu denetimde `Project.py test` 163 test yeşil, `Project.py matris` 5 örneği doğru teşhis etti (MOB_gercek, SING_gercek, SING2_gercek, IMGUIM_paketli, IMGUIM_orijinal).
3. Bilgi tabanı (knowledge YAML) + test altyapısı + manifest zaten yapılandırılmış.
4. 470+ sürümlük bilginin **tek yapılandırılmış kalıntısı** budur.

## 2. TEK_PROJE'nin Kapsam Dışı Bıraktıkları (V481-V529 bilgisi)

TEK_PROJE 10.12 23:08'de dondu. Sonraki 6 günün kanıtlı bilgisi **yalnızca** sandbox'taki gevşek betiklerdeydi (bu denetimde kurtarıldı: `chat_export/attachments/recovered_not_on_github/`). Bunlar kanonik ağaca **port edilerek** alınmalı:

| Bilgi | En iyi kaynak (kurtarıldı) | Seviye |
|---|---|---|
| Δk bütünlük düzeltmesi + anahtar değerleri | scripts/v481_*, v484 push betikleri + V493 raporu (MOB 0x79d9bb98 / SING 0x0702c7c1) | B (emülatörde uçtan uca) |
| KozCRC statik disk-CRC yeniden-kodlama (ROL7, seed 0x66d152a1) | koz_crc_kesif.py + v525 üretim betiği (4/4 kayıt) | B |
| KozVM CPUID sahteleme + 3-yaprak zincir | koz_v523_*.py, kozcpuid_v528.so | B |
| Anti-debug 13-kontrol haritası + WOW64 dersleri | v526-v528 betikleri + V523-V528 raporları | A (bilgi) |
| Kalkan hook paketi (firmware/registry/NQSI kancaları) | kalkan_v529*.c/.dll — **zaten C** | B (PC'de kanıtlı) |
| Backdoor algılayıcı + .vmx reçetesi | bd_test.c + V529 raporu §4 | B |
| mwh host ailesi (DYNAMIC_BASE, D3D9/11 swapchain, çift-SS) | mwh_v493-v495 kaynakları (work/hostx) | B |
| qemu yamaları (execve zincir, ET_DYN, RWX, 0x7FFE0300 geçit) | work/qemu-10.0.13 yamaları (envanterde; .git'te) | B |
| V495 menü tablosu + 49 imza + imza bahçesi | v495_kanit/ + COZULMUS_* raporları | A/B |
| İndirme/koşu otomasyonu (ZBX MQTT ajan) | zbx4/ + v5xx koşu betikleri | B |

## 3. Ret Edilen/Arşive Gidene Aday Koliler

- `v404…v417/`, `v393_ciktilar/`, `DEEPSCAN/`, `betikler/`, `scripts/` (kök), `teslimatlar/` → **arşiv** (silme; git geçmişinde zaten var). Aynı işlevlerin 3-7 kopyası buradan temizlenir.
- Kök `vmp394/` → TEK_PROJE/vmp394 ile birebir aynı; **kök kopyası arşive**.
- 262 rapor → `reports/` altına taşınır; kaynak kod olarak KULLANILMAZ (kural).

## 4. Sonuç

Tek C++ projesi = **TEK_PROJE mimarisinin C++ çevirisi** + yukarıdaki V481-V529 bilgisinin modüllere portu. Hiçbir bilgi kaybolmaz; her parçanın kaynağı ve kanıt seviyesi `legacy_code_recovery.csv`'dedir.
