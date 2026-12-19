# TEK PROJE — vmp394 (VMProtect 3.9.4 Çözücü) · Tek Klasör, Tek Komut

**Bu klasör, 470+ sürümlük (V372→V479) ters-mühendislik bilgisinin TAMAMIdır.**

> v0.7.0 (V479): **AŞAMA İDATA** — FULLUNPACK_v3: .idata + TLS + çerez
> yeniden-inşası, 163/168 referanssız isim · **168/168 %100 kabul**.
> Metrik durumu: [METRIK_DENETIMI_V479.md](METRIK_DENETIMI_V479.md)
Project.py'ye bastığınız anda her şey çalışır — hiçbir `vXXX` klasöründen betik
çalıştırmanız gerekmez. Visual Studio çözümü gibi: kaynak + bilgi tabanı +
testler + altın ikililer + arşiv tek çatı altında.

```
python3 Project.py unpack <paketli-dosya>     # dosya → teşhis → aç (TÜM aşamalar)
```

## Hızlı Başlangıç

```bash
# 1) Teşhis + parmak izi (saniyeler)
python3 Project.py unpack dosya.vmp.exe --stage tespit

# 2) Tam statik unpack — altın-düzen malzemeleştirme (dakikalar)
python3 Project.py unpack dosya.vmp.exe --stage bolum

# 3) HER ŞEY: tespit→LZMA→sürüm→bölüm→import→OEP→tohum→devirt→OKV
python3 Project.py unpack dosya.vmp.exe

# 4) OKV import kırığı + FULLUNPACK (V476/V477 zinciri — pakete entegre)
python3 Project.py unpack dosya.vmp.exe --stage okv

# 5) Özgün dosya ELİNİZDEYSE (yalnız ölçüm/geri-yazım — Y458 kopyasız kural):
#    koçan geri-yazımı → FULLUNPACK_v2 (.text farkı %0,007'ye düşer)
python3 Project.py unpack dosya.vmp.exe --stage okv --referans dosya.exe

# 6) AŞAMA İDATA (V479 · H4-2c): .idata+TLS+çerez yeniden-inşası
#    → FULLUNPACK_v3 — PE yükleyicisinde açılabilir yapı (168/168 %100)
python3 Project.py unpack dosya.vmp.exe --stage idata --referans dosya.exe

# 6) Sürüm matrisi (bilinen 5 örnek)
python3 Project.py matris

# 7) İzleme-6: kampanya durumu + Poisson λ + hit gelirse λ=3,0 protokolü
python3 Project.py izleme

# 8) TÜM test paketi (154 test — altın sha256 dahil)
python3 Project.py test
```

Tüm çıktılar `out/<girdi-sha256>/` kum havuzına yazılır; **girdi dosyasına
tek bayt dokunulmaz** (K6 salt-okur). Sıfır dış bağımlılık (K11): yalnız
Python 3 stdlib.

## Klasör Yapısı

| Yol | İçerik |
|-----|--------|
| `Project.py` | **Tek giriş noktası** (unpack / matris / izleme / test) |
| `vmp394/` | Çalışan araç — 17 modül: tespit, LZMA, bölüm, import, OEP, sürüm, tohum, devirt, **OKV (yeni)**, emülatör, x86mini, karşı-üretim, **izleme (yeni)**, kb, pe32, manifest, cli |
| `knowledge/` | Makine-okur bilgi tabanı (12 YAML) — formüller, sabitler, ölçümler, kanıt referansları |
| `doc/` | İnsan-okur bileşen belgeleri BL_01–BL_12 (LZMA reçetesi, bölüm mimarisi, import, OEP, tespit, devirt tohum, mutasyon, ULTRA, kapalı döngü…) |
| `tests/` | 154 test: altın sha256 bayt-özdeşlik, tespit 7/7, fikstür roundtrip, KB çapraz-tutarlılık, tohum, karşı-üretim 5×7, sürüm matrisi, devirt, emülatör, yöntem endeksi 457/457, **OKV sentetik+altın+aile** |
| `work/` | Altın ikililer (test girdileri — ASLA değiştirilmez): MOB, SING, SING2, IMGUIM çifti |
| `download/` | Yöntem kataloğu (Yontemler.md Y1–Y466), TotalGuided.md, KAPASITE_ENVANTERI.md, GOD_SSS_TIER_REHBERI.md, **DURUM_RAPORLARI/ (V372→V477 arşivi)** |
| `GELISIM_TARIHI.md` | 470+ sürümün yolculuğu: engeller, keşfedilen algoritmalar, matematik |
| `KALAN_ISLER.md` | Dürüst kalan-envanter (H4-2c, K-kuyruğu, düz-e8, SING2 strings…) |
| `KAYNAK_HARITASI.md` | **Hangi yöntem/formül hangi dosyada** — eksiksiz harita |
| `DEV_PROJECT_GUIDE.md` | Ana strateji rehberi (15 kilitli mimari karar · katman matrisi) |

## Aşama Zinciri (L0→L5)

```
L0   TESPİ     yapısal imza S1-S5 + skor          → saniyeler
L0.5 PROFİL    MOB / SING / SING2 / IMGUIM parmak izi
L1   LZMA      FORMAT_RAW 5-adım reçete (Y16/Y22)  → dakikalar
L2   BÖLÜM     malzemeleştirme + PE yeniden-inşa (altın sha256 kanıtlı)
L2.5 İMPORT    düzmetin mod + Y17 şifre kırma + OKV referanssız kırık (Y459-Y466)
L3   TOHUM     dispatch-site envanteri (Y158/Y161)
L4   DEVİRT    koçan geri-yazımı (referanslı bayt-özdeş) + emülatör + referanssız 5,5/6 halka
L5   KAPSÜL    karşı-üretim: 5 ayar × 7 kabul testi (kapalı döngü)
```

## Kanıt İlkesi

Her çıktı `out/<sha256>/` kum havuzuna; her bilgi tabanı alanı `kanit:`
referansı taşır (Y-no + V-rapor + ham ofset). "Çözüldü" her cümle TANIMLI
KAPSAMLA okunur — GOD_SSS_TIER_REHBERI.md §7 güvenilirlik beyanı.

## Bu Klasörün Kanıtı (v0.6.0 entegrasyon turu)

- `Project.py unpack ImguimDemo.vmp.exe --stage okv --referans ImguimDemo.exe`
  → **FULLUNPACK_v2.exe sha256 = 5fcef2e2…dae7a** — V477 betik zincirinin
  üretimiyle BAYT-ÖZDEŞ (tek komutla).
- OKV aşaması 4/4 aile örneğinde referanssız çalışır (Ö79): MOB 298 ·
  SING 308 · SING2 351 · IMGUIM 262 dll!api girdisi.
- `python3 Project.py test` → 154 test yeşil (altın sha256 × 2, OKV altın,
  aile envanteri, sentetik fikstürler).
