# BL_04 — OEP (Özgün Giriş Noktasi) KEŞFİ + 32/32 DOĞRULAMA

**Bileşen:** envanter #4 · **Durum:** araçta (V468) · **KB:** knowledge/oep.yaml
**Kanıt zinciri:** Y18 (EP taşınır ama OEP baytları silinmez) · Y60 (MOB statik
kurtarma) · Y63 (SING TLS-VA) · B6 (32/32 ölçütü) · V468-0b/0c canlı

## 1. Olgular

1. Packed dosyanın EP'si **VM girişini** gösterir (MOB 0x78777d @.retard1 ·
   SING 0x5408d3 @.UzA2).
2. Özgün giriş baytları, çözülen `.text` akışında **sapasağlam** durur (Y18).
3. OEP değeri packed dosyada **düz dword olarak YOKTUR** (V468-0b Ö12: ne VA ne
   RVA biçimi bulunamaz) → düz arama yetmez; aday üretimi + doğrulama gerekir.

## 2. Aday üretimi — DllMain prolog imzası (V468-0c keşfi)

```
imza : 55 8B EC 83 ?? 0C 01 75     (4. bayt MASKELİ)
oku  : push ebp; mov ebp,esp; sub|cmp dword [ebp+0Ch],1; jne …
anlam: DLL giriş noktası (DllMain / _DllMainCRTStartup) başlangıcı
```

İki varyant ölçüldü: **MOB @0x9EB0 = `83 6D` (sub)** · **SING @0x5F070 =
`83 7D` (cmp)** — derleyici farkı, aynı semantik aile. Araç maskeli tarama
yapar (`desen_ara`, joker `??`). Ölçülmüş 32 bayt:

- MOB @0x9EB0: `558bec836d0c017527568b750856e8b71d4900c36a006a006a0068b09c00106a`
- SING @0x5F070: `558bec837d0c01751fff750853e8f58f30006a006a00ff75086870ef05106a00`

## 3. Doğrulama protokolü (B6 + yeni dosya kuralları)

```
1. aday listesi üret (prolog imzası)
2. aile-bilinen değer var mı? (KB: MOB 0x9EB0 / SING 0x5F070) → karşılaştır
3. tek aday + eşleşme          → OTOMATİK doğrula (32/32 referansla)
4. çoklu aday / aile-dışı      → rapor + İNSAN ONAYI (yanlış EP yazımı engellenir)
5. 32/32 kuralı: aday RVA'daki 32 bayt referansla (altın/orijinal) birebir olmalı
```

## 4. EP yazımı politikası

- **Varsayılan (altın-düzen): EP DOKUNULMAZ** — altın UNPACKED dosyalar EP'yi
  değiştirmedi (V468-0d Ö7: başlık farkı yalnız 8 bölüm alanı).
- `--oep-duzurt` bayrağı: doğrulanmış OEP değeri `AddressOfEntryPoint`'a yazılır
  → koşulabilir çıktı. Doğrulanmamış aday ASLA otomatik yazılmaz.

## 5. Aile-bilinen değerlerin kökeni (yöntem notu)

- MOB 0x9EB0: Y60 çağıran-zinciri tırmanması (statik OEP kurtarma, V375).
- SING 0x5F070: Y63 TLS-VA tuzağı + thread-spawner tırmanışı (V375).
- Bu yöntemler devirt katmanına dayanır; aracın statik yolu prolog imzasıdır —
  iki bağımsız yol aynı değere ulaşır = çapraz-kanıt.

## 6. Kabul testleri

- test_altin.py: her iki dosyada OEP adayı = bilinen değer; 32 bayt altınla eşit.
- test_fikstur.py: sentetik PE'de bilinen OEP'li .text → aday üretimi isabetli.
