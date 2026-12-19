# KAYNAK HARİTASI — Hangi Yöntem, Formül, Sabit Nerede Yaşar?

**Kullanıcı sorusu:** *"Tüm yöntemleri matematik formüllerini sabitleri —
tüm yöntemler hangi py'de hangi proje klasöründe?"* Bu belge cevabın TAM
haritasıdır: TEK PROJE klasöründeki her dosya, taşıdığı Y-yöntem numaraları
ve kanıt referanslarıyla.

## 1) ÇALIŞAN ARAÇ — vmp394/ (17 modül)

| Modül | Görev | Taşıdığı yöntem/formüller | Kanıt |
|-------|-------|---------------------------|-------|
| `pe32.py` | PE32 ayrıştırıcı (bölüm/EP/RVA↔ham) | temel | — |
| `kb.py` | bilgi tabanı yükleme + doğrulama + maskeli desen arama | K3 (MD↔YAML↔kod bağlı) | test_kb |
| `cli.py` | tek-komut boru hattı (K5) + izleme/matris komutları | aşama bağımlılık grafı | K13 |
| `manifest.py` | kanıt-izli çıktı (K8) + EP düzeltme | her alan `kanit:` referansı | V468-Ö8 |
| `asama_tespit.py` | **L0** teşhis + parmak izi | S1-S5 imzaları: ≥3 bölüm vsz>0&rsz=0 · props tek konum · EP dev bölümde · ad ailesi · 32-bit DLL; skor≥4&S1→PACKED | V466-1, V467 7/7 |
| `asama_lzma.py` | **L1** PACKER_INFO + decode | Y16/Y22: props `5D 00 00 00 01` · tablo deseni `<props_RVA><00000005>` · girdi Src=RVA · sonlandırma ilk-geçersiz-src · FORMAT_RAW dict 1<<24 lc3 lp0 pb2 | V468-0b Ö2/Ö3 |
| `asama_bolum.py` | **L2** malzemeleştirme + PE inşası | Y32/Y33 + V468-0d: rsz=len(akış) · sıralı append · EP DOKUNULMAZ · yalnız 8 alan değişir · altın sha256 kabul | V468-0d |
| `asama_import.py` | **L2.5** import/IAT (çift-mod) | MOD A düzmetin tarama · **MOD B Y17: enc[i]=pt[i]^uint8(rotl32(key,i)+i)** · 4-dilim key (b0/b8/b16/b24) · zincir-filtre ≥3 ardışık | V468-0c, V334 |
| `asama_oep.py` | **L2** OEP adayları + 32/32 | DLL: `55 8B EC 83 ?? 0C 01 75` maskeli prolog · EXE: `e8 ?? e9 ?? cc cc` CRT kuyruk-zinciri · aile-bilinen + sha-anahtarlı bilinen-dosyalar (B6) | Ö9/Ö12/Ö13/Ö31 |
| `asama_surum.py` | **L0.5** profil parmak izi + sürüm matrisi | 11-alan parmak izi · MOB/SING/SING2/IMGUIM profilleri · motor değişmezleri | V471 (Ö27-Ö41) |
| `asama_tohum.py` | **L3** dispatch-site envanteri | Y158 (süpürme+yürüyüş kuralları) · Y161 (uzak-zincir, jcc yalnız işaretsiz) · Y167 (aile-devri) · kalibrasyon bantları MOB 2.970/SING 1.997 | V469 (Ö16-Ö20) |
| `x86mini.py` | sıfır-bağımlılık x86-32 çözücü | capstone-parite %99,3-99,5 · FPU geçerlilik tabloları | V469 |
| `asama_devirt.py` | **L4** koçan envanteri + IAT geri-yazım + referanssız devirt | vm_bolumu_bul (max-VA kuralı, Ö60) · koçan_envanteri + geri_yaz (bayt-özdeş 752128/752128) · referanssız_envanter (e8→VM) · vm_stub_anatomi (decoy-yama Ö56) · dinamik_isim_kayitlari (Ö57) · emulator_asamasi (Ö61-Ö63) | V473-V475 |
| `emulatu.py` | **L4** x86-32 emülatör + çoklu-yol izleme | tam bayrak semantiği · SIB · belirsizlik-izli ÇATAL arama · deterministik terminal | V475 (Ö61-Ö64) |
| **`asama_okv.py`** | **L2.5** OKV import kırığı + FULLUNPACK (YENİ v0.6.0) | **Y462** kayıt dizisi 12-bayt [dw1][dw2][T] · **Y463** konumsal-XOR isim şifresi · **Y464/Y465** K önyüklemesi (çapraz destek → çapa-oylaması → istatistiksel kuyruk + BERABERLİK ÇÖZÜCÜ) · **Y456** yapısal OEP ayırtıcı · **Y458** kopyasız kural · V473-3 koçan geri-yazımı · **Ö79** aile-geni envanter | V476/V477 + bu tur |
| `uretici.py` | **L5** karşı-üretim kapsülü | motor-vekili · çift-bağımsız malzemeleştirme (Ö21) · 5 ayar × 7 halka | V470 (Ö22-Ö26) |
| **`izleme.py`** | İzleme-6 + λ=3,0 protokolü (YENİ v0.6.0) | K9 (salt-okur) · K10 (yarı-oto: hit → hazır komut + tek onay) · Poisson λ=3,0×kapsam · P(0)=e^(−λ) | V455/V459 |

## 2) BİLGİ TABANI — knowledge/ (13 YAML, makine-okur)

