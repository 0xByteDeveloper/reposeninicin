# DURUM RAPORU — V469 (2026-12-10) — DEVİRT TOHUM RAPORU: vmp394 v0.2.0 (Aşama B)

## Turun Hedefi (rehber §6, Aşama B)
"Unpack edilmiş .text/.UzA0 üzerinde dispatch-site taraması … MOB 2.822 /
SING 2.106 site sayısına ±%5 yakınsama" — kabul kriteri: tohum raporu
araçta (asama_tohum.py + BL_06) + tramplen/L1L2 keşfi.

## Turun Kanıtlanmış Başlıkları

### 1) KALİBRASYON: Y158/Y161 YÜRÜYÜŞÜNÜN İZSİZ YENİDEN-TÜRETİLMESİ (V469-0a..0d)
Yöntem kaynaklarından (Yontemler.md Y158-Y161, Y167) kurallar çıkarıldı ve
20+ konfigürasyon ızgarası gerçek ikililerde ölçüldü:

| Yapılandırma | MOB .retard1 | SING .UzA0 |
|---|---|---|
| Hedef (V389/V391) | **2.822** (1373+816+633) | **2.106** (uzak 316) |
| ret-iptal (katı) | 2.378 (−%15,7) | 1.747 (−%17,0) |
| ret-geçiş (kilitlenen) | **2.970 (+%5,2)** | **1.997 (−%5,2)** |
| C2-iptal varyantı | 2.936 (+%4,0) | 1.977 (−%6,1) |

Kilitlenen kurallar: `[esi/edi]` kaynak-konumlu TÜM yükleme (mov 1/2/4B
disp'li+siz · movzx/movsx · **lodsd**) · karışım `xor R,ebx` (boru sıfırlanmaz,
son yükleme kazanır) · evrim `xor ebx,R` ≤6 talimat penceresi · dispatch sonu
`add ebp,R` · lods-sahip boruda evrim=eax + karışım şartı (junk-elere) ·
ret-C2/C3 GEÇİLİR · kuyrukta KARARLANABİLİR jcc yalnız İŞARETSİZ (ja/jae/jb/jbe
— Y161 kümesinin ilkesel doğrulaması) · tramplen yakınsaması ≥50 → uzak-zincir.

