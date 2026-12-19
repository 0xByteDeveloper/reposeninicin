# MOB_RENDER_HARNESS — Mobware Menü Render Yakalama Araç Seti

**Sürüm:** 1.0 · 13 Aralık 2026 · Hedef: `metin2-mobware-v3.dll` (VMProtect 3.9.4 ailesi)

Kullanıcı hedefi, aynen: *"mobware'nin lpd3d pointer ile oyuna scene render etmesini
veya hook pointerlerle çalışarak renderlemesini yakalayıp orayı safe alana
döndürüp kendi dxpanelimizde renderletmek."*

Bu paketin cevabı **üç katmanlıdır** ve mevcut kanıt tabanına dayanır
(V402 host sözleşmesi + V388 43-senaryo eliminasyonu + V414 tavan kanıtı):

| Katman | Araç | Ne yapar | Mobware'ye temas |
|---|---|---|---|
| **T1** | `panel/mob_panel.cpp` → `mob_panel.exe` | Oyun penceresi bölgesini ekrandan yakalar (overlay'ler dahil), **kendi D3D11 swap-chain panelinde** yeniden çizer, kareleri diske yazar | SIFIR |
| **T2** | `capture/mob_cap.cpp` → `mob_cap.dll` (+ `inj_yukleyici.exe`) | Oyun sürecinde D3D11/D3D9 Present vtable yuvasını yakalar; backbuffer → paylaşımlı bellek halkası → panel | Sadece kendi d3d vtable'ımız |
| **T3** | `minihost/minihost.cpp` → `minihost.exe` | Orijinal DLL'i kendi sürecine yükler; **0x042bb869 el-sıkışma stub'u** ile V402 host sözleşmesini canlı ölçer; anti-anti-debug shim | Gözlemsel |

**Dürüst uyarı (kanıtla):** T3 menüyü AÇMAZ — V388'de kanıtlandı: payload ayrı bir
VM programıdır, girişi yalnız host ikilisinde (DLL'de native payload sıfır bayt).
Menü piksellerini görmek istiyorsanız bugün çalışan yol T1/T2'dir.

## Hızlı Başlangıç

```bat
REM 0) Derleme (x86 Native Tools Command Prompt):
build.bat

REM 1) T1 — menü aynası (enjeksiyonsuz, en güvenli yol):
bin\mob_panel.exe --baslik "Metin2" --kayit 1

REM 2) T2 — oyun içi kare halkası (mob_cap'i mobware'den ÖNCE enjekte et):
bin\inj_yukleyici.exe "Metin2" C:\yol\bin\mob_cap.dll
bin\mob_panel.exe --kaynak ring

REM 3) T3 — el-sıkışma kontratı (izole, ağsız, tercihen bare-metal):
bin\minihost.exe --dll metin2-mobware-v3.dll --eylem park
python py\sozlesme_dogrula.py --kontrat minihost_log\el_sikisma_kontrati.json

REM 4) Kare analizi:
python py\izleyici.py --dizin kareler
python py\bgra2png.py kareler
```

## Dosya Haritası

```
REHBER/MOB_RENDER_HARNESS_REHBERI.md   mimari + kanıt köprüleri + faz planı (ÖNCE BUNU OKUYUN)
REHBER/DURRUST_DEGERLENDIRME.md        "bu kadar mı py çıktısı?" dürüst yanıtı
ortak/dxpanel.h  ortak/ring.h  ortak/ini.h
panel/mob_panel.cpp   capture/mob_cap.cpp   capture/inj_yukleyici.cpp
minihost/minihost.cpp  minihost/antianti.cpp/.h
py/sozlesme_dogrula.py py/host_cells_cikar.py py/izleyici.py py/bgra2png.py py/pngmini.py
bin/*.ini  (çalışma zamanı yapılandırmaları — ikililerin yanına)
build.bat
```

## Bilinen Sınırlar

1. C++ bileşenleri bu Linux sandbox'ında derlemek mümkün değildi (Windows/D3D
   hedefli, derleyici yok) — kaynak + `build.bat` + Faz-0 kontrol listesi teslim edildi.
2. `mob_cap` T2'si vtable yuvasını **test-çağrısıyla doğrular** (yanlış yuvaya çağrı
   yapılmaz); yine de ilk koşuda `mob_cap_log.txt`yi okuyun.
3. BitBlt, münhasır tam ekranda boş dönebilir → oyunu kenarlıksız pencere modunda çalıştırın.
4. T3 kontrat farklılıkları (EBX/ECX/EDX) "hata" değil, doğal TSC/ortam izidir —
   `sozlesme_dogrula.py` bunu ayrı raporlar.
