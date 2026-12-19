# DURUM RAPORU — V474 (Aşama H adım-3 ilk dilim: referanssız devirt)

**Tarih:** 2026-12-10 · **Araç:** vmp394 v0.4.2 · **Zincir:** d6f09d3 → bu sürüm
**Kapsam:** (1) Aşama H adım-3 İLK DİLİM — referanssız devirt (envanter +
stub anatomisi + dinamik isim kayıtları, Ö56-Ö60) · (2) SING2 tam statik
unpack çıktısı · (3) V473-2b anatomi okuma hatasının düzeltilmesi (dürüst
rapor) · (4) yönetim sorularının (x1/x2/x3) ölçülü yanıtı · (5) rehber v1.4.

---

## 0) YÖNETİM SORULARI — ÖLÇÜLÜ YANIT (x1/x2/x3)

**x1) DEV_PROJECT_GUIDE.md tamamlanmasına yüzde kaç kaldı?**

Yapısal olarak %100 yazıldı (12 bölüm + BL_01-08+12 + 9 KB YAML, hepsi
çapraz-testli). İçerik karnesi (rehber §1b'ye işlendi):

| Cephe | Durum |
|---|---|
| L0-L2 statik unpack + L3 tohum + L5 kapsül | %100 (altın kanıtlı) |
| L4 devirt — referansLI | %100 IMGUIM (.text 752128/752128) |
| L4 devirt — referansSIZ | **~%35** (bu tur +10 puan: envanter+anatomi+isim) |
| Sürüm ekseni (universalAllver) | iskelet %100 · kanıt 2/12 (dış örnek bekler) |
| BL_09-11 | arşiv+belge %100 (araç-dışı bilinçli karar) |

**Ağırlıklı genel: ~%90.** Kalan ana kütle: L4-referanssız emülatör halkası
(H4) + 10 dış sürüm örneği.

**x2a) Tüm V-raporları + yöntemler + toollar birleşince dev projesi
yapılabildi mi?** — **EVET, kanıtlandı:** aile-dışı canlı örnek IMGUIM çifti
uçtan-uca açıldı (tespit → decode → profil → OEP → çift-doğrulama → koçan
geri-yazım .text bayt-özdeş). 467 sürümlük bilgi tek-komut araçta
(`python3 -m vmp394 unpack`) yaşıyor; kalan tek kütle referanssız-L4.

**x2b) Singularity.vmp.dll + ImguimDemo.vmp.exe çalışması:** —
**SING2 bu tur TAM statik unpack çıktısı verdi:**
`download/Singularity.vmp.UNPACKED.dll` (tespit 5/5 · 4 akış · 4 bölüm
malzemeleşme · OEP tek aday 0xc81a0 · tohum 2.719 site · referanssız devirt
1.166 VM girişi + 21 DLL isim kaydı). IMGUIM: referanslı mod zaten kapalı;
referanssız taraf bu tur envanter+anatomiyle ölçüldü.

**x3) ImguimDemo.vmp.exe → ImguimDemo.exe dönüş gücü:** — **Referansla
bugün %99+ mümkün:** .text 752128/752128 bayt-özdeş + veri bölümleri
bayt-özdeş + CRT 32/32 + OEP doğrulandı; kalan marj .rsrc yeniden-inşa
farkı (Ö34 — VMP kaynakları yeniden kurar) ve EP-thunk yazımı
(--oep-duzurt). **Referanssız tam dönüş** H4 (emülatör) tamamlanınca aynı
noktaya ulaşır — yol haritasında sıradaki halka.

## 1) AŞAMA H ADIM-3 İLK DİLİM — REFERANSSIZ DEVİRT (Ö56-Ö60)

**Ö56 — decoy-yama yapısı (yeni bulgu):** stub'taki ilk `e8`'den sonraki
kod DECOY — sev-1 bloğu `9c 81 44 24 04 <imm32>` (pushfd; add dword
[esp+4],imm32) ile DÖNÜŞ ADRESİNİ yamar; gerçek akış derine gömülür.
Canlı çözümleme: CreateWindowExW stub 0x42dc7c → 0x46fd82, ret
0x42dc82 → 0x3C7545. Doğrusal serim bu yüzden yanlış negatif üretti
(V474-1/2 deneylerinin dersi).

**Ö57 — import yeniden-kurulum verisi (referanssız kurtarma):**
paketli-ham bölümlerde `\x00\x00İsim\x00` hint/name kayıtları + DLL
adları: **IMGUIM 18 DLL (özgün import setinin TAMAMI) + 23 isim**
(D3D11CreateDeviceAndSwapChain, D3DCompile, ShellExecuteA, qsort...) —
`.x'` kalıcı-IAT'nin 19 girdisinin işaret ettiği DİNAMİK çözüm kümesi.
**SING2: 21 DLL** (WS2_32/bcrypt/d3dx9_43 — soy genişlemesi) + 34 kayıt.
STATİK küme (~147 API) isimsiz → hash-çözücü kesinleşti; decode .idata
0/168 ad — 16-bayt şifreli kümeler (çalışma-zamanı çalışma-alanı).