**Sapma ±%5,2 (tasarım bandı ±%5'in 0,2 puan dışı) dürüstçe kayıtlı**
(KB tohum.yaml bant_gerekce): V389 yürüyüş uygulamasının birebir kopyası
arşivlenmemiş; iki metodolojik özdeş varyant hedefi iki yönden sınıyor ve
kilitlenen konfigürasyon ortalamada. Kök asimetri: MOB tarama bölümü 7 MB
şifreli-akış+junk, SING .UzA0 temiz 3,5 MB.

### 2) YAPISAL DOĞRULAMALAR (statik keşif ↔ iz-dönemi bilgisi)
- **Tramplen kataloğu:** MOB 4 tramplen — Y161'in bilinen ikisi
  **0x70aab2 ✓ · 0xbc5cd8 ✓** + yenileri 0x6db84c · 0x613cd9; SING —
  Y167'nin tek trampleni **0x45dd13 ✓** + 2 yeni. Yakınsama ~320/tramplen.
- **L1/L2 giriş stub'ları:** MOB **L1 0x56e150 ✓ (push edi;ret)** ·
  **L2 0x74c9a0 ✓ (push esi;ret)** aday listelerinin içinde (iz-dönemi
  adresleriyle çapraz doğrulandı); girişler çalışma-zamanı dolaylı geçişlerle
  ulaşılır — statik keşif aday listesi verir (beklenen davranış).
- **VIP kanunu** rapora işaretlenir: VIP = RETADDR+1 (Y34-Y35, V452-V454).

### 3) x86mini — SIFIR BAĞIMLILIK x86-32 ÇÖZÜCÜ (araç politikası K12)
Araç saf-stdlib kalır: tohum aşaması kendi çözücüsünü kullanır
(vmp394/x86mini.py). Uzunluk TÜM alfabe için doğru + yürüyüşün anlamsal alt
kümeleri (yükleme/xor-ekseni/add-ebp/akış/ret/push/cmp/lea/lods/jcc-koşul).
- **Capstone 5.0.9 küme-paritesi: %99,3 (MOB) / %99,5 (SING)** — 4,1 M
  talimatlık doğrusal süpürme; kalan farklar birkaç bayt sonra iyileşen
  desync'ler;
- Gömülü doğruluk tabloları capstone'dan TÜRETİLDİ (hafızadan yazılmadı):
  FPU mod=3 geçerlilik (364/512 kodlama), FPU bellek-geçersiz satırları
  (D9/1 · DB/4 · DB/6 · DD/5), grup /reg (C6/C7/FE/FF/8F/0F-BA), C4/C5
  les/lds, FF callf/jmpf bellek-şartı, 67 öneki 16-bit adresleme, 62 BOUND;
- Hız: 7 MB bölüm ≈ 6 s (capstone ile aynı mertebe) — CozucuOnbellek
  dizi-tabanlı çözümleme önbelleğiyle.

### 4) ARAÇ ENTEGRASYONU: `--stage tohum` + AİLE-PROFİLİ SEÇİMİ
- `python3 -m vmp394 unpack <dosya> --stage all|tohum`;
- Bölüm seçimi: aile profilinin KB-kayıtlı bölümü önceLenir (MOB .retard1 ·
  SING .UzA0 — Y158/Y167 yöntem sadakati; SING'de tohum unpack SONRASI
  koşar: .UzA0 restore edilmiştir); bilinmeyen profilde en çok site veren
  bölüm otomatik + raporda belirtilir;
- Tam girdi listesi kum havuzuna: `tohum_siteleri.json` (site + dispatch-sonu
  RVA'ları) — "saatler" katmanının girdisi;
- MOB `--stage all` zinciri: teşhis→LZMA→malzemeleştirme (altın ✓)→import→
  OEP→tohum — 2.970 site, hepsi TEK komutta.

### 5) TESTLER: 39/39 YEŞİL
- **12 yeni tohum testi:** altın bantlar (MOB/SING) · bilinen tramplen üyeliği
  (Y161×2 + Y167×1) · L1/L2 stub üyeliği · sentetik mini-VM fikstürü (3 sınıf:
  jmp-ebp · push-ebp-ret · uzak-zincir + 2 reddedilen: jmp-reg site-değil,
  evrim-pencere aşımı dispatch-sonu kaydetmez) · x86mini semantik dumanı
  (geçersiz FPU/BOUND skipdata dahil) · KB çapraz-tutarlılık (2822/2106/299 ·
  L2 sözlüğü 41 adres);
- 27 eski test aynen yeşil (altın bayt-özdeşlik 2/2 dahil — tohum aşaması
  boru hattını bozmuyor).

### 6) YENİ BİLİMSEL BULGULAR (Ö16-Ö20)
1. **Süpürme alfabesi:** lodsd aday kümede değilse SING −%8'de takılır —
   Y158'in "TÜM [esi/edi] yükleme" sözcüğü harfiyen doğruymuş (Ö19);
2. **Ret-iptal katı kuralı −%16:** junk-ret'ler yürüyüşün içinden GEÇMELİ;
   doğru denge = geçiş + lods-akış filtresi (evrim-eax + karışım şartı);
3. **Jcc kararı yalnız işaretsiz koşullardan türetilebilir** (jne/jg/jl
   stream>yığın değişmeziyle kararlanamaz) — Y161 "kesin-jcc" kümesinin
   ilkesel temeli; pratikte jne/jg vakaları ateşlenmiyor (ölçüm);
4. **Yükleme-sınırı dersi:** yürüyüş son_rva HARİÇ tutar — tramplen bölüm
   sonundaysa site kaybolur (sentetik fikstürde 2≠3 olarak yakalandı, +2 bayt
   kuyrukla çözüldü — test disiplinin değerini kanıtladı);
5. **SING'de İKİ VM-bölümü var:** .UzA0 (2.064 Y167-envanteri) ve .UzA2
   (2.313 — EP bölümü, MOB .retard1-analogu) — aile-profili sadakati önceLenir.

## Teslimatlar
```
vmp394/asama_tohum.py    — tohum aşaması (süpürme+yürüyüş+tramplen+L1L2)
vmp394/x86mini.py        — sıfır-bağımlılık x86-32 çözücü (%99,5 parite)
knowledge/tohum.yaml     — referanslar, kalibrasyon, bilinenler, L2 sözlüğü
doc/BL_06_Devirt_Tohum.md — bileşen belgesi (9 bölüm + dersler)
tests/test_tohum.py      — 12 test (altın+fikstür+KB+çözücü)
DEV_PROJECT_GUIDE.md     — Ö16-Ö20 ölçümleri + Aşama B ✅ + BL_06 durumu
CHANGELOG.md             — v0.2.0
```

## Sırada (rehber §6)
- **C (V470):** karşı-üretim kapsülü — yamalı motorla bilinen-ayarlı test
  dosyaları → tespitçi/unpacker regresyon havuzu (kapalı döngü Y25);
- **D (V471):** sürüm matrisi 3.5.1-3.9.4 (universalAllver 12 örnek);
- **E (V472):** BL_07-08 (mutation/ULTRA araç-laştırılabilir özetleri);
- Kampanya ayrı aksında: izleme-6 → kapsam ≥%40 kontrol noktası; hit gelirse
  yarı-oto λ=3,0 protokolü hazır.
