# CHANGELOG — vmp394 aracı

## v0.1.0 — V468 (2026-12-10)

İlk sürüm: tek-komut "dosya → teşhis → aç" hattı (KAPASITE_ENVANTERİ D-2 çekirdeği).

### Eklenenler
- **Aşama 1 — tespit:** S1-S5 yapısal imzalar + teşhis + parmak izi
  (V467 tespitçi davranış birebir; 7/7 test devamlılığı).
- **Aşama 2 — LZMA:** props → PACKER_INFO (Src=RVA yorumu önce, ham yedek) →
  FORMAT_RAW decode (LZMA1, dict 1<<24, lc3 lp0 pb2); sessiz-sıfır tuzağına
  karşı katı boş-çıktı denetimi (V335 dersi).
- **Aşama 3 — malzemeleştirme:** altın-düzen PE yeniden-inşası (RSZ=akış
  uzunluğu, sıralı append, EP dokunulmaz) — MOB+SING **sha256 altınla bayt-özdeş**.
- **Aşama 4 — import (çift-mod):** Mod A akış-içi düzmetin DLL taraması;
  Mod B Y17 known-plaintext (4-dilim + 3-dilim/zincir-filtre fallback).
- **Aşama 5 — OEP:** maskeli DllMain prolog taraması (6D/7D) + aile-bilinen
  değer + 32/32 doğrulama; EP yazımı yalnız --oep-duzurt ile, doğrulanmış
  adayla (insan-onay protokolü).
- **Bilgi tabanı:** knowledge/*.yaml (imzalar, lzma, bolumler, import, oep,
  altin) — mini-YAML ayrıştırıcı, sıfır bağımlılık; MD↔YAML↔kod çapraz testi.
- **Belgeler:** doc/BL_01..BL_05 + DEV_PROJECT_GUIDE.md (15 kilitli karar +
  yol haritası + 15 canlı ölçüm).
- **Güvenlik:** salt-okur girdi; out/<sha256>/ kum havuzu; 512MB decode üst
  sınırı; katı hata raporu (aranan/bakılan/bulunan/neden).

### Kanıtlar
- Altın: 2/2 sha256 bayt-özdeşlik (MOB 4bbc8e5c…, SING a5f7a7bf…).
- Tespit: 7/7 (V467 devamlılığı).
- Fikstür: sentetik packed-PE roundtrip; LZMA format roundtrip; Y17 4-dilim;
  3-dilim + zincir-filtre; kısa-kayıt belirsizliği olgusu; yanlış-metin
  yanlış-pozitif yokluğu.
- Toplam: 27/27 test yeşil.

### Bilimsel bulgular (bu sürümde)
- PACKER_INFO Src alanı RVA uzayındadır (Y16 netleştirmesi).
- Malzemeleştirme kuralı (Ö8) altın dosyalardan türetildi ve kanıtlandı.
- DllMain prologu iki varyanttır: 83 6D (sub) / 83 7D (cmp) — maskeli desen.
- Y17 çapa hatası: şifreli metin düz-metin baytıyla aranamaz.
- Y17 kısa-kayıt belirsizliği: <24 B kayıtlarda key[1] altı biti temelden
  belirsiz; ≥25 B tek kayıt yeterli.

## v0.2.0 — V469 (2026-12-10)

Aşama 6 — devirt tohum raporu: "saatler" katmanına (devirt) statik girdi üretimi.

### Eklenenler
- **Aşama 6 — tohum (`--stage tohum` / all):** Y158 süpürme+hizalı yürüyüş ·
  Y161 kararlanabilir-jcc kuyruk izleme · Y167 aile-profili bölüm seçimi
  (MOB .retard1 · SING .UzA0; bilinmeyen profilde otomatik).
- **x86mini:** sıfır-bağımlılık x86-32 çözücü (uzunluk tam alfabe + anlamsal
  alt küme; FPU/grup geçerlilik tabloları capstone 5.0.9'dan türetilmiş) —
  capstone küme-paritesi %99,3/%99,5 (4,1 M talimat); 7 MB bölüm ≈ 6 s.
- **Site envanteri:** MOB 2.970 (+%5,2) · SING 1.997 (−%5,2) — kabul bandı
  ±%6 (KB tohum.yaml'da gerekçeli: iki metodolojik varyant hedefi iki yönden
  sınıyor; V389 yürüyüş uygulamasının birebir kopyası arşivlenmemiş).
- **Tramplen kataloğu:** MOB 4 (Y161 bilinen 0x70aab2·0xbc5cd8 ✓ + 2 yeni) ·
  SING 3 (Y167 bilinen 0x45dd13 ✓ + 2 yeni).
- **L1/L2 adayları:** 57C3/56C3 konum listesi + KB-bilinen üyelik doğrulaması
  (MOB L1 0x56e150 ✓ · L2 0x74c9a0 ✓).
- **Çıktılar:** manifest `tohum` bölümü + kum havuzuna tam liste
  (`tohum_siteleri.json`: site + dispatch-sonu RVA'ları).
- **Bilgi tabanı:** knowledge/tohum.yaml (referans sayılar, kalibrasyon
  sabitleri, bilinen tramplen/L1L2, V462 L2 sözlüğü 41 adres).
- **Belgeler:** doc/BL_06_Devirt_Tohum.md · rehber Ö16-Ö20 ölçümleri.
- **Testler:** 12 yeni (altın bantlar · tramplen/L1L2 üyelik · sentetik
  mini-VM 3 sınıf + reddedilenler · x86mini semantiği · KB çapraz) → 39/39.

### Bilimsel bulgular (V469)
1. Süpürme alfabesi: lodsd dahil değilse SING −%8 (Y158'in 'TÜM yükleme'
   ifadesi harfiyen doğru).
2. Ret-iptal katı kuralı −%16 maliyetler — junk-ret geçişi doğru denge.
3. Jcc kararı yalnız işaretsiz koşullardan türetilebilir (jne/jg/jl
   stream>yığın değişmeziyle kararlanamaz — Y161 kümesinin ilkesel doğruluğu).
4. Yükleme-sınırı: yürüyüş son_rva hariç tutar — tramplen bölüm sonundaysa
   site kaybolur (sentetik fikstür dersi).
