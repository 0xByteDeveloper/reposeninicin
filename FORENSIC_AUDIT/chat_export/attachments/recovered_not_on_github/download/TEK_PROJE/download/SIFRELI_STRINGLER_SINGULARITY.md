# SINGULARITY.VMP.UNPACKED.DLL — ŞİFRELİ STRING ENVANTERİ (V481 Güncel)

**Dosya:** `download/Singularity.vmp.UNPACKED.dll` (20.974.592 B)
**Bölüm:** `.data` (VA 0x1017a000, raw 0xaade00, vsize 0x5eb0dc)
**Rapor:** V481 · İş-1 · 11 Aralık 2026 — **V480'e göre üç yeni kesin katman**

---

## 1) YAPI ARTIK %100 KESİN — "SAYFA" MODELİ

V480'de 70 tablo varsayılmıştı; V481'de **kesin ayrıştırıcı** (scripts/v481_*) 112 gerçek
sayfa çıkardı. Biçim (kanıtlanmış):

```
[01][xx 00]              ← imza; xx ∈ {80,a0,b8,c0,c1,c8,...} (sayfa türü baytı)
[uint16 ofset dizisi]    ← artan; string sınırları (havuz-göreli)
[00 00] (+esnek 00/01)   ← sonlandırıcı
[havuz]                  ← ŞİFRELİ string verisi (S(P) ⊕ CYCLE)
[ikili kuyruk]           ← koordinat/renk; ŞİFRESİZ (00/80+ koşuları)
```

- 112 sayfa · 0x1017a87c–0x10184ed0 aralığında (aile bölgesi 0x1017a000–0x10187000)
- Kullanıcının 15 stringi iki sayfaya düşüyor:
  - **#1–#6** (0x101816f3–0x10181769) → sayfa @**0x10181664** (xx=c1), havuz+126..244
  - **#7–#15** (0x101817e2–0x101818a3) → sayfa @**0x101817b8** (xx=b8), havuz+25..218

## 2) ŞİFRE MODELİ (V481'de KANITLANAN)

```
havuz[i] = S(düzmetin[i]) ⊕ CYCLE[(i + φ_sayfa) mod 8]
CYCLE    = 32 16 14 06 22 26 34 36
```

Kanıt zinciri (yeni):
1. **2.336 CYCLE-literal koşusu** .data içinde (≥6 bayt): null-dolgulu sayfalarda havuz
   birebir CYCLE rotasyonu — S(0)=0 ile null-padding'in XOR izi. (V480'de 2 tabloda
   doğrulanmıştı; V481'de aile geneli.)
2. **Çapa eşleşmeleri** (00-ayraçlı segment ↔ .rdata sözlüğü, kelime-içi tekrar doğrulamalı):

| Düzmetin | l2 (S görüntüsü) | Sayfa |
|---|---|---|
| `Name` | `26 10 3f 07` | 0x1017f3e4 (faz0) |
| `Mobs` | `09 37 13 03` | 0x1017f3e4 |
| `ntdll` | `19 33 23 20 20` — 'l'→0x20 iki kez: kendi-içi doğrulama ✓ | 0x1018283c (faz1) |
| `DESKTOP-` | `25 24 30 2d 22 4e 41 75` | 0x1017ef64 (faz1) |

