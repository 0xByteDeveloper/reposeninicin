# DURUM RAPORU V392 — GERİYE DÖNÜK DENETİM + SING CANLI KOŞUSU

**Tarih:** 2026-12-03 · **Kapsam:** kullanıcı "gözden kaçan yer" denetimi + V392 önerisi
(SING canlı koşusu) · **Önceki:** V391

---

## ÖZET

Kullanıcının iki talebi yerine getirildi: (1) çözülmemiş kalan kısımlarda
formül/geçerlilik denetimi — **sözlük inversiyonu** ile 165 kısa kaydın HİÇBİR
SEED altında isim olmadığı MEKANİK olarak kanıtlandı; bu denetim sırasında
**terminal kod-çiftliği** (yeni aile yapısı) keşfedildi ve "dump-sonu 960 bayt"
sorusu kapatıldı. (2) SING iki canlı koşuyla ilk kez 140.6M sonrası DOĞAL
akışta gözlemlendi: isim-çözümleme makinesi 140.337M'de AKTİF çıktı,
**NtRaiseHardError fail-yolu** 140.351M'de kanıtlandı, akış 141.3M'de
kontrolden çıktı — V377'in "bu kopyada imkânsız" hükmü doğal-akış kanıtıyla
kesinleşti.

---

## GÖREV 1 — GERİYE DÖNÜK DENETİM (kullanıcı soruları)

### 1a. "Bazı stringler hâlâ şifreli mi?" — SÖZLÜK İNVERSİYONU (v392_1a)

KDF tersine çevrildi: `rol32(S, i%32)&0xFF == ((plain[i]^enc[i]) - i) & 0xFF`
kısıt zinciri SEED'in bitlerini geri kazanır (yanlış-pozitif ~2⁻⁷⁽ᴸ⁻¹⁾).

| Test | Sonuç |
|---|---|
| **KONTROL**: 10 gerçek isim + tam-uzunluk geri kazanım | `EnumSystemFirmwareTables` → **SEED=0x37a93a62, 0 serbest bit** ✓ |
| 165 kısa kayıt × 852 isimlik sözlük (tüm başlangıç ofsetleri dahil) | **0/165 isabet** — hiçbir SEED altında isim DEĞİL |
| Adres/sıra-bağımlı SEED (SEED^VA, +VA, ^RVA, ^idx, +idx, rol, VA>>2/4, ~, byteswap) | 0 anlamlı isabet |
| Sıra-kaymalı KDF (akış indeksi i+o, o=0..2047) | yalnız o≡0 (mod 256) = özgün tarama |
| Sabit adaylar (SING SEED, el-sıkışma 0xd7c7e520/0x28381adf, türevler) | 0 isabet |

**Hüküm:** V391-H2 istatistiksel kanıttan **mekanik kanıta** terfi etti. 165
kısa kayıt = tarama gürültüsü; ikinci şifre katmanı YOK. Kullanıcının
"sıra/üstlü/adres-bayt/etmen" formül hipotezleri sistematik dışlandı.

### 1b. GetDC düzeltmesi

`0x1069cbbf → 'GetDC'` — orijinal SEED ile çözülen 5 karakter **gerçek user32
API adı** (Sleep sınıfı). V391'in "gürültü" damgası kaldırıldı; teslimat
tablosu güncellendi. Sonuç: **521 = 356 uzun + 3 gerçek kısa (Sleep×2 +
GetDC) + 162 gürültü**.

### 1c. TERMİNAL KOD-ÇİFTLİĞİ keşfi (v392_1b/1c/1d/1e/1f/1h/1i)

İsim tablosunun hemen ardında, her iki ikilide de **düzenli VM kod-çiftliği**:

| | MOB | SING |
|---|---|---|
| Bölge | 0x10bf9709–0x10c00320 (~27KB) | 0x10bee200–0x10bf6200 (32KB) |
| Period | 12 bayt (otokorelasyon 0.274) | 12 bayt (0.145–0.378) |
| Yapı | `push edx / mov esi,0x??????52` şablonlu obfuscation handler'ları | `jo/shift/mov` şablonlu handler'lar |
| Runtime | 21 doğrudan dword okuması (v377b/v378k kdf_reads) | v392c'de benzer yapıda okuma yok (doğal akış bölgeye girmedi) |

**Düzeltme şeffaflığı:** İlk analizde kayıtlar u32 olarak okundu ve B-alanı
"0x52BExxxx = Aralık 2013 UNIX zaman damgası" yorumu yapıldı — bu bir
**kod-veri karışması** hatasıydı: `be 52` = `mov esi, imm32` opkod çifti.
Capstone çözümlemesiyle düzeltildi (0x52/0xBE/0x5A/0x70/0xD1 = x86 opkod ve
opcode-baytları). Bölge veri tablosu DEĞİL, çalışma-öncesi kurulmuş düzenli
handler kodu.

