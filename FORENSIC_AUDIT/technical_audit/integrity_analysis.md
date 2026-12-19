# Bütünlük / "Manipulated file" Analizi

## 1. Ölçek

"manipulated file / file corrupted / bütünlük / integrity" ailesi sohbet boyunca **94 mesajda 1183 kez** geçer — **1. günden (29.11) son güne (16.12) kadar süren, projenin en inatçı engeli.**

## 2. Mekanizmanın Çözülüşü (gerçek başarı hikâyesi)

Bu katman, projenin **en iyi belgelenmiş başarılarından** biridir:

1. **CRC modeli (30.11-01.12):** PYTHON CRC MODELİ %100 DOĞRULANDI — epilog rawCRC'leri emülatör kayıtlarıyla birebir. Segment yapısı: her segment CRC=0'dan başlıyor, (başlangıç, uzunluk) çifti VM akışından geliyor.
2. **Verdict anatomisi (01.12, V375-V376):** `cmp` bir ALDATMACA (bayrakları hiçbir dal tüketmiyor); gerçek karar `add ebp, ecx` — değer, akış konumunu belirliyor (OK/corrupt). Anahtar = EBX; akış sözcüğü w=0xe4af1223 statik imaj sabiti.
3. **Mutasyon boru hattı (V378):** `rol edx,1; add edx,0x24fe7638; ror edx,3` → `xor ebx,edx; add ebp,edx` (Y73 deseni) — dispatch delta'sı anahtardan bağımsız.
4. **Δk imza düzeltmesi (V484 + V414, 13.12'de V493 ile yeniden kanıt):**
   - MOB: EBX 0xf3faa6e0 → **0x79d9bb98** (Δk=0x8a231d78) → "File corrupted" HİÇ
   - SING: EBX 0x8128c1fc → **0x0702c7c1** (Δk_sing=0x862a063d) → NtRaiseHardError HİÇ
   - Unicorn "livestep" motorunda 128-141M talimatlık koşularla yeniden doğrulandı.
5. **Canlı testler (kullanıcı PC, 13.12):** Orijinal DLL → bütünlük doğal geçer (57+ dk, diyalog yok); 2-bayt header yaması → "File corrupted!" kutusu ÇIKTI → **VMP bütünlüğü PE header'ı da kapsıyor.**
6. **KozCRC statik port (V525, 16.12):** ROL7 sarmal-anahtarlı disk-CRC tablosu çözüldü (tablo dosyada TEK, seed=0x66d152a1); V524'ün yamalı baytları kayıt#0 kapsamındaydı; tablo yeniden kodlandı → 4/4 kayıt eşleşti; V525 SHA-doğru kuruldu. → **disk-CRC bacağı statik olarak çözülmüş oldu.**

## 3. Önemli Yan Bulgu

**V371 (02.12): "mobware = GERÇEKTEN KIRILMIŞ/YAMALANMIŞ" tezi** — emülasyondaki sistematik kusur arayışında dosyanın dağıtımda yamalanmış olabileceği sonucuna varıldı ("File corrupted!" doğru hüküm!). Bu tez sonraki turlarda Δk yaklaşımıyla dengelendi: dosya sağlam + anahtar ortam-bağımlı.

## 4. Neden Tekrar Tekrar Ortaya Çıktı

1. **Bütünlük, ortam anahtarına (EBX) bağlı:** emülatörde doğru anahtar üretilemedi (Windows DLL adresleri gerekiyordu) → "kapı" aşılamadı; Δk ile tasarım anahtarı zorlandı.
2. **Header dahil kapsam:** DYNAMIC_BASE temizlemek için bile 2-bayt yama yapıldığında yakalandı → her yama, tablonun yeniden kodlanmasını gerektiriyor (KozCRC bunu çözdü).
3. **Çözümün dağılımı:** Δk emülatörde, KozCRC statik port, canlı geçiş orijinal dosyayla — üç yol hiçbir zaman tek boru hattında birleşmedi.

## 5. Kalıcı Durum (16.12)

- Δk değerleri iki DLL için **kanıtlı ve kayıtlı** (yukarıdaki değerler).
- Disk-CRC tablo yeniden-kodlama algoritması **statik ve çalışır** (V525, 4/4).
- Orijinal dosya + yamasız süreç → bütünlük doğal geçer (kanıtlı).
- **Kural olarak öğrenildi:** dosyaya dokunmak yasak; her yama tablo yeniden-kodlaması gerektirir.

## 6. C++ Aktarımı

- CRC modeli + Δk hesaplayıcı → `unpack/integrity` modülü
- KozCRC ROL7 tablo yeniden-kodlayıcı → `unpack/crc_reencode`
- Δk değerleri + seed'ler → `knowledge/integrity_keys.yaml`