3. **Faz dağılımı** 112 sayfada: {0:444, 4:232, 2:182, 1:179, 6:165, 5:136, 3:134, 7:124}
   (aday havuzlarla) — gerçek sayfalarda 0 ve 4 baskın. Faz sayfa başına değişiyor;
   padding-skoru (l2'deki 00-koşu toplamı) fazı güvenilir türetiyor.

## 3) S-KUTUSU — 20/~74 KARAKTER ÇÖZÜLDÜ (V481 durumu)

| harf | l2 | harf | l2 | harf | l2 | harf | l2 |
|---|---|---|---|---|---|---|---|
| `-` | 0x75 | `M` | 0x09 | `T` | 0x22 | `l` | 0x20 |
| `D` | 0x25 | `N` | 0x26 | `a` | 0x10 | `m` | 0x3f |
| `E` | 0x24 | `O` | 0x4e | `b` | 0x13 | `n` | 0x19 |
| `K` | 0x2d | `P` | 0x41 | `d` | 0x23 | `o` | 0x37 |
| `S` | 0x30 | `e` | 0x07 | `s` | 0x03 | `t` | 0x33 |

Kalır: ~54 karakter (rakamlar 0-9, kalan büyük/küçük harfler, nokta/iki nokta/alt çizgi...).
Kaynak kod: `scripts/v481_S_v2.json`.

## 4) KULLANICININ 15 STRINGİ — MEVCUT ÇÖZÜM DURUMU

| # | VA | havuz-hex | l2 (faz) | S⁻¹ (kısmi) |
|---|----|-----------|----------|-------------|
| 1 | 0x101816f3 | `5e5e422625` | `6a68703031` (f0) | □□□S□ |
| 2 | 0x10181701 | `354c4c353635212f2f422f` | `176a7803042335290d641b` | □□□s□d□□□□□ |
| 3 | 0x1018171c | `33396a4b41` | `050b7c5f47` | □□□□□ |
| 4 | 0x10181741 | `343d562a27` | `161b621c15` | □□□□□ |
| 5 | 0x10181753 | `2d69262f5e` | `195f14394a` | n□□□□ |
| 6 | 0x10181769 | `2f422f2f21` | `0d641b1913` | □□□nb |
| 7 | 0x101817e2 | `3332362722263f` | `05002033240419` (f6) | □·ltE□n |
| 8 | 0x10181804 | `485931312e3e51` | `5e4d3713080a67` | □□ob□□□ |
| 9 | 0x1018180e | `303c462431` | `361e601007` | □□□ae |
| 10 | 0x10181817 | `392526273e64` | `1b0312110c72` | □s□□□□ |
| 11 | 0x1018181f | `3f4c26273e64` | `1d6a12110c72` | □□□□□□ |
| 12 | 0x1018183f | `6a7e422f4624` | `485876197432` | □□□n□□ |
| 13 | 0x10181847 | `6a7e42233a27` | `485876150831` | □□□□□□ |
| 14 | 0x10181897 | `362627262322` | `140013101134` | □□ba□□ |
| 15 | 0x101818a3 | `3332362732` | `0124222110` | □ET□a |

(□ = S'de henüz olmayan karakter; · = l2 00 = düzmetin NUL ayracı)

## 5) DÜZMETİN DOMAİNİ (KESİN)

Çapa eşleşmeleri + .rdata sözlüğü (207 düzmetin, 0xaa4e00–0xaa6200): sayfa içerikleri
**HWID-spoofer veri tabanı** — SSD modelleri (SV300S37A120G, 850EVO120G, SKHYNIXP31M2,
SN5701TB ...), satıcı adları (KINGSTON, SEAGATE, LEXAR...), modül adları (ntdll),
bilgisayar-adı önekleri (DESKTOP-), menü/kelime havuzu (Name, Mobs, Wait Damage...).
Aynı sözlük .rdata'da düzmetin duruyor → bilinen-düzmetin saldırıları için sınırsız crib.

## 6) KALAN İŞ (dürüst)

1. S'nin ~54 karakteri: aynı yöntemle (00-ayraçlı segment ↔ sözlük, kelime-içi tekrar
   doğrulaması) — her yeni çapa S'yi büyütür; 20→40 karakter çözümü tek tur alır.
2. Faz türetimi padding'siz sayfalar için: near-duplicate sayfa çiftleri (0xC0 aralıklı,
   aynı içeriği paylaşan sayfalar — 0x101817b0/0x10181872 ailesi) faz kısıtı verir.
3. Tam S sonrası: 112 sayfanın tamamı + kullanıcı 15'i tek geçişte çözülür.
