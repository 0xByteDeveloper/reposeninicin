# ÇÖZÜLMÜŞ STRING HALLERİ — SINGULARITY (V487, ARAÇ ÜRETİMİ)

**Bu dosya vmp394 v0.9.0 `--stage strings` çıktısından üretilmiştir** (scripts/v487_8_md_arac.py) — mono-F modeli artık akıllı tersine
çeviricinin KAYNAK KODUNDA (vmp394/string_sifre.py v2). Çözümler **yalnızca kanıtlanmış çiftlerle** üretilir (· = bilinmeyen).

- Model: mono-F: havuz[i] = F(düzmetin[i]) · F: 18 kanıtlı çift
- Sayfa: 112 · Tohum-A 'Name: %s': 18 konum
- Tekrar satır: 460 grup (aralıklar değişken — V486'daki sabit 26-bayt iddiası düzeltildi)
- HWID alan-tablosu: VA 0x10171934 → MachineGUID, DriveSerial, MACAddress, ProcessorID, DriveName, PCName

## KULLANICININ 15 STRİNGİ

**#1** `0x1816f3` · 5e5e422625
```
??? ?
```
**#2** `0x181701` · 354c4c353635212f2f422f
```
%??%?%?????
```
**#3** `0x18171c` · 33396a4b41
```
D????
```
**#4** `0x181741` · 343d562a27
```
?????
```
**#5** `0x181753` · 2d69262f5e
```
?? ??
```
**#6** `0x181769` · 2f422f2f21
```
?????
```
**#7** `0x1817e2` · 3332362722263f
```
Dr??: ?
```
**#8** `0x181804` · 485931312e3e51
```
?????g?
```
**#9** `0x18180e` · 303c462431
```
?????
```
**#10** `0x181817` · 392526273e64
```
?? ?g?
```
**#11** `0x18181f` · 3f4c26273e64
```
?? ?g?
```
**#12** `0x18183f` · 6a7e422f4624
```
??????
```
**#13** `0x181847` · 6a7e42233a27
```
??????
```
**#14** `0x181897` · 362627262322
```
? ? ?:
```
**#15** `0x1818a3` · 3332362732
```
Dr??r
```

## F TABLOSU (18 kanıtlı çift)

| şifreli | düzmetin | kanıt |
|---|---|---|
| 01 | e | Tohum-A |
| 06 | a | Tohum-A |
| 0D | . | '3.11.3' |
| 10 | 1 | '3.11.3' |
| 11 | s | Tohum-A |
| 13 | 3 | '3.11.3' |
| 14 | N | Tohum-A 'Name: %s' |
| 16 | i | 'DriveName' (generic çapraz) |
| 17 | c | 'generic' |
| 1D | v | 'DriveName' |
| 22 | : | Tohum-A |
| 26 |   | Tohum-A |
| 2B | m | Tohum-A |
| 32 | r | 'DriveName' (generic çapraz) |
| 33 | D | 'DriveName' |
| 35 | % | Tohum-A |
| 3B | n | 'generic' |
| 3E | g | 'generic' |

---
*Dürüst kalan: F ~20 giriş; ?sName×16 / ??e :?ea?s×6 çok-dil satırları; oyun-içi döküm F'yi tek geçişte tamamlar (V487 panel zinciri hedefi).*
