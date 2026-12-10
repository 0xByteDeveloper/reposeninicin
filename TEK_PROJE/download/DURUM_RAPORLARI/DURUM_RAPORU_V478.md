# DURUM RAPORU — V478 (2026-12-11) · TEK PROJE KURULUMU + Ö79

**Tur türü:** Yönetim talimatı — "tek klasör proje yok mu? tüm V-raporlarını
tara, her şeyi ANA PROJE'ye aktar, dürüstçe söyle ne kalıyor". 4 iş birden
(god-mod): (n) tam arşiv taraması → (n+1) entegrasyon → (n+2) dokümantasyon
→ (n+3) kanıt + keşif.

## 1) TAM ARŞİV TARAMASI

V372→V477 arası **100 durum raporunun tamamı** satır-satır tarandı (4 paralel
tarama birimi); Y1-Y466 kataloğu, TotalGuided FAZ 0-11, KAPASITE_ENVANTERI
ve GOD_SSS_TIER_REHBERI ile çapraz bağlandı. Çıktı: **GELISIM_TARIHI.md**
(7 dönem + 21 formüllük matematik envanteri + hata-düzeltme disiplini tablosu).

## 2) TEK PROJE KURULUMU (v0.6.0) — `download/TEK_PROJE/`

```
TEK_PROJE/
├── Project.py            ← TEK GİRİŞ (unpack / matris / izleme / test)
├── vmp394/               ← 17 modül (+ asama_okv + izleme YENİ)
├── knowledge/            ← 13 YAML (+ okv.yaml YENİ)
├── doc/ · tests/ (154)   ← BL_01-12 + tam test paketi
├── work/                 ← altın ikililer (MOB/SING/SING2/IMGUIM — 66 MB)
├── download/             ← Yontemler + TotalGuided + DURUM_RAPORLARI (100)
└── GELISIM_TARIHI.md · KALAN_ISLER.md · KAYNAK_HARITASI.md · README.md
```

**"vXXX betiği kullan" dönemi KAPALI**: V476/V477 zinciri (v476_4 +
v477_13 + v477_14) genelleştirilip `asama_okv.py` olarak pakete taşındı —
sabit yol yok, bölümler yapısal kurallarla bulunur; OKV sınıfı olmayan
profillerde yumuşak `durum: yok` (K13).

## 3) ENTİGRASYON KANITI (bayt-özdeşlik)

`Project.py unpack ImguimDemo.vmp.exe --stage okv --referans ImguimDemo.exe`
→ **FULLUNPACK_v2.exe sha256 = 5fcef2e21303e32c…d4bedae7a — V477 betik
zinciri üretimiyle BAYT-ÖZDEŞ.** Tek komut, aynı çıktı. Ayrıca: referanssız
import 262 girdi (V477: 266 — NUL-sonlanma kalite filtresiyle), OEP
0xb1dcd (KB-bilinen CRT, B6 + V476-4 kuralı), .text fark 2284→53 (V477 ile
aynı), kalan bölge 13 (aynı).

**Beraberlik çözücü (yeni kural):** çapa-oylamasındaki eşit-oy konumları
(IMGUIM konum 30: **18-18 beraberlik** — 0xe0 vs 0xe8) artık tam-geçerli-
çözüm kayıt sayısıyla deterministik ayırt edilir (0xe8: 5 kayıt > 0xe0: 4).
V477 koşusu set-yineleme sırası şansıyla doğru değeri bulmuştu; kural şansa
son verdi.

## 4) Ö79 KEŞFİ — OKV AİLE-GENELİ (entegrasyonun anında ödülü)

OKV kayıt dizisi + konumsal-XOR isim şifresi **AİLE-GENELİ** import
korumasıdır — V477 yalnız IMGUIM'de denemişti; tek-komut hat 4/4 örnekte
referanssız çalıştı:

| Örnek | Kayıt | K | Referanssız dll!api | Bağımsız teyit |
|-------|-------|-----|---------------------|----------------|
| MOB | 408 | 31 B | **298** | PathStripPathA (V390 mini-IAT 0x105cd000) |
| SING | 472 | 34 B | **308** | d3dx9_43 (V376 modül envanteri) |
| SING2 | 411 | 35 B | **351** | d3dx9_43 (V473 soy analizi) |
| IMGUIM | 1031 | 35 B | 262 | FULLUNPACK_v2 bayt-özdeş |

Kural: K dosya-başına özgü (4 örneğin K'ları farklı — test_03_k_dosya_basina_ozgu),
önyükleme zinciri her örnekte çalışır (Y167). knowledge/okv.yaml'a
`aile_envanteri_o79` bloğu işlendi; tests/test_okv.py::TestAileEnvanteriO79
kalıcı kanıt (bilinen-isim çapraz teyitleriyle).

## 5) İZLEME-6 + λ=3,0 (K9/K10 pakete girdi)

`vmp394/izleme.py` + `Project.py izleme`: kampanya ckpt'lerini okur
(s0/s1 · kapsam · λ=3,0×kapsam · P(0)=e^(−λ)); **hit gelirse hazır λ=3,0
komut bloğu basar — tek insan onayı bekler, otomatik restart YOK** (K10).
Bu sandbox'ta ckpt'ler work/v393/ altında değil → dürüst 0/1303 raporu;
monorepo kökünde gerçek değerleri okur.

## 6) METRİKLER (M1-M12 güncelleme)

| # | Metrik | V477 | V478 |
|---|--------|------|------|
| M1 | Yöntem kataloğu | 457/457 | 457/457 (korundu) |
| M10 | Test paketi | 134/134 | **146/146** (+12 OKV: sentetik + IMGUIM altın + Ö79 aile) |
| M12 | doc↔KB↔kod | bağlı | bağlı (+ okv.yaml) |
| — | Entegrasyon | betik-zinciri | **tek komut, bayt-özdeş kanıt** |
| — | Aile OKV kapsamı | 1/4 | **4/4** |

## 7) DÜRÜST KALANLAR (KALAN_ISLER.md özeti)

H4-2c çalıştırılabilirlik (.rdata meta-veri + .idata yeniden-yazım — isimler
elimizde) · K-kuyruğu %100 (konum 33+) · düz-e8 devirt (53 bayt/13 bölge) ·
MOB/SING/SING2 OKV bağlama ölçümü (Ö79 devamı) · SING2 .data string tablosu
(açık kalem) · universalAllver 10 dış örnek (kullanıcı girdisi) · MOB/SING
tam fonksiyon-devirt · İ6 kampanya restart + λ=3,0 · orijinal dosya (insan
oturumu). Paket-dışı arşiv dürüst listesi: KAYNAK_HARITASI.md §5.

## 8) TESLİMATLAR

- `download/TEK_PROJE/` (tek klasör — 185 dosya) + `download/TEK_PROJE.zip` (63 MB)
- `download/GELISIM_TARIHI.md` · `download/KALAN_ISLER.md` · `download/KAYNAK_HARITASI.md`
- Monorepo senkron: vmp394/ (asama_okv + izleme + cli + __init__) ·
  knowledge/okv.yaml · tests/test_okv.py · CHANGELOG v0.6.0 — **145+1s+6st yeşil**

**Sonraki öneri (sıra):** (1) H4-2c — .idata yeniden-yazımı: OKV isim
tablosu (262 girdi) → descriptor/hint-name kurulum → FULLUNPACK
çalıştırılabilirlik kabulü; (2) Ö79-ölçüm: Y459-Y466 koçan↔T bağlamasını
MOB/SING/SING2'de koş; (3) İ6 restart (izleme komutu durum raporlar).
