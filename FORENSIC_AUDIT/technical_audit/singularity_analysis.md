# Singularity Analizi

## 1. Singularity_final.dll Kimliği

- PE32 DLL; VMProtect 3.9.4 ailesi; **9.66 MB'lık varyant** da mevcut (V492+ turlarında kullanıldı).
- Koruma profili (V365/V366 tespitleri): 4 LZMA akışı (PACK katmanı — %100 çözüldü), **769 fonksiyon VM'e yönlenmiş (fonksiyonların %52'si)**, 657 KB blok-şifreli blob (.rdata'da, histogram düz, tek/4-bayt XOR değil — muhtemelen şifreli Python payload, anahtar VM'li fonksiyonda), etiketler **menü anında VM tarafından yazılıyor**.
- 2.255 düz string çıkarıldı (v365d).

## 2. Çözülenler

| Katman | Sonuç | Kanıt |
|---|---|---|
| PACK/LZMA (4 akış) | ✅ %100 — bölümler bayt-bayt geri kuruldu | V365; doluluk %100 |
| Statik genel | ~**%48** (asistanın kendi itirafı, 29.11) | MSG 12 |
| Verdict/bütünlük zinciri | ✅ tam anatomisi + Δk_sing=0x862a063d → NtRaiseHardError engellendi | V493 unicorn koşusu (141.3M talimat) |
| VM protokolü | ✅ giriş/VIP/handler/tablo belgelendi; 17 rdtsc sitesi, 1.604 handler kaydı kataloglandı | V374-V375 |
| Hash döngüsü | ✅ EAX=CRC, ECX=işaretçi, SBOX @0x10…; SING: 203 segment | V374 |

## 3. Çözülemeyenler (16.12 itibarıyla açık)

1. **Devirtualization:** 769 fonksiyon gövdesi .UzA0 bytecode — statik lift hiç yapılmadı (V367 planı hayata geçmedi).
2. **Şifreli 657 KB blob:** anahtar VM'li fonksiyonda; açılamadı.
3. **Menü etiketleri:** "etiketleri hâlâ şifreli (menü anında VM yazıyor) — statik form üretilemez; Δk_sing + canlı iz gerekiyor" (V495). MOB'un aksine Singularity'nin menüsü **hiç** görselleştirilemedi.
4. **Canlı koşu:** DllMain'de loader kilidiyle asılıyor (12.12 VMware tespiti); verdict-FAIL intihar yolu Δk ile kapatıldı ama oyun-bağlam aşamasına hiç ulaşılamadı.

## 4. Neden MOB'tan Zor

- MOB: menü tablosu + ImGui-DX11 yığını DLL'de **statik düz veri** olarak duruyor (V492 düzeltmesi) → statik yeniden çizim mümkün oldu.
- SING: aynı veriler **VM yazımıyla runtime'da üretiliyor** → statik erişim imkânsız; yalnız canlı iz (ya da devirt) çözüm olurdu — ikisi de bitirilemedi.

## 5. Kalıcı Varlık

- `SINGULARITY_vm_girisleri.txt` (769 VM adresi) repoda; `COZULMUS_HAVUZ_SINGULARITY_V491.md` sandbox download'da (kurtarıldı); Δk_sing kanıtlı; 9.66MB varyantının s5 emülatör koşusu kayıtları kurtarılan scripts içinde.
