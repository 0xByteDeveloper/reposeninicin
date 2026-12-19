# DURUM RAPORU — V470 (2026-12-10) — KARŞI-ÜRETİM KAPSÜLÜ: vmp394 v0.3.0 (Aşama C)

## Turun Hedefi (rehber §6, Aşama C)
"Karşı-üretim kapsülü: yamalı motorla bilinen-ayarlı test dosyaları → tespitçi/
unpacker regresyon havuzu (kapalı döngü Y25)" — kabul: **yeni dosya × 5 ayar:
teşhis doğru + unpack tam**. Bağımlılık notu: tohum taraması üretilen dosyalarda
da koşmalı.

## Sonuç Tek Cümlede
**5/5 ayar TAM (7 halkalı kabul zincirinin tamamı) + tek-komut CLI rc=0 ·
55/55 test yeşil · kapsül ilk koşuşta 66 yeşil testin gizlediği İKİ gerçek
hatayı yakaladı ve düzeltti.**

## 1) KAPSÜL FELSEFESİ — ÇİFT BAĞIMSIZ UYGULAMA
Packer motoru yerine, motordan **çıkan paketleme biçimini** birebir üreten bir
motor-vekili yazıldı (`vmp394/uretici.py`): props + PACKER_INFO (Src=RVA) +
FORMAT_RAW akışları + rsz=0 bölümleri + SING .UzA1 IAT dword tablosu + Ö3
sonlandırıcı düzeni (eşlenmeyen src + şifreli-bölge artığı). Her ayarın GERÇEĞİ
üreticide bilinir (özgün içerikler, Y17 key, OEP, altın) → araç çıktısı
kanıtıyla karşılaştırılır.

Kritik tasarım: V468-0d malzemeleştirme kuralı İKİ KEZ kodlandı —
`asama_bolum.py` (araç) ve `uretici._altin_kur` (bolumler.yaml'daki KURAL
METNİNDEN, koda bakılmadan). **5/5 ayarda bayt-özdeş çıktılar** (sha256 eşit) —
kural iki bağımsız okumada aynı sonuç (Ö21).

Determinizm: tüm rastgelelik hashlib-sha256 tohumlu; LZMA FORMAT_RAW
girdi+filtre belirleyicisi → KB'deki sha256'ler yeniden-üretimle çapraz
denetlenir (test 15 — üretici↔KB drift imkânsız).

## 2) AYAR KATALOĞU + KABUL ZİNCİRİ (7 halka × 5 ayar)

