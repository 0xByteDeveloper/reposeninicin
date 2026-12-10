# BL_12 — Kapalı Döngü: Karşı-Üretim Kapsülü (V470)

**Bileşen:** 12/12 — kapalı döngü (Y24 üretim-idempotensi · Y25 üret→tespit→aç→karşılaştır)
**Araç durumu:** fikstür üreticisi + regresyon havuzu **araçta (V470)** — `vmp394/uretici.py`
**KB:** `knowledge/karsi_uretim.yaml` · **Test:** `tests/test_karsi_uretim.py` (16 test)
**Kanıt zinciri:** Y24, Y25, Y28-Y29 · V470 kabul turu (5/5 ayar TAM + CLI TAM)

---

## 1. AMAÇ — NEDEN KARŞI-ÜRETİM?

Altın testler (BL_01-05) İKİ gerçek dosyayı (MOB+SING) sabit tutar: geçmişe
dönük en güçlü regresyondur ama **genelleme kanıtı vermez** — yeni bir aile
dosyası ilk kez geldiğinde aracın davranışı belirsiz kalır. Kampanya (İzleme-6)
yeni dosya TEMİNİ için ayrı aksındadır ve saatler-günler alır.

Karşı-üretim kapsülü bu boşluğu kapatır: **packer motoru yerine, motordan
çıkan PAKETLEME BİÇİMİNİ birebir üreten bir vekil** konur. Vekilin her ayarı
(bölüm içerikleri, Y17 anahtarı, OEP, malzemeleştirme sonucu) ÜRETİCİDE
BİLİNİR; dolayısıyla araç çıktısı bilinen-gerçekle kanıtlanabilir karşılaştırılır:

```
üret (bilinen ayar) → tespit → unpack → karşılaştır (özgün içerik + bağımsız altın)
```

Bu döngünün iki yönü de test edilir: packed dosya → `PACKED 5/5`; açılmış
altın kopya → `ACILMIS` (tespit mantığının iç tutarlılığı).

**Motor-vekil yaklaşımının dürüst sınırı:** vekil, paketleme KATMANINI
(L0-L2 + L3 girdi biçimi) üretir; VM bayt-kodu/mutasyon çeşitliliğini ÜRETEMEZ.
Motor-unutmazlık (gerçek motor varyasyonları) sürüm matrisine (V471/D aşaması)
ve kampanya dosyalarına emanettir. Kapsülün gücü, biçim-uzayı varyasyonlarını
ucuz ve sınırsız üretebilmesidir.

## 2. ÇİFT BAĞIMSIZ UYGULAMA İLKESİ (tek-gerçek denetimi)

Malzemeleştirme kuralı (V468-0d, BL_02) İKİ KEZ kodlanmıştır:

| Uygulama | Nereden yazıldı | Rol |
|---|---|---|
| `vmp394/asama_bolum.py` | V468-0d canlı ölçüm turu | aracın üretim tarafı |
| `vmp394/uretici._altin_kur` | `bolumler.yaml`'daki BELGELENEN kural (koda bakılmadan) | üreticinin beklenen-sonuç tarafı |

İkisinin çıktısı **bayt-özdeş çıkmak ZORUNDADIR** (sha256 eşitliği). V470 kabul
turunda 5/5 ayarda eşitlik kanıtlandı — kural iki bağımsız okumada da aynı
sonucu veriyor. Bu, "tek gerçeğin üç yüzü" ilkesinin (K3) en katı biçimidir:
doc/ (kural metni) ↔ knowledge/ (makine kaydı) ↔ iki ayrı kod.

## 3. ÜRETİLEN BİÇİM (vekilin aile-sadakati)

VM bölümü ham verisi (sırayla):

