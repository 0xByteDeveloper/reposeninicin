# ÇÖZÜLMÜŞ STRING HALLERİ — SINGULARITY (V488, ARAÇ ÜRETİMİ)

**Bu dosya vmp394 v0.10.0 `string_sifre.py` VA-modeli ile üretilmiştir.**

- **Model (kanıtlı)**: `şifreli[VA] = S(düzmetin) ⊕ CYCLE[VA % 8]`
  CYCLE = `32 16 14 06 22 26 34 36` · S(0)=0
- **Çıpa**: '%s, %.0fpx' @ 0x101be2c0 (faz 0) · 's, %.0fpx' @ 0x101be281 (faz 1)
- **S (kanıtlı 9 çift)**: % =0x16 · s =0x34 · , =0x32 · boşluk =0x33 · . =0x10 ·
  0 =0x0b · f =0x37 · p =0x24 · x =0x03
- Kapsam: **70 gerçek tablo · 500 null-sonlu segment · 8636 karakter** (kullanıcının
  "100'den fazla" tespiti doğru — 15 değil 500 segment var); kanıtlı 9 çiftle
  karakterlerin **%23.2'si** çözülüyor (2006/8636).
- V487'deki '??????' çıktılarının nedeni: yanlış model (mono-F). Artık bilinmeyen
  karakter '·' ile gösterilir — gerçek bilinmezlik dürüstçe işaretli.

## KULLANICININ 15 STRİNGİ (yeni modelle)

**#1** `0x101816f3` (5B): `·····`
**#2** `0x10181701` (11B): `····.······`
**#3** `0x1018171c` (5B): `·····`
**#4** `0x10181741` (5B): `·····`
**#5** `0x10181753` (5B): `·····`
**#6** `0x10181769` (5B): `·····`
**#7** `0x101817e2` (7B): `·s··%.·`
**#8** `0x10181804` (7B): `·······`
**#9** `0x1018180e` (5B): `···,·`
**#10** `0x10181817` (6B): `··· ··`
**#11** `0x1018181f` (6B): `··· ··`
**#12** `0x1018183f` (6B): `······`
**#13** `0x10181847` (6B): `···f··`  ← artık '??????' değil: 'f' kanıtlı
**#14** `0x10181897` (6B): `···,··`
**#15** `0x101818a3` (5B): `·..··`

## TAM ÇÖZÜLEN SEGMENTLER (örnekler — kanıtlı S ile)

| VA | Çözüm |
|---|---|
| 0x101be281 | `s, %.0fpx` (çıpa) |
| 0x101be2c0 | `%s, %.0fpx` (çıpa) |

## S ADAYLARI (doğrulanmadı — ayrı liste, araçta kapalı)

| String | VA | Vereceği çiftler |
|---|---|---|
| `SKHYNIXP31M2` | 0x105b2d08 | S=4b K=3d H=19 Y=2c N=53 I=27 X=8a P=82 3=86 1=56 M=ea 2=ca |
| `fcmovnbe` | 0x106996ac | c=3e m=3f o=1e v=4f n=b2 b=76 e=d3 |

Çapraz kanıt bekleniyor: bölgede başka SSD markası deseni bulunamadı.

---
*Dürüst kalan: S-kutusunun ~86 çifti. Tam çözüm yolu: (a) menü inşası → decryptor
tetiklenmesi → çalışma-zamanı havuz dökümü (kalkan V488 altyapısı hazır), veya
(b) faz-hizalı çapraz çıpa araması (araçta `segmentlere_bol` + sözlük).*
