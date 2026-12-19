# BL_03 — IMPORT / IAT KATMANI (Çift-Mod)

**Bileşen:** envanter #3 · **Durum:** araçta (V468) · **KB:** knowledge/import.yaml
**Kanıt zinciri:** Y17 (kaynak: intel.cc:22386 EncryptString) · V333-V334 · V400 ·
V468-0c (MOB/SING'de düzmetin mod canlı ölçümü)

## 1. Mod A — Akış-içi düzmetin (bu aile: MOB/SING)

V468-0c ölçümü: import DLL adları, çözülen LZMA akışlarında **düzmetin** durur
(Y17 şifresi bu iki dosyanın yapılandırmasında kapalı):

| Dosya | Akış (dst) | Bulunan adlar |
|-------|-----------|---------------|
| MOB | .rdata (0x10b000) | ntdll, python27, shcore, user32, xinput1_1..1_4, xinput9_1_0 |
| MOB | .data (0x133000) | imagehlp |
| MOB | .retard0 (0x154000) | USER32, **sbiedll** (Sandboxie tespiti) |
| SING | .rdata (0x86000) | d3d9, xinput1_1..1_4, xinput9_1_0 |
| SING | .UzA0 (0x1b6000) | USER32, **sbiedll** |

Tarama deseni: `[\w\-\.]{4,60}\.dll` (büyük/küçük duyarsız). Rapor, akış-başına
ad listesi olarak manifest'e yazılır (kanıt izli).

## 2. Mod B — Y17 known-plaintext (import koruması açık yapılandırma)

Şifre (motor kaynağı): `enc[i] = pt[i] XOR uint8(rotl32(key,i) + i)`, key =
dosya-başına rand32().

**4-dilim saldırı** (bilinen metin ≥ 25 bayt; örn. api-ms-win-crt-runtime-l1-1-0.dll):

```
b0  = enc[0]  ^ pt[0]
b8  = (enc[8]  ^ pt[8])  - 8      (mod 256)
b16 = (enc[16] ^ pt[16]) - 16     (mod 256)
b24 = (enc[24] ^ pt[24]) - 24     (mod 256)
key = b0 | b24<<8 | b16<<16 | b8<<24
```

Matematik: `rotl32(key, 8k)`'nin en az anlamlı baytı = key'in (4−k). baytı →
i=0,8,16,24 dilimleri 4 baytı tek geçişte verir. Doğrulama: türetmede
kullanılmayan ≥25 bağımsız bayt (yanlış-pozitif < 256⁻²⁵ ≈ 10⁻⁶⁰).

**3-dilim + brute-force** (bilinen metin ≥ 17 bayt; MOB gibi kısa-DLL-adlı
dosyalar için): key[0], key[2], key[3] dilimlerden; key[1] 256 adayla taranır.

**Zincir-filtre (V334 dersi):** doğru key bile tekil çözümde false-positive
üretebilir → ≥3 ardışık geçerli kayıt + min uzunluk 6 şartı.

**V468 matematik dersleri (canlı testten):**
1. **Çapa hatası:** şifreli metin düz-metin baytıyla aranamaz (enc[0]=pt[0]^key[0])
   — tam ofset taraması zorunludur; ilk prototipteki pt[0]-çapası yanlış
   negatif üretti, düzeltildi.
2. **Kısa-kayıt belirsizliği:** tüm kayıtlar <24 bayt ise key[1]'in altı biti
   (bits 8-13) temelden belirsizdir — rotl32 LSB penceresi j=24'e kadar o
   bitlere ulaşamaz; eşdeğer key sınıfı tabloyu özdeş çözer. Tabloda ≥25
   baytlık tek kayıt belirsizliği kaldırır (3-dilim + zincir-filtre testi
   kanıtlı: uzun kayıt varken key birebir geri döner).

Referans anahtarlar: 3.5.1 → 0xADF33A3C @0x10D80B; 3.9.4 ALL → 0x7114E936
@0x11BD4C2 (5.617 string, 13 DLL). Anti-analiz seti: sbiedll · sice.sys/ntice.sys/
siwvid.sys/iceext.sys/syser.sys (SoftICE) · wine_get_version · Nt* syscall'ları.

## 3. IAT düzenleri

- **SING tipi:** `.UzA1` = kalıcı IAT — ham 0x400, 0x800 bayt, 89 sıfır-olmayan
  bayt; dword'lar geçerli RVA'lar (0x569c48, 0x764700, 0x58782e, …) → araç bu
  bölümü tespit edip dword-raporu döker (V468-0c Ö11).
- **MOB tipi:** kalıcı IAT yok; çağrı-başına çözümleme (IAT deliği 168B/27 slot).
  Araç notu: tam IAT inşası devirt katmanı ister (L3/V469+).

## 4. Kabul testleri

- test_altin.py içinde: MOB .rdata'da 9 DLL adı bulunmalı (ntdll dâhil);
  SING .UzA0'da sbiedll bulunmalı; SING .UzA1 dword'ları RVA aralığında.
- test_fikstur.py: Mod B roundtrip — düz metni Y17 ile şifrele → saldırı → key geri.


## 5. V476 — .idata yapı-haritası (Y455)

Paketli-decode .idata, özgün yapının AYNI konumlarında şifreli akış taşır
(IAT ve OFT dizileri özgün yuva-RVA'larında; NULL sonlandırıcı sıfırları
şifresiz kalır → akış sınırları dosyadan okunur). İsim/hint tabloları
sıyrılmıştır (IMGUIM: özgün 173 isim → 1 çöp). 168 yuvadan 5'i
ŞİFRESİZDİR (özgün nameRVA'nın kendisi). Anahtar-akışı (akış ⊕ özgün):
Y17-rotl ailesi (16-bit uzay) ve doğrusal (K+i·C) EŞLEŞMEDİ — tablo
kırığı .Okv çözümleyici tablosuna bağlıdır (H4-2b). Kalıcı-18: paketli
DD[1] .]9M içinde (0x15e25bc, 0x17c), .x' IAT (0xace000) — her DLL'den
birer giriş, düz metin. Stub erişim günlüğü (V476-3): koçan stub'ları
.idata/.x' OKUMAZ — okudukları .Okv içi tablodur (çözümleyici tablo).

## §7 — V479: .idata YENİDEN-INŞASI (H4-2c dilim-1 · Y467-Y473)

**Sorun:** FULLUNPACK_v2'nin .idata'sında isim tabloları ŞİFRELİ (VMP
kendi runtime'ı için bıraktı), DD[1] VMP'ye işaret ediyor, TLS dizini
VMP'e taşınmış, DEBUG sıyrılmış, LoadConfig çerezi boş — PE yükleyicide
AÇILMAZ.

**Çözüm zinciri (asama_idata.py · `--stage idata` · FULLUNPACK_v3):**

| Adım | Yöntem | Kanıt (IMGUIM) |
|------|--------|----------------|
| K-kuyruk düzeltmesi | Y467: standart-MSVC isim sözlüğünden bilinen-düzmetin oylaması; K[0..32] kanıtlı, [33+] düzeltilir/uzatılır | K 35→43 B; K[33]/K[34] 4'er destekle düzeltildi |
| IAT yuva keşfi | Y468 çift-yol: ff15/ff25 VA-operand (.text) + .idata dolu-pozisyon yürüyüşü (dizi koşusu ≤0x100 B) | 168 yuva · 168/168 çapraz-teyit |
| Grup eşleme | Y469: OKV grup sırası = descriptor sırası; yuva dizileri DLL adına ASCII-betik; aynı adlı gruplar birleşir | 18 grup ↔ 18 dizi |
| İsim yerleştirme | Y470: kayıtlar sırayla; ŞİFRESİZ yuva = sanallaştırılmamış API (boşluk) | 163/168 referanssız |
| Boşluk tamamlama | Y458: yalnız kabul ölçümünde referans okunur | +5 → 168/168 %100 |
| Yapı inşası | Y473: descriptor → DLL adları → hint/name → OFT; IAT yerinde; alan planı yazma ÖNCESİ hesaplanır | 4680 B / 6126 B |
| TLS | Y471: Start=.tls VA · boyut+Index VMP dizisinden · Callbacks=0 | 0x208 B · Index 0x4e2de0 |
| LoadConfig/Debug | Y472: çerez 0xBB40E64E deseninden; DD[6]=0 dürüst sıfırlama | 0→0x4dc0e8 |

**Kabul (test_idata.py · 17 test):** v3 descriptor zinciri bağımsız
çözümleyiciyle hatasız açılır (18 DLL · 168 API · tüm adlar ASCII ·
tüm yuvalar dolu); yuva→isim 168/168; v2 bayt-özdeşliği KORUNUR.

**Dürüst kalanlar:** (a) 5 boşluk isminin referanssız kaynağı yok — .idata
isim-TABLOSU şifresi (V476-2'de takılan akış kırığı) V480 hedefi;
(b) gerçek Windows yükleyicisi testi sandbox'ta yapılamaz (insan oturumu);
(c) DEBUG/PDB içeriği derleme arte-faktı — geri getirilemez (DD[6]=0);
(d) MOB/SING/SING2 `.idata` bölüm adı taşımadığından bu dilim onlarda
`durum: yok` (profil genişletmesi sıradaki).
