# DURUM RAPORU — V467 (2026-12-09) — PACKER TESPİTÇİSİ PROTOTİPİ: 7/7 TEST

## Turun Kanıtlanmış Başlıkları

### TESPİTÇİ ARAÇ ÇALIŞIYOR (V467-1)
- **vmp394_tespitci.py** (download/): dosya → teşhis + güven skoru (5 imza)
  + özellik parmak izi (EP/bölüm, LZMA konumu, VM akış bölgesi, RSZ=0
  bölümler, IAT adayı);
- imza seti: S1 RSZ=0 deseni · S2 LZMA props tek konum · S3 EP dev şifreli
  bölümde · S4 .retard*/.UzA*/.vmp* ad ailesi · S5 32-bit DLL;
- **YARA kuralı** (vmp394_aile.yar): aynı mantık pe-modülüyle — havuz
  taramalarına hazır.

### TEST PAKETİ: 7/7 GEÇTİ (V467-2)
| test | dosya | beklenen | bulunan | güven |
|------|-------|----------|---------|-------|
| TP | metin2-mobware-v3.dll | PACKED | PACKED — VMProtect 3.9.4 AİLESİ | **5/5** |
| TP | Singularity_final.dll | PACKED | PACKED — VMProtect 3.9.4 AİLESİ | **5/5** |
| TN | MOB.UNPACKED.dll | ACILMIS | ACILMIS (VM akışı hâlâ paketli) | 4/5 |
| TN | SING.UNPACKED.dll | ACILMIS | ACILMIS | 4/5 |
| TN | sentetik temiz PE | TEMIZ | TEMIZ / FARKLI PACKER | 1/5 |
| TN | ELF (python3.13) | PE-DEGIL | PE-DEGIL | 0 |
| TN | rastgele baytlar | PE-DEGIL | PE-DEGIL | 0 |

### ÖRNEK PARMAK İZİ ÇIKTISI (sorgu = "hangi özelliklerle şifreli?")
- **SING**: EP=0x5408d3 (.UzA2 içinde) · LZMA props @0x202ed9 · VM akış
  .UzA2 (0x6f0200 ham) · RSZ=0: .text/.rdata/.data/.UzA0 · **IAT adayı:
  .UzA1 (0x800 ham)**;
- **MOB**: EP=0x78777d (.retard1) · LZMA @0x1978c3 · VM akışı .retard1 ·
  RSZ=0: .text/.rdata/.data/.retard0 · IAT adayı yok (çağrı-başına düzen);
- iki farklı koruma ayarı (bölüm adı aileleri + IAT düzeni) araç
  çıktısında AYRIŞIYOR — "hangi özelliklerle" sorusunun çalışan cevabı.

### KAPSAM SINIRI (dürüst)
- statik katman: yapısal teşhis + parmak izi;
- dispatch profili / mutasyon sitesi / complexity katmanı → devirt hattı
  ister (Y13/Y32/Y167) — araç çıktısında açıkça işaretli.

## Oturum Kapanışı (V464-V467)
- V464 izleme-5: kampanya canlı, s1 temiz hız penceresi 4,36 M-lane/sn;
- V465: faz makinesi KAPALI-FORMÜL 126/126 + tip = karakter
  sınıflandırıcısı 126/126 + gizli durum YOK;
- V466: kapasite envanteri (12 bileşen + tespit + anında çözüm matrisi);
- V467: tespitçi 7/7 + YARA + parmak izi.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0** · SING **100,0** · GENEL **%99,3** (kampanya %16,7) · çatlak
yok. Seriler korundu + yeniler: faz üretimi 126/126 · tip sınıflandırıcı
126/126 · tespitçi 7/7.

## Canlı
- kampanya SING: s0 426/1303 (ağır birim) · s1 10/1303 · hit 0 · λ=0,50 ·
  P(0)=%60,5 — hit gelirse ANINDA λ analizi;
- indirme: 429 kalıcı (Y453) — insan-oturumu yolu.

## Arşiv
0787013 (V463-8) → V464 → V465 → V466 → V467 teslimatı: 4 rapor +
KAPASITE_ENVANTERI.md + vmp394_tespitci.py + vmp394_aile.yar + 5 JSON +
betikler.

## Sonraki Oturum Önerisi (V468+)
- kampanya izleme-6 (s0 ağır-birim bitişi + s1 dağılım netleşmesi);
- unpacker araçlaştırma (KAPASITE_ENVANTERI.md D-2): 5-adım reçeteyi
  tek-komut araca dönüştür + tespitçiyle birleştir (dosya → teşhis →
  aç);
- hit gelirse anında λ=3,0 sınaması.