```
[0x00..0x7F] VM-stub benzeri çöp (EP = vm_va+0x80 buraya düşer — S3)
[Mod B'de ] Y17 şifreli import tablosunun HAM kopyası   (V333 düzeni: gerçek
            3.9.4-ALL dosyasında key @ham 0x11BD4C2 idi — tablo ham bölgede durur)
[...dolgu ] props konumuna kadar çöp
[props    ] 5D 00 00 00 01   (dosyada TEK geçiş — üretici kanıtlar)
[akışlar  ] LZMA FORMAT_RAW (dict 1<<24, lc3 lp0 pb2, end-marker'lı) art arda
[PACKER_INFO] girdi[0]={props_RVA,5} + girdi[i]={akış_src_RVA, hedef_RVA} (tablo
            sırasıyla) + SONLANDIRICI {src=RVA-uzayına eşlenmeyen değer} + şifreli
            bölge benzeri 16 B artık (Ö3 sonlandırma kuralının birebir taklidi)
```

Bölüm düzeni aile profili sırasını izler (bolumler.yaml): MOB
`.text .rdata .data .retard0 [.retard9] .retard1 .reloc [.rsrc]` · SING
`.text .rdata .data .UzA0 .UzA1(IAT) .UzA2 .reloc .rsrc`. Özgün .text içeriğine
DllMain prologu (Ö9 maskesi) yerleştirilir; aile-bilinen OEP'lerde KB'deki
ölçülmüş 32 bayt birebir kullanılır (32/32 doğrulamasının aile yolu).

**Determinizm:** tüm rastgelelik `hashlib-sha256(tohum)`'lu `random.Random` ile
sabit; LZMA FORMAT_RAW çıktısı girdi+filtre belirleyicisi → aynı ayar her
ortamda aynı baytları üretir. KB'deki sha256'ler yeniden-üretimle çapraz
denetlenir (test 15) → üretici↔KB drift'i imkânsız.

## 4. AYAR KATALOĞU (5 ayar — rehber §6 Aşama C kabulü)

| Ayar | Profil | Sınanan yol | Öne çıkan |
|---|---|---|---|
| `A_mob_temel` | MOB | tam temel hat | OEP 0x9EB0 aile-bilinen + KB 32/32 → **DOĞRULANDI** yolu; `--oep-duzurt` kabulü (EP yazımı) |
| `B_sing_iat` | SING | .UzA1 IAT işaretçi tablosu | 24 dword'un tamamı malzemeleşmiş uzayda geçerli RVA → `gecerli_rva_dword=24`; tespit `iat_ipucu=.UzA1`; OEP 0x5F070 + 32/32 |
| `C_y17_sifreli` | MOB | **Mod B** (düzmetin yok) | 14 KB-bilinen metin + dolgu, key=0x7114E936; saldırı key'i geri kazandı, ilk bulgu `ham_dosya` kaynaklı (V333 düzeni) |
| `D_hizasiz_coklu_aday` | MOB | hizasız akış + çoklu OEP | .data 0x1234 B → rsz 0x1400 + 0xCC sıfır-dolgu; adaylar {0x24680 gerçek, 0xCF901 yem} → insan-onayı; `--oep-duzurt` REDDİ (yanlış-EP koruması) |
| `E_akissiz_tuzak` | MOB | akışsız rsz=0 bölüm + yerleşim varyasyonu | 5 sanal bölümden `.retard9` PACKER_INFO'da karşılıksız → **dokunulmaz** (çıktıda rsz=0 kaldı); props@0x800; .rsrc yok |

Her ayar kabul zinciri: **7 halka** — tespit 5/5 · LZMA akışları altınla bayt-bayt ·
unpack ↔ bağımsız altın sha256 · import doğrulama · OEP aday listesi gerçekle eşit ·
tohum koşusu hatasız · altın kopya ACILMIS. Sonuç: **5/5 TAM + tek-komut CLI rc=0**
(10 sn; tohum dahil).

## 5. V470 BULGULARI — KAPSÜLÜN İLK KOŞUŞTA YAKALADIKLARI

Kapsülün değerinin en doğrudan kanıtı: 66 eski testin (27+39) yeşilken
gizlenebildiği İKİ gerçek hata ilk koşuşta ortaya çıktı.

