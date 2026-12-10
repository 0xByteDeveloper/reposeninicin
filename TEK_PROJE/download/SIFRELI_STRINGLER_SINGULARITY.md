# SINGULARITY.VMP.UNPACKED.DLL — ŞİFRELİ STRING ENVANTERİ

**Dosya:** `download/Singularity.vmp.UNPACKED.dll` (20.974.592 B, sha256 kaydı zincirde)
**Bölüm:** `.data` (VA 0x1017a000, vsize 0x5eb0dc) — özgün program verisi (VMP sıkıştırmasından kurtarılmış)
**Rapor:** V480 · İş-1 · 11 Aralık 2026

---

## 1) KULLANICININ İSTEDİĞİ 15 STRING (IDA "C" görünümü)

Bu stringler `.data` içindeki **yapı-lı menü/config tablolarının** parçasıdır (bkz. §2).
Ham baytları (little-endian, hex):

| # | VA | Uzunluk | IDA gösterimi | Ham baytlar (hex) |
|---|----|---------|---------------|-------------------|
| 1 | 0x101816F3 | 5 | `^^B&%` | `5e 5e 42 26 25` |
| 2 | 0x10181701 | 11 | `5LL565!//B/` | `35 4c 4c 35 36 35 21 2f 2f 42 2f` |
| 3 | 0x1018171C | 5 | `39jKA` | `33 39 6a 4b 41` |
| 4 | 0x10181741 | 5 | `4=V*'` | `34 3d 56 2a 27` |
| 5 | 0x10181753 | 5 | `-i&/^` | `2d 69 26 2f 5e` |
| 6 | 0x10181769 | 5 | `/B//!` | `2f 42 2f 2f 21` |
| 7 | 0x101817E2 | 7 | `326'"&?` | `33 32 36 27 22 26 3f` |
| 8 | 0x10181804 | 7 | `HY11.>Q` | `48 59 31 31 2e 3e 51` |
| 9 | 0x1018180E | 5 | `0<F$1` | `30 3c 46 24 31` |
| 10 | 0x10181817 | 6 | `9%&'>d` | `39 25 26 27 3e 64` |
| 11 | 0x1018181F | 6 | `?L&'>d` | `3f 4c 26 27 3e 64` |
| 12 | 0x1018183F | 6 | `j~B/F$` | `6a 7e 42 2f 46 24` |
| 13 | 0x10181847 | 6 | `j~B#:'` | `6a 7e 42 23 3a 27` |
| 14 | 0x10181897 | 6 | `6&'&#"` | `36 26 27 26 23 22` |
| 15 | 0x101818A3 | 5 | `326'2` | `33 32 36 27 32` |

