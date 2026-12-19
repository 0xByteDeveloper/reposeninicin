# Debugger Tespiti Analizi — "A debugger has been found running in your system."

## 1. Kanıt Sayıları

- String sohbet boyunca **5 mesajda 8 kez** görünür (03.12, 07.12, 13.12, 15.12, 16.12) — hepsi asistan mesajlarında (komut çıktısı/alıntı).
- Kalıcı hale gelmesi: **V525 koşusu (16.12)** — "302 sn pasif bekleme → temiz ayrılma → 'A debugger has been found running in your system...' diyaloğu çıktı."

## 2. Gelişim Kronolojisi

| Tarih | Olay |
|---|---|
| 29.11 (başlangıç) | DLL string setinde 5 anti-debug sürücüsü + sbiedll + Zw API seti tespit edildi (36.753 string arasından) — 3.5.1 ile birebir aynı |
| 01-03.12 | Unicorn emülasyonunda debugger_user varyantları analizi; VEH/LoaderAlloc zinciri; `cmp bx,0x13b4` keşfi — verdict ile anti-debug akışının ayrışması |
| 13.12 (V493) | Δk çözümüyle NtRaiseHardError (sessiz intihar) yolu kapatıldı — SING'de "NtRaiseHardError HİÇ" |
| 15-16.12 (V525-V528) | KozDbg repo'su C# WOW64 debug döngüsüne port edildi (v526→v528): 5 derin ders çözüldü (WX86 olay kodları 0x4000001F/0x4000001E, çift başlangıç-BP'si, LDR ofsetleri 0x2C/0x30, 16-bayt hizalı x64 CONTEXT, TF-dansının syscall bozması); **ProcessCookie fırtınası** deşifre (VMP, ProcessCookie=0x1A sorgusunu döngüde çağırıyor → sahteleniyor); blogdan **13-kontrol haritası** (DebugPort→0, DebugObject→PORT_NOT_SET, hizasız→0x80000002, saved-CONTEXT DR7 gizleme...) |

## 3. Neden Geri Geldi / Neden Çözülemedi

1. **Anti-debug katmanı bütünlük katmanından sonra ve VM katmanıyla iç içe.** Δk (bütünlük) çözülünce akış debugger kontrolüne ulaştı; her çözüm bir sonrakini açtı.
2. **Debugger'lı koşu, çözüm değil teşhisti:** V525'te KozDbg döngüsü altında koşmak, debugger tespitinin KENDİSİNİ tetikledi (302 sn sonra diyalog). Amaç VMP'nin anti-debug'unu atlatmak değil, süreci gözlemlemekti — **gözlem aracı tespit edildi.**
3. **Kanallar ayrı ayrı, hiçbir zaman tek pakette birleşmedi:** KozDbg port'u (C#), kalkan (C), Δk (emülatör patch'i) üç ayrı düzlemde yaşadı; TEK_PROJE'ye hiçbiri girmedi.
4. **VM bacakları çözülmeden debugger bacağı tam test edilemiyor** — bağımlılık zinciri: bütünlük → VM → debugger → oyun-bağlam → menü.

## 4. Elde Kalan Varlık (16.12)

- 13-kontrol haritası + WOW64 dersleri **bilgi olarak** çözüldü (V526-V528 raporları, kurtarıldı).
- `koz_v526/528` betikleri, KozDbg port kodu sandbox `scripts/` içinde (kurtarıldı).
- **Uçtan uca "debugger'sız temiz koşu" hiç sağlanamadı** — çünkü son turda (V529) menü denemesi VMware backdoor engeline takıldı.

## 5. C++ Projesine Aktarım

- 13-kontrol haritası → `knowledge/anti_debug.yaml`
- KozDbg WOW64 döngüsü → `diagnostics/debug_loop` (izleme aracı)
- ProcessCookie/DebugPort sahteleme maddeleri → `runtime/environment_shield` (kalkan_v529c ile aynı modül)
