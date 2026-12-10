# DURUM RAPORU V407 — TEK MASTER: 200 "ANAHTAR TABLOSU" = MASKELİ CRC-32 · 161-BÖLGE BÜTÜNLÜK HARİTASI · KAYIT-BÖLGESİ 75.852 BAYT · SING ÜÇ-ÇÖZÜCÜ CANLI (1.172+118+20)

**Tarih:** 5 Aralık 2026 · **Önceki:** V406 (üç çözücü canlı GMHA 521/521 + GPA
53/53 · SING fn1-eş 1.172/1.172 · "kayıt=SVM bayt-kodu", commit 02d132f)
**Hedef (kullanıcı talimatı — "full devam"):** (1) 101 tablolu mimarinin
anahtar-varyant sınıflandırması + sabitlerin rolü; (2) SING GMHA/GPA
eşdeğerlerinin canlı süpürmesi (0x10b920ba / 0x1058ed5a); (3) kayıt-bayt-kodunun
deşifresi (0x10721d6d yürüyüşü); (4) orijinal dosya.

---

## ÖZET

Üç koşu (v407k + v407k2 iç-düzeltme + v407s; ~35 dk saf x86) + statik dalgalar.
Turun dört başlığı:

**(A) TEK MASTER KANUNU — 200 "ANAHTAR TABLOSU" ASLINDA MASKELİ CRC-32 (Görev 1):**
Desen-ailesi taraması (`mov r32,[r*4+imm32]` TÜM kodlamaları) MOB'da 223 ham site
buldu; 200'ü CRC döngüsü ailesi — **100'ü .retard1 + 100'ü .retard0** (çift-katman
simetrisi; SING: 101+100+1). Kritik kanıt: tüm tablo ÇİFTLERİ XOR-delta ilişkili
(780/780) ve **normalize (S[i]^S[0]) sonrası BİREBİR aynı master** — master =
**STANDART CRC-32 TABLOSU** (poli 0xEDB88320, 256/256 giriş). Tüketicideki inline
`xor KEY, sabit` sabiti = tablo[0] (maske) → runtime'da maske iptal → her site
ders-kitabı CRC-32 hesaplar (**S[0]-kanunu: MOB 90/90 + SING 70/70 = %100**).
MOB master == SING master (aynı üretici). Anahtar yazmaçlar EAX/ECX/EDX (V406'nın
"EDX/ECX/EBX?" tahmini düzeltildi). **V406'nın "101 dispatch × 101 anahtar
tablosu" okuması tamamen revize edildi: bunlar anahtar-mutasyon S-kutuları değil,
bütünlük CRC'leridir.**

**(B) KAYIT-BÖLGESİ 75.852 BAYT — OKUYUCU CRC MOTORU (Görev 3):** 0x10721d6d
döngüsü canlıda **31/31 bölge** zincir-TAM doğrulandı: c'=(c>>8)^CRC32[(b^c)&0xff],
c0=0, sonuç=~c = **zlib.crc32(bölge, 0xFFFFFFFF) birebir**. İz3 döngüsü tek koşuda
**161 bölge** CRC'ledi (sonuçlar tek-tek yığın slotu [0x2f7b58]'e): .retard1 +
PE-başlığı. **Kayıt-bölgesi: [0x106e453e, 0x106f6d89) = 75.852 bayt** (fn2 girişi
+ 12-dword kayıt + 75KB çevre kodu), CRC'si 0x06b4bc93 (#110.9-112.1M arası).
V406'nın "64 bayt" ölçüsü OKP penceresinin boyuydu. **YENİ:** #406k'da GERÇEK
yorumlanan SVM akışı yakalandı: [0x106ea6aa, 0x106ea829) — 76×5-bayt (dword,bayt)
kayıtı, her biri FARKLI polimorfik handler zinciriyle (77 tekil EIP), taşima
cebirsi deşifreli (dword: `xor ebx; ror 1; sub 0x31b03663`), iki özdeş geçiş.

