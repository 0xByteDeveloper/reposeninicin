# DURUM RAPORU — V487 (2026-12-13) · AKILLI TERSİNE ÇEVİRİCİ v0.9.0 + SÜREÇ YAŞATMA + İMZA BAHÇESİ

**Tur emirleri:** (1) "İş-1 sayesinde akıllı tersine çevirici projeyi kaynak
kodlarıyla güncelledin mi?"; (2) "Singularity'nin binary'sini değiştiriyor
musun, tekrar unpack ediyor musun?"; (3) "Metin2 olmayacak — DLL'e ait d3dx
sürümünde panel olacak"; (4) "Sürecin yaşamasını engelleyenleri kontrol
altına al."

---

## 0) ÖZET TABLO

| İş | Durum |
|---|---|
| İş-1 → akıllı tersine çevirici | **GÜNCELLENDİ (v0.9.0)** — string_sifre.py mono-F ile yeniden yazıldı; V481'in çürütülmüş S⊕CYCLE modeli koddan silindi; 17 yeni test yeşil; CLI uçtan uca |
| Binary bütünlüğü | **HİÇ DEĞİŞTİRİLMEDİ, YENİDEN UNPACK EDİLMEDİ** — 4 hash grubu kanıtı (aşağıda) |
| D3D sürümü | **KESİN: Singularity = d3dx9_43/D3D9** (import: D3DXVec4Transform) — panel zaten D3D9 gerçek cihaz; Mobware = D3D11 (karışıklık kaynağı buydu) |
| Süreç yaşatma | **KANITLANDI (V487a: 15+ dk canlı, 42.000+ kare)** — ölüm zinciri tam teşhis edildi; kalkan V487 sertleştirmesi işledi; menü inşası hâlâ tetiklenemedi (dürüst kalan) |

---

## 1) İŞ-1 → AKILLI TERSİNE ÇEVİRİCİ v0.9.0 (kullanıcı sorusu 1)

**Cevap: evet, bu turda güncellendi** — önceki durum dürüstçe söylenirse
EKSİKTİ: `vmp394/string_sifre.py` hâlâ V481'in **çürütülmüş** `S ⊕ CYCLE`
modelini taşıyordu. Yapılanlar:

- **string_sifre.py YENİDEN YAZILDI**: model `havuz[i] = F(düzmetin[i])`
  (mono-F, konumdan bağımsız); F_KANITLI 18 çift (Tohum-A 'Name: %s' +
  'DriveName' + 'generic' çapraz-doğrulama + '3.11.3'); sablon_kalibi /
  sablon_esle (birebir eşleşme) / F_ogren (tüm konumlarda tutarlı +
  çelişkisiz aday kabulü — V486 dürüstlük kuralı koda gömüldü).
- **V481 kalıntıları silindi**: S-kutusu, CYCLE, faz türetimi, coz_l2 —
  hepsi geçersizdi (faz-kirliliği; 'ltE/ob/ET' okumaları dahil).
- **İki dürüst düzeltme**:
  1. V486 raporundaki "26-bayt sabit periyot" iddiası **doğrulanamadı** —
     tekrar satırlar GERÇEK (460 grup; 'DriveName: %s' tarzı) ama aralıklar
     değişken (baskın 64 ve 172-182). `satir_tekrar_analiz` ölçümü eklendi.
  2. HWID alan-tablosu adresi düzeltildi: **0x10171934** (MachineGUID/
     DriveSerial/MACAddress/ProcessorID/DriveName/PCName + '...: %s'
     şablonları, hwid_data.json) — V486'daki 0xaa3940 yanlıştı.
- **Testler**: test_string_sifre.py 17 testle yeniden yazıldı → **17/17**;
  surum+kb+fikstur birlikte **55/55 yeşil**. CLI `--stage strings` uçtan
  uca: 112 sayfa · Tohum-A 18 konum · 460 tekrar grubu · kullanıcı 15
  (V486 MD ile birebir aynı dürüst çözümler).
- CHANGELOG v0.9.0 girdisi + KALAN_ISLER.md İş-1 bölümü güncellendi.

## 2) BİNARY BÜTÜNLÜĞÜ (kullanıcı sorusu 2)

