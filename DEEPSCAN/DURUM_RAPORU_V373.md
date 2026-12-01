# DURUM RAPORU — V373 (1 Aralık 2026, gece)

## V373 HEDEFİ (kullanıcı planı)
Diferansiyel hash avı → beklenen slotu yamala → checksum GEÇER → temiz akış → bölüm deşifresi → OEP → VM tablo hasadı → IAT rebuild → her iki DLL.

## TÜM PARADİGMA DEĞİŞTİ — 19 koşuyla kanıtlanan yeni gerçekler

### 1) HER İKİ DLL DE bütünlük kontrolünden KALIYOR (V371 hükmü düzeltildi)
- Singularity: GERÇEKÇİ Win7 ntdll altında `NtRaiseHardError(0x50000018)` = **"File corrupted! This
  program has been manipulated and maybe it's infected by a Virus or cracked..."** @insn#141,307,785
  (V371'deki "Singularity checksum geçti" hükmü ESKİ sahte-ntdll ortamının artefaktıydı — kontrol o
  gün tam yürümüyordu).
- Mobware: aynı mesaj `MessageBoxW` ile @insn#128,141,565 (gerçekçi ortam altında İLK kez koştu).
- Koşular %100 yeniden üretilebilir: aynı insn numaraları birebir tekrarlanıyor.

### 2) Blob = TEK DEV VM PROGRAMI (7 MB bytecode+veri)
- `.UzA2` (sing) / `.retard1` (mob) içindeki her sayfa TAM 4096 kez okunuyor = bayt başına 1 kez
  (VM bytecode fetch'i + hash). Yükleme-öncesi yapı yok: EP'den itibaren TÜM akış VM'de.
- Okuma sırası örneklemesi: blob **segmentlere ayrılmış, KARIŞIK sırada** hash'leniyor; her segment
  ~65-70k talimat sürüyor ve hash koşunun BAŞINDAN SONUNA (sing ~13M→137M) yayılmış.
- Flip deneyleri: 0x900000 VE 0xbf0800 (4.7 MB arayla!) flip → **BİREBİR AYNI erken-abort**
  (sing @137,868,715 / mob @125,491,016, kapılar hiç çalışmıyor) → pozisyondan bağımsız yapısal
  algılama: blob baytı bozulunca VM programı erken kontrol noktasında (sing #132.25M / mob #120.75M)
  kalıcı saptıyor. Bu = "checkpoint-A" (baseline GEÇİYOR, flip KALIYOR).

### 3) Karar (verdict) mekaniği TAM ÇÖZÜLDÜ
- **Karar penceresi** (son karar): sing [#135,462,000, #135,463,896], mob [#123,216,300, #123,217,873].
- **Beklenen-hash bloğu (dosyada gömülü):**
  - Singularity: RVA `0x7284AA` = `5B 17 89 F3 | D2 C1 0F 66 | 95 F2 81 66` (12 bayt, 3 dword)
  - Mobware: RVA `0x6CF710` = `D3 40 6C 50 | A4 47 5C C6 | 3D 4E 0D 7C` (12 bayt, 3 dword)
  Bunlar karar anında VM slotlarına yükleniyor (sing: 0x2f78d8/d0/cc; mob: 0x2f7b40/38/34).
- **Hesaplanan değer** VM akümülatöründe dönüyor (mob örnek: 0xffd084b7+0xa2c=0xffd08ee3 zinciri).
- **"File corrupted" string'i blob'da ŞİFRELİ**: sing RVA 0xB515xx-0xB516xx (artan), mob RVA
  0x71A804-0x71A86D (azalan). Karar SONUCU bu döngüye dallanıyor (xor bl + SBOX[0x10780A9c] tablosu).
- Karar → string inşası arası sadece 638 (sing) / 641 (mob) talimat.

### 4) BYPASS KANITLANDI (ZF-force)
- Karar penceresindeki cmp/test'leri "eşit" (ZF=1) zorlayınca: **string YAZILMIYOR, mesaj GÖSTERİLMİYOR,
  akış OK yoluna giriyor** (zf1/zf5 koşuları; HardError/MessageBoxW hiç tetiklenmedi).
- OK yolu ~4.6k talimat sonra `jmp ebp` (hesaplı dağıtım) noktasında sapıyor (EIP 0x7c10bb0d):
  zorlamadaki junk cmp'lerden biri VM veri zincirini besliyor → **pencere içindeki TEK gerçek
  karar cmp'sini ayırmak kaldı** (daraltma zinciri: 2000 → 1239 talimat; sıradaki adım yarılama
  veya setcc-tüketicisi günlüğü).
- Cerrahi modlar: sabit-taşıyan cmp'ler (yetersiz — gerçek cmp sabiti yazmaçta taşımıyor),
  8-bit cmp'ler (yetersiz — gerçek cmp 32-bit).

### 5) Altyapı (v373_diff.py — v372 harness'i üzerine)
- Olay kancaları (HardError/MessageBoxW/karar-ani), snapshot sistemi (250k adım), sayfa-okuma
  sayaçları, blob okuma sırası, rolling stack okuma/yazma (EIP'li), tam iz (TRACE_FROM),
  cmp/test günlükçüsü (yazmaç operandlarıyla), ZF-force (tam/cerrahi/byte modları),
  SYNC yaması, OEP avı (olay sonrası .text EIP'leri), VM durum slotu [frame-0xC] takibi.
- İstisna motoru düzeltmeleri: SEH -1/0/1 semantiği, int 0x2D (+3 atlama), int 0x21 → 0xC0000096.

## FAZ TABLOSU (V373 sonu)
| Faz | Singularity | Mobware |
|---|---|---|
| Ortam + 6 HG kapısı | %100 | %100 |
| Bütünlük: bulgu | **%100** (beklenen blok + karar penceresi + bypass kanıtı) | **%100** |
| Bütünlük: geçiş | %85 (OK yolu girildi; 1 cmp ayrımı kaldı) | %85 |
| İstisna motoru | %75 | %75 |
| Bölüm deşifresi | kapı arkasında — bypass sonrası ilk hedef | kapı arkasında |
| VM giriş listeleri | 769 giriş (statik) | 515 giriş (statik) |

**Toplam (kabul: kabuk+altyapı %40 ağırlık): sing ~%20, mob ~%19** — kritik sıçrama: bütünlük
katmanı %60'tan %100 bulguya ulaştı; tek cmp ayrımı deşifre fazını açacak (%5→%60 sıçraması).

## SIRADAKİ ADIMLAR (V374)
1. Karar penceresini yarıla (zf5a: [135,462,000, 135,462,600] / zf5b: [135,462,600, 135,463,239]) —
   mesaj kaybolan + OK yolu sağlam kalan yarı = kazanan pencere; gerekirse tekrar yar.
2. Alternatif: pencerede setcc/cmov TÜKETİCİLERİNİ günlükle — yalnız verdict'e giden dalı zorla.
3. BYPASS sonrası: bölüm yazma muhasebesi (deşifre tespiti) → OEP avı (ilk .text EIP'i) →
   VM tablo hasadı (0x10780A9C SBOX + handler zincirleri) → IAT rebuild (0x505000/0x5cd000 slotları).
4. Statik yol (forum önerisi): UNPACKED imajlarda VM giriş sınıflandırma + vid/VMProtectDumper
   araçlarının uygulanması (repo klonlandı: colby57/vid, VMProtectDumper, vmprotect-research, KozDbg).