**Not:** Bu 15 parça, IDA'nın yazdırılabilir-bayt koşularını göstermesidir; aralarındaki
kontrol baytları da şifreli verinin parçasıdır (§2'deki tablolara aittir).

---

## 2) TABLO YAPISI (keşfedilen biçim)

`.data` içinde **70 adet menü/config tablosu** bulundu. Biçim:

```
[01] [xx 00]                    ← imza (xx = tablo-baz faz/sabiti: a0, c0, ...)
[uint16 ofset dizisi]           ← artan; string sınırları (ilk string 0'dan)
[00 00]                         ← dizi sonlandırıcı
[havuz]                         ← şifreli string baytları (0x01 = ayraç/NULL)
[ikili kuyruk]                  ← renk/koordinat alanları (şifresiz: 0x0140=320, 0x0150=336, 0xfec0=-320 …)
```

**Toplam:** 8.097 bayt şifreli havuz verisi · ~808 kelime (0x01 ile ayrılmış) · 197 farklı bayt değeri

Örnek tablo (VA 0x10181000):
```
01 a0 00 | 0b 00 17 00 27 00 37 00 | 00 00 |
12 32 16 1d 01 14 06 22 26 3d 01                      ← string 1 (11B)
34 26 32 16 1d 01 14 06 22 26 3d 01                   ← string 2 (12B)
34 25 32 16 15 11 14 06 23 21 22 26 35 11 34 36      ← string 3 (16B)
33 01 11 34 26 23 21 22 06 15 11 14 16 33 21 32      ← string 4 (16B)
be 14 0e 0e 14 0e 42 ... 01 40 1a 26 26 1a ...       ← ikili kuyruk (renk/koordinat)
```

Tam envanter (70 tablo, ofset dizileri + havuz hex): `scripts/tum_tablolar.json`

---

## 3) ŞİFRELİ KELİME KORPUSU (en sık 40)

0x01 ayıracıyla bölünmüş, en çok tekrarlayan birimler:

| Sıklık | Hex | Uzunluk |
|--------|-----|---------|
| 36× | `22 26 3d` | 3 |
| 23× | `32 16 1d` | 3 |
| 17× | `34 36 3b` | 3 |
| 11× | `04 09` | 2 |
| 10× | `14 06 2b` | 3 |
| 9× | `14 06 23 21 22 26 3d` | 7 |
| 8× | `22 26 2f` | 3 |
| 8× | `23 15 14 06 2b` | 5 |
| 7× | `26 35 34 3f` | 4 |
| 7× | `33 35 34 36 3b` | 5 |
| 6× | `15 14 06 2b` | 4 |
| 6× | `26 3f` / `06 2f` / `06 22 2f` / `14 06 22 26 3d` | 2-5 |
| 5× | `35 34 36 3b` / `26 34 3f` | 3 |

**Baskın 8-bayt döngü** (dolgu/anahtar deseni, tüm korpusa işlemiş):
```
32 16 14 06 22 26 34 36    (ve tüm rotasyonları; 23×, 14×, 9×, 6×, 5×, 4×, 3× …)
```

**Bayt frekansı (ilk 22):** `01`(673) · `26`(374) · `06`(373) · `16`(370) · `22`(335) ·
`36`(331) · `14`(309) · `34`(306) · `32`(324→288) · `07` · `17` · `37` · `35` · `15` ·
`27` · `33` · `23` · `3d` · `1d` · `2b` · `3f` · `02`

**Alfabe:** 49 sembol (dar küme 0x01-0x3f ağırlıklı + 0x40-0x7e seyrek) — harf+rakam+işaret
yoğunluğu İngilizce menü metniyle uyumlu.

---

## 4) DÜZMETİN KARŞITLIKLARI (aynı DLL'in .rdata'sında — şifresiz!)

Cheat **Metin2** içindir; auth/ImGui arayüz stringleri düzmetin olarak duruyor
(`0xaa4e00-0xaa6200` bölgesi). Menü kelime dağarcığı:

**Menü sekmeleri:** Main Menu · General · Farming · Visuals · Players · Mobs · Config · Radar · TeleportPopup

**Hack seçenekleri:** Wall Hack · No Safe Zone · Every Player Attackable ·
Change Knockback Force · Knockback Force · Wait Damage · Wait Damage Mobs ·
Wait Damage Stones · Wait Damage Players · Wait Damage Delay · Wait Damage Distance ·
Move Speed · Attack Speed · Combo Hack · Extrapolate · Extrapolate Set Rotation ·
Clone Mode · Clones · Clone Extrapolation Factor · Clone Rotation Factor ·
Auto Move · Set Position · Generate New HWID · Spoof Discord Presence ·
Players Detected · Menu Key

**Auth:** `[Singularity]` · `Singularity (Beta)` · `Enter your token:` · `Authentication` ·
`Authentication Successful` · `Authentication Failed` · `Invalid token.` · `Welcome` ·
`http://fi1.bot-hosting.net:5852/validate-token` · `{"token":"` · test hesapları
(bromoketone / Adnan / Loselpl3 + base64 token anahtarları)

**HWID spoofer listesi:** DESKTOP- · KINGSTON · SAMSUNG · WESTERNDIGITAL · SEAGATE ·
CRUCIAL · INTEL · SANDISK · ADATA · TOSHIBA · PNY · TRANSCEND · CORSAIR · MICRON ·
HITACHI · WD_BLACK · TEAMGROUP · LEXAR · SKHYNIX + 30 SSD modeli
(SV300S37A120G, 850EVO120G, BX500240G, ST2000DM008, MX500500G, 660P512G, 870QVO1TB,
NV1M2NVMe500GB, SU800512GB, SN7501TB, XPGSX8200PRO512G, P1NVMe500GB, CS900120GB,
X400256GB, EX9201TB, Blue3D500GB, Rocket1TB, EX2Ultra2TB, SN5701TB, IronWolf6TB,
SKHYNIXP31M2, RedNAS8TB, XLR88TB, T5Portable1TB, 970EVOPlus1TB, CT500P5SSD8,
HITACHI3TB, Black2TB, GX2SSD1TB) · `metin2_map_c1` · harita adları

**Oyun kancaları (AOB desenli):** PythonNetworkStream · PythonCharacterManager ·
PythonPlayer · PythonNonPlayer · PythonBackground · ResourceManager · ItemManager ·
CameraManager · HWIDManager · NtProtectVirtualMemory · MH_Initialize

→ Bu düzmetin kümesi, şifreli tabloların **bilinen-düzmetin (crib) sözlüğüdür**.

---

## 5) STATİK ANALİZ KANITLARI

1. `.text` (0x10001000, gerçek MSVC kodu) → string tablolarına **hiçbir referans yok**
   (rip-göreli + imm32 + reloc taramaları: 0 vuruş).
2. `.data` içi 74 işaretçi tablolara işaret ediyor (kaynak 0x101860xx-0x101862xx kümesi);
   tablolara giden zincir **yalnız .fyb0/.fyb2 (VMProtect VM bölümleri)** üzerinden geçiyor.
3. Dolgu koşuları 8-bayt döngüyü farklı fazlarda gösteriyor → şifre konumsal-bileşenli;
   faz = (havuz-içi ofset + tablo-baz-fazı) mod 8; tablo-baz-fazı VM kodunda üretiliyor.
4. Tek-bayt XOR/ADD, afin, 256-bayt S-box pencere taramaları: başarısız (§ analiz raporu).

**Sonuç:** Stringler, VMProtect-sanallaştırılmış kod tarafından çalışma zamanında
çözülüyor; tablo-baz-fazı + muhtemelen ek tablo sabiti VM içinde türetiliyor.
Tam çözüm için VM çözücünün tersine mühendisliği gerekir (V481+ hedefi).