**Cevap: Hayır — binary hiç değiştirilmiyor, yeniden unpack da edilmiyor.**

| dosya | sha256 (ilk 16) | mtime |
|---|---|---|
| work/binaries/Singularity.vmp.dll | ec54b642cbf5d166 | 2026-12-10 10:01 |
| download/Singularity.vmp.UNPACKED.dll | 035cde723e0b12f7 | 2026-12-10 12:00 |
| TEK_PROJE/download/Singularity.vmp.UNPACKED.dll | 035cde723e0b12f7 (özdeş) | — |
| work/binaries/Singularity_final.UNPACKED.dll | a5f7a7bf8e3cfc74 | 2026-12-09 18:50 |

- Tüm analiz betikleri binary'yi **salt-okunur** açar (rb); çıktılar ayrı
  dosyalara yazılır. Hiçbir kopyanın mtime'u bu oturuma ait değil.
- **Yeniden unpack YOK**: UNPACKED.dll'ler V47x oturumlarının statik
  artefaktları; o zamandan beri dokunulmadı (hash kanıtı).
- Çalışma-zamanı deneyleri **orijinal paketli** Singularity.vmp.dll'i
  enjekte eder; zincir her turda `certutil SHA256` ile doğrular (bat içinde).
- Kalkan yamaları **yalnız süreç belleğinde** (VEH + kanca), dosyada tek
  bayt değişmez. (V-Rapor kuralı: stealth=acik — VMP bozulmaz.)

## 3) D3D SÜRÜMÜ — PANEL (kullanıcı sorusu 3)

`scripts/v482_0_d3dx.json` (import analizi): **Singularity → d3dx9_43.dll!
D3DXVec4Transform** (D3D9 yardımcı kütüphanesi; Metin2 = D3D9 oyunu).
Mobware → d3d11+d3dx11_43+D3DCOMPILER_43 (D3D11). Yani "DLL'e ait d3dx
sürümünde panel" = **D3D9 gerçek cihaz + EndScene döngüsü** — d3dx_host
zaten tam bu (host_*.log: 42-50 fps EndScene, D3DXVec4Transform kimlik
testi DOĞRU). D3D11/sürücü yükseltmesi yalnız Mobware için gerekliydi.

## 4) SÜREÇ YAŞATMA (kullanıcı sorusu 4) — 6 ZİNCİR (V487a..f)

### 4a) Ölüm zincirinin TAM teşhisi (kal8/9/10 retrospektifi dahil)
**Windows Event1000** (wevtutil) tüm geçmiş çökmeleri tek tabloda topladı:
kal8/kal9 = `Singularity.vmp.dll +0x75361 C0000005`, V487a = `+0x75364`.
Zincir (canlı kayıt + kayıt dökümü):

1. İmza tarayıcısı (0x5cda0: `8B 0D ? ? ? ?`/`A1 ...` IDA imzaları —
   .rdata 0x101700F4-0x10171900, 55 imza) **ana modülü** tarar
   (.rdata 0x10170554: "Main module: %s (0x%X)").
2. İmza bulunamayınca sonuç NULL/çöp döner; çağıran **kontrol etmeden**
   `mov eax,[eax+1]; mov eax,[eax]` zincirini işletir → **+0x75361/64
   okuma ihlali** (statik disassembly: scripts/v487_1/2/3).
3. Çökme yakalanmazsa CRT → **NtTerminateProcess** → süreç sessiz ölür
   (kal8/9/10'un "kalkan logu sessiz" ölümü tam buydu: V486 kalkanının
   cikis_guard dalı **boştu** — kod inceledi, kanca hiç kurulmuyordu!).

### 4b) Kalkan V487 sertleştirmesi (hepsi kanıtlandı)
- **FIX1**: cikis_guard=acik artık GERÇEKTEN ExitProcess/TerminateProcess/
  NtTerminateProcess kancalarını kurar → **V487a: NtTerminateProcess 60+
  turdur park edildi, süreç 15+ dk canlı kaldı** (42.620 kare, ~46 fps).
- **FIX2**: isim-temelli hedef koruması (dışarıdan enjekte edilen hedef
  adıyla tanınır) + genel_koruma=acik (sistem modülleri dışı her bölge).
