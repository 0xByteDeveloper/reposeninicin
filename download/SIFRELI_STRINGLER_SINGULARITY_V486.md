# SINGULARITY.VMP.UNPACKED.DLL — ŞİFRELİ STRING ENVANTERİ (V486)

**Dosya:** `download/Singularity.vmp.UNPACKED.dll` (20.974.592 B)
**Bölge:** `.data` aile bölgesi VA `0x1017a000–0x10187000` · 112 sayfa
**Tur:** V486 · 13 Aralık 2026 — V485'in mono-F modeli üzerine **18 kanıtlı çift**

---

## 1) ŞİFRE: TEK-ALFABETİK İKAME F (V485 kanıtı + V486 büyütme)

```
havuz[i] = F(düzmetin[i])    — pozisyon-bağımsız, injektif
```

V486'da kanıtlanmış 18 çift (kaynak sırasıyla — her biri en az bir bağımsız
ikinci çapayla çapraz-doğrulanmış):

| F(bayt) → harf | Kanıt |
|---|---|
| `01`→e | 'Name: %s' tohumu + frekans-1 (2.044) — .rdata 'Name: %s' birebir |
| `06`→a, `2b`→m, `14`→N, `22`→:, `26`→' ', `35`→%, `11`→s | 'Name: %s' = `14 06 2b 01 22 26 35 11` (18 konumda birebir) |
| `33`→D, `32`→r, `16`→i, `1d`→v | 'DriveName' imza eşleşmesi (×18 konumda `33 32 16 1d 01 14 06 2b 01`) |
| `3e`→g, `3b`→n, `17`→c | 'generic' imza eşleşmesi (`3e 01 3b 01 32 16 17`; r=32,i=16 bu çapada da aynı — çapraz-doğrulama) |
| `13`→3, `0d`→., `10`→1 | '3.11.3' imza eşleşmesi (sürüm dizgesi) |

## 2) SAYFA YAPISI + OFFS

112 sayfa: `[01][xx 00]` + `uint16 ofset dizisi` + `[00 00]` + havuz + ikili-kuyruk.
V486 bulgusu: **offs işaretleri string başlangıcı/bitişi değil** — havuz-içi sabit
konumlar (ör. sayfa 0x1017f3e4'te offs[0]=37 → havuz[37]=`11`='s').
Havuzlar ~192-bayt şablonların 2-3 kopyasını taşıyor (Δ=192/194 tekrarlar).

## 3) KULLANICININ 15 STRİNGİ — HAM + KILİTLİ-ÇÖZÜM

| # | VA | Uzunluk | Ham (onaltılık) | Kilitli-çözüm (·=bilinmiyor) |
|---|----|---------|------------------|------------------------------|
| 1 | 0x101816f3 | 5 | `5e 5e 42 26 25` | `··· ·` |
| 2 | 0x10181701 | 11 | `35 4c 4c 35 36 35 21 2f 2f 42 2f` | `%··%·%·····` |
| 3 | 0x1018171c | 5 | `33 39 6a 4b 41` | `D····` |
| 4 | 0x10181741 | 5 | `34 3d 56 2a 27` | `·····` |
| 5 | 0x10181753 | 5 | `2d 69 26 2f 5e` | `·· ··` |
| 6 | 0x10181769 | 5 | `2f 42 2f 2f 21` | `·····` |
| 7 | 0x101817e2 | 7 | `33 32 36 27 22 26 3f` | `Dr··: ·` |
| 8 | 0x10181804 | 7 | `48 59 31 31 2e 3e 51` | `·····g·` |
| 9 | 0x1018180e | 5 | `30 3c 46 24 31` | `·····` |
| 10 | 0x10181817 | 6 | `39 25 26 27 3e 64` | `·· ·g·` |
| 11 | 0x1018181f | 6 | `3f 4c 26 27 3e 64` | `·· ·g·` |
| 12 | 0x1018183f | 6 | `6a 7e 42 2f 46 24` | `······` |
| 13 | 0x10181847 | 6 | `6a 7e 42 23 3a 27` | `······` |
| 14 | 0x10181897 | 6 | `36 26 27 26 23 22` | `· · ·:` |
| 15 | 0x101818a3 | 5 | `33 32 36 27 32` | `Dr··r` |

## 4) TABLO YAPISI (V486 keşfi)

Havuzlar bir **menü/HWID tablosu**: 26-bayt periyodik satırlar:
```
[?sName: %s][??D?%?][?sName: %s] ...   (sayfa 0x1017f4c4/0x1017f640 ailesi)
Name: %s ??e :?ea?s  Name: %s ...       (sayfa 0x1017f3e4/0x1017f640)
DriveName: ?e??  ??Da?e?: ...            (sayfa 0x1017fe38)
```
`.rdata`'daki karşılığı (0xaa3940): `MachineGUID, hwid_data.json, DriveSerial,
MACAddress, ProcessorID, DriveName, PCName, Machine GUID: %s, Drive Serial: %s,
MAC Address: %s, Processor ID: %s, Drive Name: %s, PC Name: %s, alnum`.

## 5) TEKRARLI KALIPLAR (tam liste: scripts/v486_tekrarlar.json)

En sık: `??e :?ea?s` (×6), `ri?s` (×9), `?sName` (×16), `??D?%?` — hepsi yukarıdaki
tablo satırlarının parçaları. `07 10 07 09` ve `.33.` kalıpları = sürüm/sayı
parçaları (`3.11.3` ailesi).

---
Üretici: `scripts/v486_12_teslim.py` · veri: `v485_0_sayfalar.json`
