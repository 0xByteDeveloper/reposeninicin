# BL_02 — BÖLÜM MİMARİSİ + MALZEMELEŞTİRME (Altın-Düzen PE Yeniden-İnşası)

**Bileşen:** envanter #5 · **Durum:** araçta (V468) · **KB:** knowledge/bolumler.yaml
**Kanıt zinciri:** V365-V366 (RSZ=0 deseni) · Y32-Y33 · V468-0d (kural canlı, 2/2 sha256)

## 1. RSZ=0 deseni

Packer, özgün bölümleri (`.text/.rdata/.data` + aile bölümü `.retard0/.UzA0`)
**sanal bırakır** (vsz dolu, rsz=0) ve içeriklerini LZMA akışlarıyla geri getirecek
şekilde dev VM bölümüne paketler. Bu, S1 imzasının da temelidir: yapı, içeriğin
şifrelenmişliğinden bağımsızdır → tespit güçlü.

Aile profilleri (KB'de makine-okur):

| Profil | rsz=0 bölümleri | VM akış bölümü | IAT düzeni |
|--------|-----------------|----------------|------------|
| MOB | .text .rdata .data .retard0 | .retard1 (0x6b0400 ham) | kalıcı yok — çağrı-başına; delik 168B/27 slot |
| SING | .text .rdata .data .UzA0 | .UzA2 (0x6f0200 ham) | .UzA1 kalıcı IAT (0x800 ham) |

## 2. Malzemeleştirme kuralı (V468-0d — altın dosyalardan türetilmiştir)

```
girdi : packed dosyanin TAMAMI + decode akışları {dst_VA: içerik}
kural :
  son_ham_uc = max(bölüm.ham + bölüm.rsz) for rsz>0 bölümleri   # packed'taki
  for bölüm in rsz==0 bölümleri (tablo sırasıyla):
      akış = decode.get(bölüm.va)          # yoksa bölüm DOKUNULMAZ kalır
      rsz  = len(akış)                     # 0x200 hizasına yuvarla + sıfır-dolgu
      ham  = son_ham_uc                    # sıralı append
      son_ham_uc += rsz
çıktı : kopya + yeni bölüm-tablo alanları (rsz/ham) + akış içerikleri yeni ofsetlerde
```

**Ö7 ölçümü:** packed→altın dönüşümde başlıklardan YALNIZCA 8 dword değişir:
malzemeleşen 4 bölümün `SizeOfRawData` + `PointerToRawData` değerleri. EP, checksum
ve diğer tüm alanlar aynı kalır. (Altın dosyalar EP'yi değiştirmemiştir — OEP
yazımı ayrı ve opsiyonel bir bayraktır, bkz. BL_04.)

## 3. Altın hedef değerleri (kabul testi)

| Dosya | .text ham | .rdata ham | .data ham | 4. bölüm ham | sha256 (çıktı hedefi) |
|-------|-----------|------------|-----------|---------------|------------------------|
| MOB | 0x6b1000 | 0x7bac00 | 0x7e2400 | .retard0 0x800e00 | 4bbc8e5c…2169e7b8 |
| SING | 0x6f1800 | 0x776800 | 0x849200 | .UzA0 0x8a4c00 | a5f7a7bf…1732a05f |

Araç bu sha256'leri üretmek ZORUNDADIR (test_altin.py) — bayt-düzeyinde kanıt.

## 4. ACILMIS kopya ayrımı

Önceden açılmış kopyada bölümler maddeleşmiştir (rsz dolu) ama VM akış bölümü
hâlâ ham/paketlidir → teşhis `ACILMIS` (S1 yanlış + S2 doğru + ad ailesi var).
Ayrıca: RSZ=0 bölümlerin varlığı + decode edilebilir tek props → statik unpack
tekrar uygulanabilir; akış zaten çözükse decode boş döner → hata raporlanır.

## 5. Kabul testleri

- test_altin.py: 2/2 sha256 eşitliği (BL_01 + BL_02 + BL_03'ün EP-dokunmaz kuralı birlikte).
- test_fikstur.py: sentetik PE'de roundtrip (üret → pack simülasyonu → unpack → eşitlik).