- **FIX3**: güvenli-okuma/yazma (serbest sayfaya erişimde sıfır sayfa
  bağla + yürütmeyi sürdür; yazma korumasında sayfayı RW yap).
- **FIX4**: yığın taşması artık kapsam dışı değil (yedek yığın + IPTAL).
- **FIX5**: kapsam dışı geçişler artık SESSİZ değil ("GEC" satırı) —
  V487a'da +0x75364 GEC ile görüldü, Event1000 ile teyit.
- **V487c**: çökme anı **kayıt dökümü** (EAX..ESP) + IPTAL hız limiti
  (aynı thread'de 16 İPTAL → temiz thread çıkışı; kaskad yığın bozulması
  önlendi — V487b'deki sert ölümün nedeni buydu).

### 4c) İmza bahçesi (sahte oyun bağlamı) — kısmi başarı
55 imza → host .text'ine üretildi (scripts/v487_4_imza_bahce.py →
imza_bahce.h; 51 slot + 34 rel-ret + ret-kayığı; ASLR'siz yama).
Çevrimdışı simülasyon mekanizmanın doğru olduğunu kanıtladı (yama sonrası
ilk eşleşme = bahçe, [G+1] = geçerli slot işaretçisi). Canlı sonuçlar:
- V487b/c (sabit 0x400000 taban): tarayıcı bahçeyi **bulamadı** (EAX=0) —
  tarama aralığı .text'i kapsamıyor.
- V487d/e: sabit adreslere VirtualAlloc **hepsi hata 487** — 0x500000+
  bölgesi **süreç yığını tarafından dolu**.
- V487f: bahçe yığına dikildi (1.5MB, 307 kopya) — yine bulunamadı;
  kayıt dökümündeki değişken EDX (0x000F0000-0x1770000) tarama aralığının
  yığın-sonu olmadığını gösteriyor. **Tarama aralığının kaynağı VMP-
  virtualize kodda (0x940861) — statik çözülemiyor; bir sonraki tur
  çalışma-zamanı araştırması gerekiyor.**

### 4d) F12 tetikleyicisi
Menü "! F12 To Open/Close Menu" ile açılıyor — zincir artık F12/INSERT/HOME
gönderiyor (WM_KEYDOWN PostMessage ile). Havuz çözülmesi tetiklenmedi
(anlık görüntü analizi: **112 sayfanın tamamı fark=0** — havuzlar çözülmedi;
396 baytlık değişim rebase tablosunda).

## 5) DÜRÜST KALAN (bu tur)
1. **Tarama aralığı kaynağı**: 0x940861 (VMP-virtualize) — this+4/this+8
   nereden geliyor çözülemedi. Yöntem önerisi: kalkan'a 0x5cda0 giriş
   izleyicisi (this+4/this+8 değerlerini logla) — tek turda kesin cevap.
2. **Havuz decryptor tetiklenmedi** — süreç yaşadığında bile (V487a 15 dk)
   menü inşası olmadı; imza taraması başarılı olmadan kancalar kurulmuyor.
3. F'nin ~20 girişi (çok-dil satırları) — F_ogren hazır, satır-satır
   şablon çözümü sıradaki turun statik kazancı.

## 6) DOSYALAR
- Akıllı tersine çevirici: TEK_PROJE/vmp394/string_sifre.py (v2) ·
  tests/test_string_sifre.py (17) · CHANGELOG v0.9.0 · KALAN_ISLER.md
- Araç kaynakları: TEK_PROJE/work/tools_src/{kalkan.c, d3dx_host.c,
  dump_host2.c, imza_bahce.h, zbx_inject.c, zbx_pencere.c} (V487)
- Kanıt: scripts/v487_sdumps/ (V487a-f kalkan/host logları, 9+9+3+3+2+2
  anlık görüntü, Event1000 dökümü) · scripts/v487_*.py (1-7: teşhis,
  tarayıcı, çağrı noktaları, bahçe üreteci, zincir, analiz)
- Rapor: DURUM_RAPORU_V487.md (bu dosya) · METRIK_DENETIMI_V487.md