| Ayar | Sınanan yol | Sonuç |
|---|---|---|
| A_mob_temel | MOB temel hat · OEP 0x9EB0 aile-bilinen + KB 32/32 → DOĞRULANDI; `--oep-duzurt` KABUL (EP yazıldı) | TAM ✓ |
| B_sing_iat | SING · .UzA1 IAT tablosu: 24/24 dword malzemeleşmiş uzayda geçerli RVA · tespit iat_ipucu=.UzA1 · OEP 0x5F070 + 32/32 | TAM ✓ |
| C_y17_sifreli | Mod B: düzmetin yok; 17 kayıt key=0x7114E936 ile şifreli (özgün .rdata'da + V333 düzeni ham kopyada) → **key geri kazanımı kanıtlı**, ilk bulgu ham_dosya kaynaklı | TAM ✓ |
| D_hizasiz_coklu_aday | .data akışı 0x1234 B → rsz 0x1400 + 0xCC sıfır-dolgu · OEP adayları {0x24680 gerçek, 0xCF901 yem} → insan-onayı; `--oep-duzurt` RED (unpack kendisi TAM) | TAM ✓ |
| E_akissiz_tuzak | 5 rsz=0 bölümden .retard9 PACKER_INFO'da karşılıksız → çıktıda rsz=0 KALDI (dokunulmazlık) · props@0x800 · .rsrc yok | TAM ✓ |

Halkalar: teşhis 5/5 · akış↔altın bayt-bayt · unpack sha256 ↔ bağımsız altın ·
import doğrulama · OEP aday gerçekle eşit · tohum koşusu hatasız (§6 bağımlılık
notu yerine getirildi) · altın kopya ACILMIS (döngünün dönüş yönü).
Süre: üretim+kabul 5 ayar ≈ 10 sn (tohum dahil).

## 3) KAPSÜLÜN METRİK DEĞERİ — İLK KOŞUŞTA İKİ HATA (Ö22)
66 yeşil testin (27+39) gizleyebildiği iki ÖLÜ-YOL hatası, kapsül ilk koşuşta
yakaladı:

1. **Mod B fallback KB yolu yanlıştı** (`asama_import._y17_fallback`:
   `import.bilinen_metin_listesi` → doğrusu
   `import.mod_b_sifreli_y17.bilinen_metin_listesi`). V468 testleri Mod A hep
   dolu olduğundan bu yolu HİÇ koşmamıştı; Ayar C ilk koşuşta KeyError ile
   yakaladı. Düzeltildi + Ayar C ile uçtan uca kanıtlandı (key geri kazanımı).
   **Ders: hiç koşmayan yol = kanıtlanmamış yol.**
2. **x86mini tampon-ucu:** işlenenleri bölüm sonunu AŞAN talimat (ör. son
   baytta jcc disp8'i) `buf[j-1]` ile IndexError üretirdi. V469'un 4,1 M
   talimatlık gerçek-bölüm süpürmeleri bu uç-duruma rastlamamıştı; Ayar E
   yakaladı. Düzeltme: `j > n → 1-bayt skipdata` (geçersiz-talimat kuralıyla
   uyumlu) — süpürme artık her bölüm boyunda güvenli.

Ek üretilen ders: **isim-yapışması** (Ö26) — düzmetin isim bloğu öncesinde
rastgele bayt varsa regex uzar ('ud3d9.dll' yanılsaması); üretici öncü NUL
yazar, gerçek dosyalarda NUL-sonlu kayıt düzeni doğal çözer.

## 4) CANLI YOL KANITLARI (risk tablosu maddeleri teste bağlandı)
- **Akışsız rsz=0 bölüm dokunulmazlığı** (§5.3 adım-2): ilk uçtan-uca kanıt (Ö23).
- **Hizasız akış yuvarlaması** (risk: 'düşük olasılık'): 0x1234→0x1400 +
  sıfır-dolgu canlı; artık kalıcı test (Ö24).
- **Çoklu-aday + insan-onayı protokolü** (B6): yem 0xCF901 (gerçek MOB'daki
  ikinci adayın RVA'sı!) ile 2 aday → `--oep-duzurt` REDDEDİLDİ, unpack TAM
  kaldı; doğrulanmış adayda (Ayar A) EP yazımı çalıştı (Ö25).

## 5) TESTLER: 55/55 YEŞİL
V468: 27 · V469: 12 · **V470: 16 yeni** (tespit 5/5 · akış↔altın · unpack
sha256 · akışsız dokunulmazlık · hizasız yuvarlama · Mod A isimleri · Mod B
key · IAT dword · OEP aday/bilinen · `--oep-duzurt` kabul VE red · tohum koşusu
· altın ACILMIS · CLI duman · KB sha256 çaprazı · havuz kararlılığı).
İki hata düzeltmesi 39 eski testte REGRESYON üretmedi (55/55).

## Teslimatlar
```
vmp394/uretici.py            — motor-vekili kapsül üreticisi (5 ayar, deterministik)
vmp394/asama_import.py       — Mod B ölü-yol düzeltmesi (KB yolu)
vmp394/x86mini.py            — tampon-ucu koruması (j>n → skipdata)
tests/test_karsi_uretim.py   — 16 kapalı-döngü testi
knowledge/karsi_uretim.yaml  — ayar kaydı + sha256'ler (makine-okur)
doc/BL_12_Kapali_Dongu.md    — bileşen-12 belgesi
work/karsi_uretim/           — regresyon havuzu (10 dosya, ~13 MB; yeniden üretilebilir)
work/v393/v470_karsi_uretim_sonuc.json — ham kabul turu kanıtı
DEV_PROJECT_GUIDE.md         — Aşama C ✅ + Ö21-Ö26 + L5 ✅ (sürüm 1.1)
CHANGELOG.md                 — v0.3.0
```

## GitHub DURUMU (düzeltme)
Bu turun başında tespit: **GitHub main HEAD 90c7247 (V467-8) idi — V468 ve
V469 hiç push edilmemişti** (önceki oturum yalnız yerel commit yapmıştı;
özetlerde geçen 'c74c732' uzakta YOK). Bu tur V468+V469+V470 birlikte push
edildi (2 commit: önce monorepo araç V468+V469 hali, sonra V470 kapsülü +
düzeltmeler; git-data API ile — 1 GB'lık klon olmadan).

## Sırada (rehber §6)
- **D (V471):** sürüm matrisi 3.5.1-3.9.4 (universalAllver 12 örnek — örnek
  temini indirme/kampanya aksına bağlı; kapsül D aşamasına varyant üretimiyle
  köprü verebilir);
- **E (V472):** BL_07-08 (mutation/ULTRA yöntem kataloğu özetleri);
- **İ6:** kampanya süreçleri oturum dönüşümünde DURDU — son kontrol noktası
  V464-1 (kapsam %16,7 · hit 0 · λ=0,50 · P(0)=%60,5). Restart ayrı aksın
  kararı (K9): betik hazır `scripts/v460_b_kampanya_restart.sh`; hit gelirse
  yarı-oto λ=3,0 protokolü geçerli.
