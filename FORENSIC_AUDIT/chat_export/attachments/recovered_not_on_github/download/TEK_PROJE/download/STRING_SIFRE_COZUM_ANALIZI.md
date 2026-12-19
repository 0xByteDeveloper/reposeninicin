# STRING ŞİFRESİ ÇÖZÜM ANALİZİ — SINGULARITY (V481 · İş-1)

**Hedef:** `Singularity.vmp.UNPACKED.dll` `.data` sayfalarındaki şifreli stringlerin
TAM çözümü.
**V481 sonucu:** Şifremodeli **kanıtlandı**; S-kutusu 20/74 karakter çözüldü;
kalan ~54 karakter için yöntem hazır (tek tur).

---

## 1) V480'DEN V481'E GEÇEN YENİ KANITLAR

| # | Bulgü | Kanıt |
|---|-------|-------|
| 1 | Sayfa yapısı 112 adet, kesin ayrıştırıcı | `v481_1..10_*.py` — [01][xx 00] imzası + ofset-dizisi + 00 00 |
| 2 | Null-padding = literal CYCLE koşuları | .data'da **2.336 adet** ≥6B CYCLE-literal koşusu (V480'de 2 tabloda biliniyordu) |
| 3 | Şifre bileşik model | `havuz = S(P) ⊕ CYCLE[(i+φ)%8]` — saf XOR değil (tüm-faz testleri reddetti), saf ikame değil (faz dağılımı), bileşik |
| 4 | S(0)=0 | padding sayfalarında l2=00 koşuları |
| 5 | l2 00 = düzmetin NUL ayracı | segment bölme; `Name`/`Mobs`/`ntdll`/`DESKTOP-` çapaları 00-ayraçlı segmentlerde |
| 6 | Faz sayfa başına değişir | dağılım {0,4 baskın}; padding-skoru türetimi güvenilir (skor≥15 → 70 sayfa) |

## 2) ÇAPA EŞLEŞMELERİ (doğrulanmış, kelime-içi tekrar kuralıyla)

```
Name     ↔ 26 10 3f 07    (N→26 a→10 m→3f e→07)
Mobs     ↔ 09 37 13 03    (M→09 o→37 b→13 s→03)
ntdll    ↔ 19 33 23 20 20 (n→19 t→33 d→23 l→20 l→20 — çift 'l' kendi-içi doğrulama)
DESKTOP- ↔ 25 24 30 2d 22 4e 41 75  (D→25 E→24 S→30 K→2d T→22 O→4e P→41 -→75)
```

Reddedilen sahte eşleşmeler (ders): tüm-harfleri-farklı kelimeler (SKHYNIXP31M2,
Distance:%.2f, SEAGATE) rastgele segmentlere takılabiliyor → **kelime-içi tekrar
doğrulaması zorunlu** (tekrarlanan harf aynı l2 baytına, tekrarlanan l2 aynı harfe
inmeli). Bu kural V481'de eklendi; S artık çelişkisiz.

## 3) S-KUTUSU DURUMU — 20/74

`-`75 · D25 · E24 · K2d · M09 · N26 · O4e · P41 · S30 · T22 · a10 · b13 · d23 ·
e07 · l20 · m3f · n19 · o37 · s03 · t33  — (kaynak: `scripts/v481_S_v2.json`)

Kullanıcı 15'in anlık okuması envanter MD'sinde (§4): kısmi parçalar
(`ltE`, `ob`, `ba`, `ET`, `n`, `s`, `d`, `S`, `ae`...) — S tamamlanınca bütünleşir.

## 4) YÖNTEM (tekrarlanabilir — scripts/v481_*.py)

1. **Ayrıştır**: [01][xx 00] + ofset-dizisi + 00 00 + havuz + ikili-kuyruk (112 sayfa)
2. **Faz türet**: her sayfada 8 faz × l2; padding-skoru (00-koşu toplamı) maksimum faz
3. **Segmentlere böl**: l2'yi 00+ koşularından böl → her segment S(düzmetin-kelime)
4. **Sözlük eşle**: her segment ↔ .rdata sözlüğü (207 düzmetin; SSD/HWID/menü domain'i);
   kelime-içi tekrar + global S enjeksiyon tutarlılığı
5. **S'yi büyüt**: her yeni çapa S'ye ekler; S büyüdükçe yeni eşleşmeler doğar (öz-besleme)

## 5) KALAN YOL (V482+)

1. **S tamamlama** (~54 karakter): adım 3-5 aynı tarama; 20→40+ karakter tek tur.
   Uzun ve tekrarlı sözlük kelimeleri önceliklendir (güven skoru = uzunluk+tekrar×2).
2. **Faz (padding'siz sayfalar)**: near-duplicate sayfa çiftleri — 0xC0 aralıklı
   sayfalar aynı içeriği farklı ofsetlerle paylaşır (kanıt: 0x101817b0/0x10181872
   çifti, 12 baytlık ortak blok +1 kaydırmalı). Ortak blok = aynı faz kısıtı.
3. **VM türetmesi (uzun vadeli)**: φ_sayfa'nın VMProtect bytecode'u içindeki üretimi —
   Y474 çağrı-bağlam yönteminin string varyantı.

## 6) DÜRÜST KALANLAR

- Kullanıcı 15'inin **tam düzmetini henüz yazılamadı** (S %27 dolulukta); kısmi
  parçalar envanterde. Yöntem kanıtlandı, kalan düz iş.
- Faz, padding'siz sayfalarda (kullanıcının iki sayfası dâhil) hâlâ 8 adaydan
  skorlanıyor; near-duplicate kısıtı bunu 1-2'ye düşürecek.
- "K sabiti mi üçgenli mi?" sorusunun nihai cevabı: **ikisi de değil** — 8-bayt
  CYCLE (32 16 14 06 22 26 34 36) XOR'u + sabit S-kutusu ikamesi + sayfa-fazı.