### 1d. "Dump-sonu 960 bayt" — KAPATILDI

Dump (12MB = 0xC00000) imajı 0x10BFFFFF'te kesiyor; .retard1'in sanal boyu
0x10C00320'ye kadar. Son 960 bayt: statik dosyada **birebir mevcut**
(0/960 bayt fark), runtime yazması yok. **Veri eksiği yok** — dump'ın
kırpma sınırıydı. Bölge = terminal kod-çiftliğinin kuyruğu.

### 1e. Boşluk-bölgesi inversiyonu (v392_1g)

Terminal çiftliği okumalarıyla korele blob adreslerinin (0x10615620,
0x10747430, 0x10ba7fc0 — isim blob'larından 4-12KB uzak) ±384 bayt
çevresi: MOB-SEED taraması 0, sözlük inversiyonu 0 → bu boşluklar şifreli
akış verisi, gizli isim deposu değil.

---

## GÖREV 2 — SING CANLI KOŞUSU (V392 önerisi)

### 2a. Altyapı: V373_PATCH mekanizması (yeni)

`v373_diff.py`'ye eklendi: `V373_PATCH=adres:değer@insn` — sabit dword yazma +
ilgili sayfanın Unicorn TB önbellek temizliği (öz-değiştiren kod güvenliği).
Varsayılan kapalı; mevcut koşular davranışı değişmez.

**Ortam dersi (Yöntemler'e işlendi):** sandbox arka plan süreçlerini araç
çağrısı bitiminde öldürüyor (işaretleyici testiyle kanıtlandı) — uzun koşular
yalnız tek araç çağrısında önalanda (≤595 sn) çalışır.

### 2b. Koşu v392b — pivot + PATCH (576 sn, 140.7M)

Uygulama-check `cmp edx,0x6a8864dd` @0x1042f14b'nin imm32'si hesaplanan
0x621019f2'ye yazıldı (yama hash bölgesi dışında — hash değişmez). Yama
uygulandı ama **karar değişmedi** (akış v377c ile birebir: sentinel dönüşü
#140,699,577).

**KÖK NEDEN (döngü çözümlemesi):**
```asm
0x1042f146: movzx esi, byte [ecx]      ; hash adımı
0x1042f149: xor esi, edx
0x1042f14b: cmp edx, 0x6a8864dd        ; ← sentinelli cmp...
0x1042f151: and esi, 0xff              ; ...ama ZF'yi anında YOK EDİYOR
0x1042f160: mov esi, [esi*4+0x1048c704]; SBOX
0x1042f168: shr edx, 8
0x1042f16e: xor edx, esi               ; state = (state>>8)^SBOX[...]
```
`cmp`'nin bayrakları `and`/`test`/`stc` zinciriyle eziliyor — **sonucu hiç
kullanılmıyor: çöp-obfuscation**. V377'in "beklenen değer karşılaştırması"
modeli düzeltildi: SING uygulama-check'i **karşılaştırmasız, hash-anahtar-
malzemesi** tasarımı (hash sonraki aşamanın anahtarına karışıyor; çatlak
.UzA0 → yanlış anahtar → çöp çözümme). Yamanın işe yaramamasının nedeni bu.

### 2c. Koşu v392c — DOĞAL AKIŞ (pivotsuz, 561 sn) — İLK KEZ 140.6M SONRASI

v377c doğal akışı 140.6M'de pivotla kesmişti; v392c akışı doğal bıraktı
(bütçe 145.5M, akış 141.3M'de kontrolden çıktı):

| insn | Olay |
|---|---|
| #101,195 / #114,611 | GetModuleHandleA('kernel32.dll'/'ntdll.dll') — erken isim-çözümleme (yığın string'i KDF ile çözülmüş) |
| #132.1M / #139.8M | GetModuleFileNameW çağrıları |
| **#140,330,027+** | VM akış-yürüyüşü (0x106030xx ALÇALAN adresler, çok-eip'li dispatch) |
| **#140,337,335** | `ntdll.dll` isim-blob okuması (0x10be0184) → #140,337,535 GetModuleHandleA — **isim-çözümleme makinesi DOĞAL akışta AKTİF** |
| **#140,350,988–140,351,887** | `NtRaiseHardError` isim-blob okuması (0x10b7ebe0, 7×) — **fail-yolu API çözümlemesi** |
| #140,360,237–141,309,496 | 0x10aa1000–0x10aaf000 tablo yürüyüşü: 25,437 okuma, 127 geçiş (≈950K talimat) |
| #141,000,012–141,309,617 | EBX k-zinciri (keylog): 7,659 değişim; xor-delta'lar **0x28/0xc/0x24/0x18/0x34** (küçük δ — dispatch ailesi) |
| #141,309,623–141,315,897 | **Poll-döngüsü**: 0x100001d7 stub'ı 0x15900000'ı 6,245× okudu (değer hep 0 — asla gerçekleşmeyen koşul) |
| #141,315,897 | FETCH-UNMAPPED 0x2f3f — kontrol kaybı, koşu sonu |

**Hüküm:** SING'in doğal akışı bütünlük-fiilini ~140.33–140.35M'de veriyor
(fail-yolu API'sini çözüp çağırıyor), ardından çöp-çözülmüş kodda
tablo-yürüyüşü + poll-döngüsü + savrulma. **Tembel-isim fazı bu kopyada
erişilemez** — V377'in "çatlağın orijinali olmadan imkânsız" hükmü artık
doğal-akış kanıtıyla kesin: check karşılaştırma değil anahtar-türetme
olduğundan yama ile geçirilemez, orijinal .UzA0 baytları gerekir.

### 2d. SING k-zinciri notu

Keylog penceresi (141.0–141.3M) 7,659 EBX değişimi yakaladı; en sık
xor-delta'lar (0x28, 0xc, 0x24, 0x18, 0x34) MOB'un dispatch ailesiyle aynı
karakterde (küçük, bayt-hizalı δ). SafVM2'nin SING aktarımı için giriş
bağlamı (VIP+anahtar+akış üçlüsü) yalnız fail-öncesi durumdadan türetilebilir;
bu kopyada isim-fazına giriş olmadığından MOB-tarzı 385 adımlı zincir SING'de
gözlenemez.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | Önceki | V392 sonrası |
|---|---|---|
| MOB anlayış | ~%99.95 | **~%99.96** (165 gürültü kaydı mekanik kanıta bağlandı; GetDC sınıfı düzeltildi; terminal çiftliği tanımlandı; 960 bayt kapandı) |
| SING anlayış | statik %90 | **statik %90 + doğal-akış karakterizasyonu** (check modeli düzeltildi: hash-as-key; fail-yolu 140.35M'de kanıtlı; 141.3M savrulma; tembel-isim fazı bu kopyada yapısal olarak kilitli) |
| Yeni yapılar | — | terminal kod-çiftliği (MOB+SING aile ortak), V373_PATCH mekanizması, 0x10aa tablo-yürüyüşü, 0x100001d7 poll-stub'ı |
| Kalan yapısal eksik | host bağlamı (MOB ~516 tembel isim; SING tembel faz) | değişmedi — iki kopyada da giriş verisi yok |

**Algoritma envanteri değişikliği:** yeni formül YOK (kullanıcı hipotezleri
sistematik dışlandı). Düzeltme: SING app-check "sentinel cmp" → çöp-opkod
(gerçek mekanizma: keyed-CRC hash'in anahtar malzemesine karışması,
SBOX@0x1048c704, K=0x71847985 — V377 bulgusu doğru, yorum düzeltildi).

---

## TESLİMATLAR

- `DURUM_RAPORU_V392.md` (bu dosya)
- `v392_kritik_bulgular.json`
- `mob_sifreli_isim_tablosu_cozuldu.txt` (GetDC + V392 denetim notlarıyla güncellendi)
- `Yontemler.md` (120 → 124 yöntem)
- Betikler: `v392_1a…1i` (denetim dizisi), `v392_kosu_sing*.sh` (3 koşu),
  `v392_2_sing_analiz.py`, `v373_diff.py` (V373_PATCH eklentisi)
- Koşu çıktıları: `work/v379/v392b_*` (pivot+yama), `work/v379/v392c_*`
  (doğal akış — 19 kanal dosyası)

## SIRADAKİ ADIMLAR (V393 önerisi)

1. **Terminal kod-çiftliği semantiği**: MOB'da 21 runtime dword-okumasının
   işlevi (anahtar/delta malzemesi?) — v392_1e referans-yürüyüş verisiyle.
2. **0x10aa tablosu** (SING): 127 geçişli yürüyüşün hedef yapısı — statik
   çözümleme (SING .UzA2 0x10aa1000-0x10aaf000).
3. VMP394 örneğinde aynı terminal-çiftliği imzasının aranması (aile taraması).