1. **Mod B ölü-yol hatası (asama_import):** `_y17_fallback` KB'den
   `import.bilinen_metin_listesi` okuyordu; doğru yol
   `import.mod_b_sifreli_y17.bilinen_metin_listesi`. V468 testleri bu yolu
   hiç uçtan uca koşmamıştı (Mod A her zaman doluydu) → Ayar C ilk koşuşta
   KeyError ile yakaladı. **Ders: hiç koşmayan yol = kanıtlanmamış yol.**
2. **x86mini tampon-ucu hatası:** işlenenleri bölüm sonunu AŞAN talimat
   (ör. son baytta jcc disp8'i) anlamsal eşlemede `buf[j-1]` ile IndexError
   üretirdi. V469'un 4,1 M talimatlık gerçek-bölüm süpürmeleri bu uç-duruma
   rastlamamıştı → Ayar E yakaladı. **Düzeltme:** `j > n → 1-bayt skipdata`
   (geçersiz-talimat kuralıyla uyumlu); süpürme artık her bölüm boyunda güvenli.
3. **İsim-yapışması dersi (üretici tarafı):** düzmetin isim bloğunun ÖNDESİNDE
   rastgele bayt varsa regex uzar (`ud3d9.dll` yanılsaması) — üretici artık
   öncü NUL yazar. Gerçek dosyalarda NUL-sonlu kayıt düzeni bu sorunu doğal
   çözer; ders test disiplinine işlendi (test 06 kesin eşitlik denetler).
4. **V333 ham-kopya düzeni performans açısından da doğru:** şifreli import
   tablosunun ham kopyası düşük ofsette durursa 4-dilim saldırısı anında
   durur (erken-bulgu kesmesi); yalnız akış-içi tablo, tam-ofset taramasını
   büyük tamponlarda yavaşlatır. Ayar C her iki kopyayı da üretir.
5. **Bağımsız-parite kanıtı:** V468-0d kuralı iki bağımsız kodlamada 5/5
   ayarda bayt-özdeş — kural metni belirsiz değil (Ö21).

## 6. REGRESYON HAVUZU VE ENTTEGRASYON

- **Havuz:** `work/karsi_uretim/{ayar}_packed.dll + {ayar}_altin.dll` (10 dosya,
  ~13 MB) — yeniden üretilebilir olduğu için git'e konmaz; parmak izleri KB'de.
- **KB:** `karsi_uretim.yaml` — ayar başına sha256/boyut/OEP/import modu/kabul
  durumu; `test_karsi_uretim.py::test_15` yeniden-üretimle çapraz denetler.
- **Testler (16):** tespit 5/5 · akış↔altın birebirliği · unpack sha256 ·
  akışsız dokunulmazlık · hizasız yuvarlama · Mod A isimleri · Mod B key geri
  kazanımı · IAT dword sayısı · OEP aday/bilinen yolları · `--oep-duzurt` kabul
  VE red · tohum koşusu · altın ACILMIS · CLI duman · KB çaprazı · havuz kararlılığı.
- **Toplam paket:** 55/55 yeşil (V468: 27 · V469: 12 · V470: 16).

## 7. SINIRLAR VE BAĞLANTILAR

- Kapsül paketleme katmanını (L0-L2 + L3 girdisi) üretir; VM bayt-kodu
  çeşitliliği üretilemez → tohum aşaması için "hatasız koşu" kanıtı yeterli
  (site SAYISI sentetik dosyada anlamsızdır; aile referansları gerçek dosyalara aittir).
- Yeni sürüm varyantları (3.5.1-3.9.4 imza dayanıklılığı) → **D aşaması (V471)**.
- Mutation/ULTRA yöntem kataloğunun araç-laştırılabilir özetleri → **E aşaması (V472)**.
- Üreticiyi yeni ayarlarla genişletmek tek satırlık katalog işlemdir
  (`AYARLAR` sözlüğü) — her yeni ayar otomatik olarak 7 halkalı kabul ve 16
  testin çoğuna girer.

---
*Kaynak: V470 kabul turu (work/v393/v470_karsi_uretim_sonuc.json) ·
üretilen havuz work/karsi_uretim/ · rehber §6 Aşama C.*