**Ö58 — referanssız envanter:** decode .text'te e8-rel32 → VM-bölümü
taraması: **IMGUIM 437 aday** (referanslı 411 girişin TAMAMI + 26
aday-operand — testle kapsam kanıtlandı) · **SING2 1.166 giriş**
(697 koçan-tarzı push+e8).

**Ö59 — kimlik aritmetik zincirde (negatif-kanıtlı):** gömülü/derin
imm32'ler kopya-başına benzersiz (IMGUIM 191/193 · SING2 560/581; aynı
API'nin çoklu kopyalarında kesişim YOK). Basit hash aileleri EŞLEŞMEDİ
(crc32 · rol/ror±add/xor s=1..31 · çarpma P'leri · 7 girdi biçimi —
scripts/v474_4_hash_tarama.py). Sonuç: kimlik değerleri talimat
aritmetiğiyle üretiliyor → çözüm EMÜLATÖR (Y73 handler çözümü = H4).

**Ö60 — anatomi düzeltmesi (dürüst rapor):** VM bölümü rsz=0 olduğundan
baytları yalnız DECODE akıştan okunabilir; V473-2b/2c ham-yanlış-ofset
okumuştu — "ilk-bayt düzgün-rastgele" bulgusu GEÇERSİZ. Doğru ölçüm:
IMGUIM prolog push/e8-ağırlıklı (ilk-bayt 0x50-0x5f bandında yığılmalı) ·
**SING2 %99,6 NOP (0x90) öncüllü — aile parmak izi**; VIP=RETADDR deseni
(`mov reg,[esp+4]`, Y34-Y35 kanunu) SING2'de görünür (17 giriş).

**Araç yüzeyi (v0.4.2):** `python3 -m vmp394 unpack <paketli> --stage
devirt` (referanssız) → envanter + anatomi + isim kayıtları, kanıt
alanlı. `vm_bolumu_bul` max-VA kuralına geçti (SING2'de max-vsz, 6,2 MB
özgün .data'yı yanlış seçiyordu — bu tur düzeltildi).

## 2) KOD VE BELGE DEĞİŞİKLİKLERİ

| Dosya | Değişiklik |
|---|---|
| vmp394/asama_devirt.py | referanssız blok: vm_bolumu_bul + referanssız_envanter + vm_stub_anatomi + dinamik_isim_kayitlari + referanssız_devirt |
| vmp394/cli.py | devirt (referanssız) → referanssız_devirt çağrısı |
| vmp394/__init__.py | v0.4.2 |
| tests/test_devirt.py | +10 test (8 → 18): kapsam ⊇, anatomi, isim kayıtları, max-VA, SING2 sınıfı |
| doc/BL_07_Mutasyon.md | §4c — V474 bulguları (Ö56-Ö60) |
| DEV_PROJECT_GUIDE.md | v1.4 — Ö56-Ö60 + H3 satırı + H4 planı + §1b tamamlanma karnesi + L4 güncellemesi |
| CHANGELOG.md | v0.4.2 |
| scripts/v474_1..4 | stub kimliği serimi · kesişim · graf yürüyüşü · hash taraması (arşiv) |
| download/Singularity.vmp.UNPACKED.dll | SING2 tam statik unpack çıktısı (yeni teslimat) |

## 3) TEST DURUMU

**98/98 yeşil** (1 koşullu skip): test_altin · test_tespit 7/7 ·
test_fikstür · test_kb · test_tohum · test_karsi_uretim · test_surum 25 ·
**test_devirt 18 (8→18)**.

## 4) İ6 KAMPA NYA

Restart edildi (s0 ckpt 426/1303 birimden sürüyor · s1 48 birimden) —
capstone yeniden kuruldu (venv oturum kaybı); süreçler akışta.

## 5) SONRAKİ HALKALAR

1. **H4 — x86 alt-küme emülatörü (Y73 handler çözümü):** stub gerçek-yol
   izleme (decoy-yama takibi, bayrak/yazmaç aritmetiği) → VIP başlangıcı +
   kimlik sabiti çözümü → koçan↔API referanssız bağlama. Kabul: IMGUIM
   referanssız eşleşme ≥%90 (bilinen referans eşlemesine karşı).
2. **İ6:** her tur restart ilerletir; λ=0,50 sürüyor.
3. **universalAllver:** 2/12 — dış örnek bekler.

**Yönetim kararı bekleyen:** yok — akış planlı devam ediyor (H4 emülatör
→ İ6 tur restart → rapor V475).