**(C) SING ÜÇ-ÇÖZÜCÜ CANLI — 1.172+118+20 HEPSİ TAM (Görev 2):** Statik prolog
doğrulaması (Y240) SING GMHA-eş girişini **koşudan önce** düzeltti: önerilen
0x10b920ba talimat ortasıydı → gerçek **0x10b920b6**. GPA-eş 0x1058ed5a doğrulandı
(`mov eax,0x343c3dc2` — SING SEED literal, MOB aynası). Süpürme (v407s,
el-sıkışma @#141.307.707, δ_sing ✓): **GMHA-eş 1.172/1.172 TAM** · **GPA-eş
118/118 TAM** · **fn1-eş çapraz-sağlama 20/20 TAM** — 1.313/1.313 temiz dönüş.
Kontroller: fn1es-ctrl ile gmhaes-ctrl null-kaynak keystream'i **özdeş**
(c2850a14…) — SING'de de üç çözücü tek tablo + tek KDF çekirdeği paylaşıyor.

**(D) ORİJİNAL DOSYA — SINIR DEĞİŞMEDİ (Görev 4):** Tüm duvarlar sürüyor (UC JS,
elitepvpers CF, metin2hub CF, singu.space Discord-kapılı); 2026 YouTube aynaları
mobware değil. İnsan oturumu gerekli.

---

## GÖREV 1 (V407-1) — TABLOLU MİMARİNİN TAM HARİTASI

### Yöntem
V406 tek kodlama (`8b 34 b5`) taramıştı; V407 tüm desen ailesini (8 hedef × 7
indeks = 56 kodlama) taradı + junk-tolerant sınıflayıcı (fetch `movzx r8,[reg]` +
`xor r,KEY` + `and r,0xff` + lookup + tüketici `shr KEY,8`/`xor KEY,r`).

### Sonuç tablosu

| Ölçüm | MOB | SING |
|---|---|---|
| Ham desen-ailesi eşleşmesi | 223 | 215 |
| CRC-ailesi site | **200** | **202** |
| Farklı tablo | 200 | 201 |
| Bölüm dağılımı | .retard1 **100** + .retard0 **100** | .UzA0 101 + .UzA2 100 + .text 1 |
| Anahtar yazmaç | EDX 54 · ECX 36 · EAX 34 · EBX 1 | ECX 44 · EDX 44 · EAX 36 |
| İmleç yazmaç | EAX 54 · ECX 45 · EDX 26 | ECX 52 · EAX 38 · EDX 34 |
| S[0]-kanunu | **90/90** | **70/70** |
| CRC-dışı | 22 veri/switch tablosu + 1 switch-jmp | 2 ikiz-yanılsama + 1 adres tablosu |

### Tek-master kanıtı
- İlk 40 tablonun TÜM çiftleri (780/780) XOR-delta ilişkili; delta = A[0]^B[0].
- Normalize (S[i]^S[0]) sonrası MOB 125 sınıflı + 75 veri-load tablosu = **200/200
  birebir aynı master**; SING aynı.
- **Master = standart CRC-32 tablosu** (0x00000000, 0x77073096, 0xee0e612c, …
  256/256 giriş, poli 0xEDB88320).
- MOB master == SING master (0/256 farklı giriş) — iki DLL aynı üretici/araçtan.

### Mimari yorum
Her CRC sitesi: maskeli tablo (mask = tablo[0]) + tüketicideki `xor KEY, mask`
talimatı — maske runtime'da iptal edilir; görünürdeki "201 farklı rastgele
tablo" aslında TEK CRC-32 işlevinin site-başı kılık değiştirmesidir
(obfuscation-çeşitliliği). İki katman (.retard1/.retard0) aynı örnek setini
taşıyor (SING'de .UzA0/.UzA2 ikiz kodu — 0x107739b7/0x10270573 aynı baytlar).

---

## GÖREV 3 (V407-3) — KAYDIN DEŞİFRESİ: BÜTÜNLÜK MOTORU + GERÇEK SVM AKIŞI

### Kanal 1 — CRC döngüsü kimliği (statik + canlı)
0x10721d6d zinciri: `movzx esi,[eax]; xor esi,ecx; and esi,0xff; mov
esi,[esi*4+0x1075d7e0]` → `shr ecx,8; xor ecx,esi; inc eax; xor ecx,S0; dec edx`
→ `jne fetch` → çıkış: `not ecx; mov [ebp],ecx; mov edx,[edi]…`. Bu TABLO-SÜRÜKLÜ
CRC-32'dir. Canlı doğrulama (v407k+k2, CRCFETCH kanalı): **31/31 bölge** — her
fetch'te kayıtlı ECX = bir önceki adımın CRC'si (zincir birebir); depolanan değer
= zlib.crc32(bölge, 0xFFFFFFFF) ile TAM eşleşme.

### Kanal 2 — 161-bölge bütünlük haritası (CRCWRITE kanalı)
Sonuç-yazmaları (EIP 0x106141e9, `mov [ebp],ecx`): koşu-boyu **161 yazma**, hepsi
[0x2f7b58] slotuna; yazma anındaki EAX = bölge-sonu+1 → (bölge-sonu, CRC, insn)
haritası. Örnekler: PE-başlığı bölgeleri (uçlar 0x1000001c/0x10000118/0x10000290),
.retard1-sonu 0x10c00320 (CRC=0xffffffff — sıfır-dolgu), büyük kod bölgeleri
(17.753, 28.192, 63.205, 56.696, 65.158 bayt…). Bölgeler adres-sırasından bağımsız
bir harita sırasıyla işleniyor; kesişen örneklerde uçlar +4 ile zincirleniyor.

### Kanal 3 — Kayıt-bölgesinin kimliği
Geç-faz yakalama (v407k2, LO=109.5M): **[0x106e453e, 0x106f6d89) = 75.852 bayt**,
@#110.897.226-112.110.842, depolanan **0x06b4bc93**. Bölge: iz2 site komşuluğundan
(0x106e4537+7) başlıyor; fn2 girişi (0x106e4c96) + 12-dword kayıt
[0x106e4c6e..0x106e4c9a] içeride. V406'nın 64-baytlık OKP penceresi yürüyüşün
iç kesitini görmüştü (Y241). fn2'nin senaryo-fazı bağlam-yazımları bu CRC-örtülü
bölgeyi değiştiriyor — öz-değiştiren kod + bütünlük-akışına bağlam gömme.

### Kanal 4 — YENİ: gerçek yorumlanan SVM akışı [0x106ea6aa+)
OKP penceresinde CRC-dışı 270 okuma (#406.061-424.810): aynı 135 adresın İKİ ÖZDEŞ
geçişi — [0x106ea6aa, 0x106ea829) (383 bayt) üzerinde (dword,bayt) 5-bayt kayıtları
(≈76), her kayıt **farklı polimorfik zincirle** (77 tekil EIP — V393'ün
1.346-çözücü ailesinin izdüşümü):
- dword-okuyucu: `mov ecx,[edi]; add edi,4; xor ecx,ebx; ror ecx,1; sub
  ecx,0x31b03663` — **taşima cebirsi** ailesi (V403 tohum-arazi formulasının
  kardeşi)
- bayt-okuyucu: `movzx eax,[edi]; …; xor al,bl; ror al,1; inc al; xor al,0x8b;
  sub al,0x68; xor al,0xb`
- EBP kayıt-başı +4 ilerliyor (VM çerçeve yığını); ESI = devam noktası.
Deşifre denemesi (okuma-anı EBX ile) 0xec4-0xec8 kümelenmesi verdi — anahtar
zamanlaması kayması: xor ANINDAKI EBX gerekiyor (V408 kanalı).

### V406 hüküm revizyonu
"kayıt = SVM bayt-kodu; tüketici = yorumlayıcı (0x10721d6d)" → **kayıt CRC-örtülü
bölge içindedir; okuyucu bütünlük motorudur; gerçek yorumlanan akış başka adreste
([0x106ea6aa+), taşima-cebirsli, polimorfik)**. Öz-değiştiren kod bulgusu geçerli.

---

## GÖREV 2 (V407-2) — SING GMHA/GPA EŞDEĞERLERİ CANLI

### Giriş doğrulaması (Y240 — koşudan önce)
- GMHA-eş: öneri 0x10b920ba **talimat ortası** → gerçek **0x10b920b6**: `push
  ebp; mov ebp,esp; ror cl,0x26(junk); sub esp,0x104; …; push esi; push edi; mov
  edi,eax; …; lea eax,[ebp-0x104]` — MOB 0x10b7fe01 iskeletinin SING aynası.
- GPA-eş: **0x1058ed5a** ✓ — `mov ebx,[ebp+0xc]; …; sub ebx,eax; …; mov
  eax,0x343c3dc2` (SING SEED literal; MOB GPA'daki `mov eax,0x37a93a62` aynası).

### Süpürme sonuçları (v407s — 1.313 senaryo)

| Çözücü | Giriş | Sözleşme | Sonuç |
|---|---|---|---|
| SING fn1-eş | 0x10b45994 | EAX | **20/20 sağlama TAM** (v406s: 1.172/1.172) |
| **SING GMHA-eş** | **0x10b920b6** | EAX | **1.172/1.172 TAM (%100)** |
| **SING GPA-eş** | 0x1058ed5a | EDI=handle, [ebp+0xc]=yuva | **118/118 TAM (%100)** |

İstatistik: 1.313/1.313 minihost-dönüş · insn 119-7.204 (ort 799) · EIP çeşit
56-6.178 · API: GetModuleHandleA 1.173 + GetProcAddress 119 + LoadLibraryA 21.
Kontroller: **fn1es-ctrl ≡ gmhaes-ctrl keystream (c2850a14274b9321…)** — üç
çözücü tek KDF çekirdeği + tek tablo (MOB'daki d6baa514 özdeşliğinin SING
karşılığı); gpaes-ctrl arg0 = MZ başlığı (handle=imaj-tabanı) ✓.

**Sonuç:** MOB'un üç-çözücü başarısı SING'de tam yansılandı; iki DLL'de de
semantik bölünme tabloda değil çağıranda.

---

## GÖREV 4 (V407-4) — ORİJİNAL DOSYA

| Deneme | Sonuç |
|---|---|
| unknowncheats id=40993 | JS "checking your browser" duvarı |
| elitepvpers 5149223 / 5248669 | CF "Verify You're Human" |
| metin2hub 3096 | CF Ray-ID |
| singu.space | Ürün sayfası; indirme Discord-kapılı |
| 2026 ayna araması | YouTube "Metin2" araçları mobware değil (Auto Farm Bot + ESP Radar — MOB özellik listesiyle uyumsuz) |

**Hüküm:** değişmedi — insan oturumu (singu.space Discord + elitepvpers kayıtı).

---

## DÜZELTMELER (bu tur)

1. **V406 "101 dispatch × 101 farklı anahtar tablosu"** → 200/202 CRC-32
   bütünlük örneği; tablolar TEK standart CRC-32 tablosunun maskeli kopyaları
   (S[0]-kanunu); "≥101 alt sınır, 1.346-çözücüyle tutarlı" mimari okuması —
   çözücü ailesi bulgusu ayrı dururken, dispatch-mimari yanılgıydı.
2. **V406 Görev 3 hükmü** ("kayıt=SVM bayt-kodu, tüketici=yorumlayıcı
   0x10721d6d") → 0x10721d6d = CRC-32 bütünlük yürüyüşü; kayıt-bölgesi 75.852
   bayt; gerçek yorumlanan akış [0x106ea6aa+).
3. **V407 önerisindeki SING GMHA-eş adresi** 0x10b920ba → 0x10b920b6 (prolog
   doğrulaması koşu ÖNCESİ yakaladı — Y232'nin kurumsallaşması Y240).
4. **Ortam olayı:** sandbox geri-dönüşümü work/binaries + emülatör modüllerini
   sildi; GitHub arşivinden geri yüklendi (V406 commit'i DEEPSCAN/emulator
   kopyaları günceldi). Ders: arşiv repo kurtarma kaynağıdır.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V406 | V407 |
|---|---|---|
| "101-tablolu mimari" | 101 site × 101 tablo (dispatch sanısı) | **200/202 CRC örneği × maskeli TEK CRC-32 tablosu; çift-katman 100+100; S[0]-kanunu %100; MOB=SING master** |
| Kayıt tüketicisi | "SVM yorumlayıcı dispatch'i" | **CRC-32 bütünlük motoru; 161-bölge haritası; kayıt-bölgesi 75.852 bayt, CRC=0x06b4bc93** |
| SING çözücüler | fn1-eş 1.172/1.172 | **+ GMHA-eş 1.172/1.172 + GPA-eş 118/118 — üçlü canlı; keystream özdeşliği SING'de de** |
| SVM akışı | bilinmiyordu | **[0x106ea6aa+) 76×(dword,bayt) kaydı, polimorfik 77-EIP zincirleri, taşima-cebirsli deşifre — V408 hedefi** |

**Anlayış payı:** MOB **~%99,99+** (CRC-bütünlük mimarisi çözüldü; üç çözücü
canlı; kalan: SVM akış kayıt semantiği + CRC-sonuç tüketim kanalı + Δk — orijinal
dosya) · SING **~%99+** (üç çözücü canlı 1.172+1.172+118; kalan: SING bölge
haritası + akış deşifresi + k_design + Δk).

---

## TESLİMATLAR

- `DURUM_RAPORU_V407.md` (bu dosya) · `v407_kritik_bulgular.json` ·
  `v407_tablo_haritasi.json` (223+215 site tam sınıflandırma) ·
  `v407_master_skutusu.json` (normalize edilmiş master + S0 sabitleri) ·
  `v407_crc_analiz.json` (v407k2 bölge listesi) ·
  `v407_sing_supurme_sonuc.json` (Görev 2 sonuçları)
- Betikler: v407_0a-0c (kalibrasyon/zincir/senaryo) · v407_1a-1g (tablo
  haritası zinciri) · v407_2a (giriş kontrolü) · v407_3a-3g (CRC sürücü/analiz/
  deşifre) · v407_4 (SING analiz) · v407_json_yaz; koşular: v407_kosu_k.sh /
  v407_kosu_k2.sh / v407_kosu_s.sh; emülatöre yeni kanallar: **CRCFETCH**
  (EIP-eşleşmeli okuma + insn-pencere) + **CRCWRITE** (EIP-eşleşmeli yazma) +
  **OKPREG** (pencere-okuma yazmaçları) + **V388_ISIMENV** (envanter seçimi)
- Koşu çıktıları: work/v385 (v407k + v407k2 — crc_fetch/crc_write/oku_pencere)
  · work/v386 (v407s — namelog 1.316, host_rapor 1.313 senaryo)
- `Yontemler.md` → **Y236-Y242** · `TotalGuided.md` → V407 bölümü

---

## SIRADAKİ ADIMLAR (V408 ÖNERİSİ)

1. **SVM akışının tam deşifresi** ([0x106ea6aa+)): xor-anındaki EBX'i yakalayan
   yeni kanal (anahtar-zamanlaması düzeltmesi — okuma-anı yetmiyor) → (dword,bayt)
   kayıt semantiği; 77 polimorfik zincirin V393 çözücü-ailesiyle eşlemesi.
2. **161 CRC sonucunun tüketimi:** karşılaştırma noktası + beklenen-değer akışı —
   dosya-bütünlük kapısı ↔ el-sıkışma/verdict ↔ Δk bağlantısının tam haritası.
3. **SING CRC-bölge haritası** (MOB'un 161 bölgesinin SING karşılığı; aynı
   CRCFETCH yöntemiyle SING koşusu).
4. **Orijinal dosya** (insan oturumu) → Δk'in tam bayt-atfı.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