| Dosya | İçerik |
|-------|--------|
| `imzalar.yaml` | S1-S5 eşikleri + ad aileleri (.retard*/.UzA*/.fyb*/.vmp*) |
| `imzalar_v2.yaml` | 4 profil parmak izi + motor değişmezleri + universalAllver slotları |
| `lzma.yaml` | props baytı, filtreler, PACKER_INFO yapısı |
| `bolumler.yaml` | malzemeleştirme kuralı + aile profilleri |
| `import.yaml` | çift-mod + Y17 formülü + bilinen-metin listesi |
| `oep.yaml` | prolog imzaları + aile-bilinen OEP'ler + EXE-CRT + bilinen-dosyalar (IMGUIM crt 0xb1dcd 32-bayt doğrulamasıyla) |
| `altin.yaml` | altın sha256 matrisi (7 ikili) + akış→bölüm eşlemesi |
| `tohum.yaml` | dispatch-site kalibrasyon bantları + tramplen kataloğu |
| `karsi_uretim.yaml` | kapsül 5 ayar kaydı + sha256'ler |
| `yontem_endeksi.yaml` | **457/457 Y-yöntem kataloğu** (aracta 14 · belge 14 · arşiv 429) — "kayıp yok" ilkesinin makine kanıtı |
| **`okv.yaml`** | Y462-Y466 parametreleri + IMGUIM ölçümleri (K_33 altın) + **Ö79 aile envanteri** |

## 3) İNSAN-OKUR BELGELER — doc/ (BL_01–BL_12)

BL_01 LZMA (5-adım reçete) · BL_02 Bölümler (RSZ=0 mimarisi) · BL_03
Import/IAT (Y17 + §5 .idata haritası + §6 OKV kırığı) · BL_04 OEP · BL_05
Tespit · BL_06 Devirt Tohum · BL_07 Mutasyon (Y13/Y14/Y73) · BL_08 ULTRA
(Y15/Y31/Y32) · BL_12 Kapalı Döngü. + kökte: DEV_PROJECT_GUIDE.md (strateji),
GOD_SSS_TIER_REHBERI.md (dört-a tanımı + M1-M12), GELISIM_TARIHI.md,
KALAN_ISLER.md, bu dosya.

## 4) ARŞİV — download/ (bu klasör içinde)

| Kaynak | İçerik |
|--------|--------|
| `Yontemler.md` | Y1–Y466 tam yöntem kataloğu (her formülün insan-okur tanımı) |
| `TotalGuided.md` | FAZ 0-11 kronolojik rehber (12 süreç dersi) |
| `KAPASITE_ENVANTERI.md` | 12 bileşen çözüm tablosu + B/C/D/E bölümleri |
| `GOD_SSS_TIER_REHBERI.md` | dört-a ölçütleri · katman merdiveni · MVP mesafesi |
| `Algo.md`, `Analiz_Raporu.md` | ADIM 0-9 + 17 satırlık sabit envanteri |
| `DURUM_RAPORLARI/` | **V372→V477 arası 100 durum raporu** — her keşfin birincil kanıtı |
| `vmp394_tespitci.py`, `vmp394_aile.yar` | bağımsız tespitçi prototipi + YARA kuralı |

## V479 EKİ — AŞAMA İDATA

| Yöntem | Nerede yaşar | Not |
|--------|--------------|-----|
| Y467 K-kuyruk sözlük-düzeltmesi | vmp394/asama_idata.py | K[33+] bilinen-düzmetin oylaması |
| Y468 IAT yuva keşfi çift-yolu | vmp394/asama_idata.py | text-tarama + idata-yürüyüş |
| Y469 grup-dizi eşlemesi | vmp394/asama_idata.py | ASCII-betik dizi düzeni |
| Y470 boşluk-yerleştirme | vmp394/asama_idata.py | şifresiz yuva = kayıtsız API |
| Y471 TLS yeniden-inşası | vmp394/asama_idata.py | VMP dizisinden boyut+Index |
| Y472 LoadConfig çerez düzeltmesi | vmp394/asama_idata.py | 0xBB40E64E deseni |
| Y473 alan-bütünlüğü koruması | vmp394/asama_idata.py | plan-öncesi hesap |
| FULLUNPACK_v3 üretimi | Project.py --stage idata | 168/168 %100 kabul |

## 5) ARŞİV — MONOREPO (bu klasör DIŞINDA kalanlar, dürüst liste)

| Bileşen | Monorepo yolu | Neden TEK PROJE'de değil |
|---------|---------------|--------------------------|
| v373_diff.py (Unicorn harness) | scripts/ | Unicorn bağımlı — laboratuvar aracı (K11 stdlib-saf şartı) |
| v380_motor.py (iz üretim motoru) | scripts/ | aynı; SEMANTİĞİ emulatu.py'da yaşar (14 düzeltme) |
| v4XX_* betikleri (~300 dosya) | scripts/ | idempotent arşiv; YAŞAYAN yöntemleri pakete taşındı (asama_okv = v476_4+v477_13+v477_14) |
| SING kampanya tarayıcısı (v418_2c) | scripts/ | numpy bağımlı; izleme.py raporlar, kendisi koşmaz (K9) |
| runtime izleri (5-95M satır, 402 MB) | work/v393/ | K1: taşınmaz; sha-parmak izleri raporlarda |
| v462 L2 sözlük, v465 VM durum makinesi çıktıları | work/v393/ + out/ | analiz çıktıları (JSON) — raporlarda referanslı |

**Kural (İlke 1 — Kayıp yok):** her formül, kanıt ve yöntem ya `doc/`
(insan-okur), ya `knowledge/` (makine-okur), ya `vmp394/` (çalışan kod),
ya `download/` (arşiv) içinde yaşar. Bu haritanın kendisi test_kb +
test_yontem (457/457) ile makine-denetlenebilir tutarlıdır.
