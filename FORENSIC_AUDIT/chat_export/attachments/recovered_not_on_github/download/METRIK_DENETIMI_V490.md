# METRİK DENETİMİ — V490 (2026-12-13)

| Metrik | V489 | V490 | Kanıt |
|---|---|---|---|
| x1 doğru-dosya analizi | yanlış dosya (kayımlı VA) | DOĞRU dosya + 3-slot çıpa | 0x101be2c0 X eşleşmesi |
| x1 S-çıpası doğruluğu | 3 çıpa bozuk kopya | 9 çıpa kanıtlı | v488_S8 + birebir test |
| x1 S istatistik kırımı | — (oylama sanal %33.6) | 4 yöntem sınandı, dürüst sınır: dil-verisi yok | entropi 5.85 bit + üst-12 %40 |
| x1 Mobware çözülmüş string teslimi | raporda anlatıldı, dosya YOK | **2371+2370+15558 string dosyada** | COZULMUS_STRINGLER_MOBWARE_V490.md |
| x2 deploy paketi içeriği | 1 dosya (kalkan489.dll) | **17 dosya** (7 araç + 2 DLL + demo + 3 bat + OKUBENİ) | deploy490.zip = 19MB |
| x2 panel SS kaydı | yok | F9/F10 PrintWindow→BMP | d3dx_host_v490.c |
| x2 SS-pipeline kanıt adımı | yok | deney_v490c (ImGui demo SS) | deney_v490c_imgui.bat |
| x3 A17 TF+DR nötralizasyon | yok | VAR (int1 → DR=0, TF=0, RF=1) | kalkan_v490.c A17 bloğu |
| x3 A18 anti-anti-debug kanca | yok | 2 kanca (Hide yut + QIP sıfırla) | kalkan_v490.c A18 bloğu |
| Kalkan boyutu | 266752 B (489) | 323072 B (490) | tools_bin/kalkan_v490.dll |
| Testler | 177+1 skip | **177+1 skip yeşil** | pytest 205 sn |
| Dolgu-gürültü bulgusu | 'null-dolgu kanıtı' varsayımı | 853 koşunun 790'ı gürültü (VA%8 dışı) | koşu-faz analizi |

## Dürüst kayıtlar (eksik kalan)
- Singularity menü SS: alınamadı (bu tur sandbox'ta Windows koşusu yok) —
  deploy490 paketi kullanıcının VM'inde koşacak; SS'ler bat'tan otomatik düşer.
- S-kutusunun 208 kalan girişi: istatistiksel olarak kanıtlanabilir çözüm bulunamadı
  (havuz dil değil); menü inşası (A13) tamamını sağlar.
- A15 WOW64: V489'da dürüst başarısızdı; bu tur dokunulmadı.
