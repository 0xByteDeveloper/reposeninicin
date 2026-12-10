# BL_05 — TESPİT + ÖZELLİK PARMAK İZİ

**Bileşen:** envanter tespit kapasitesi (B1/B2) · **Durum:** araçta (V468) ·
**KB:** knowledge/imzalar.yaml · **Öncül:** download/vmp394_tespitci.py (V467, 7/7)

## 1. İmza seti S1-S5 (yapısal — içeriğe değil)

| İmza | Kural | Anlam |
|------|-------|-------|
| S1 | ≥3 bölüm vsz>0 & rsz=0 | içerik paketlenmiş, bölümler sanal |
| S2 | props `5D 00 00 00 01` ≥1 konum | başlıksız LZMA ailesi |
| S3 | EP dev ham-veri bölümünde (rsz≥0x100000) | giriş VM stub'ına taşınmış |
| S4 | bölüm adı `.retard*/.UzA*/.vmp*` ailesinden | ad-isim uzayı (derleme-başı rastgele) |
| S5 | PE32 + IMAGE_FILE_DLL | aile hedef sınıfı |

**Neden yapı?** Stub baytları dosyadan dosyaya değişir (3/4033 ortak — V466-1);
yapı ise içeriğin şifrelenmesinden bağımsız kalır → yanlış-pozitife dirençli.

## 2. Teşhis kuralları

```
skor≥4 & S1 → PACKED — VMProtect 3.9.4 AİLESİ
skor≥3 & S1 → PACKED — muhtemel
!S1 & S2 & VM-akis & ad-ailesi → ACILMIS (önceden açılmış; VM akışı hâlâ paketli)
diğer → TEMİZ / FARKLI PACKER
PE32 değil / MZ yok → PE-DEGIL
```

## 3. Özellik parmak izi (çıktı şeması)

- EP RVA + bulunduğu bölüm; bölüm tablosu (ad/vsz/rsz);
- LZMA props konum(lar)ı; RSZ=0 bölüm listesi; VM akış bölümü + boyut;
- IAT ipucu: SING tipi (küçük ham-verili bölüm, .UzA1) / MOB tipi (yok — çağrı-başına);
- kapsam notu: dispatch profili / mutasyon sitesi / complexity katmanı statik
  taramayla ÇIKMAZ — devirt hattı (BL_06-08, V469) gerekir (dürüst sınır).

## 4. Test paketi (V467 devamlılığı — davranış kayması yasak)

| # | Girdi | Beklenen |
|---|-------|----------|
| 1 | metin2-mobware-v3.dll | PACKED 5/5 |
| 2 | Singularity_final.dll | PACKED 5/5 |
| 3 | MOB.UNPACKED.dll | ACILMIS 4/5 |
| 4 | SING.UNPACKED.dll | ACILMIS 4/5 |
| 5 | sentetik temiz PE | TEMIZ (1/5) |
| 6 | ELF (python3.13) | PE-DEGIL |
| 7 | rastgele baytlar | PE-DEGIL |

## 5. YARA kardeşi

`download/vmp394_aile.yar` aynı mantığı pe-modülüyle kodlar — havuz taramaları
için; araç içi mantıkla eşitlik testi (test_tespit) sürdürülür.
