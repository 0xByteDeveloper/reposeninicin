# GELİŞİM TARİHİ — VMProtect 3.9.4 Projesi: V372 → V477 → TEK PROJE

**Bu belge, dört hedefli (MOB · SING · SING2 · IMGUIM) 470+ sürümlük ters
mühendislik seferinin TAM hikâyesidir**: önüne hangi engeller çıktı, hangi
algoritmalar ve matematik formülleri keşfedildi, hatalar nasıl yakalanıp
düzeltildi ve bugünkü tek-komut aracı nasıl şekillendi. Kaynaklar: 100 durum
raporu (download/DURUM_RAPORLARI/), Yontemler.md (Y1–Y466), TotalGuided.md,
KAPASITE_ENVANTERI.md, GOD_SSS_TIER_REHBERI.md.

**Hedef ikililer:**
| Kod | Dosya | Aile izi | Koruma sınıfı |
|-----|-------|----------|---------------|
| MOB | metin2-mobware-v3.dll | .retard0/.retard1 | ULTRA (V+M) |
| SING | Singularity_final.dll | .UzA0/.UzA1/.UzA2 | ULTRA (V+M) |
| SING2 | Singularity.vmp.dll | .fyb0/.fyb1/.fyb2 | ULTRA (V+M) |
| IMGUIM | ImguimDemo.vmp.exe | .Okv/.]9M | paketleyici + import koruması |

---

## DÖNEM 0 — Başlangıç (V372 öncesi → V372)

Sefer, LZMA statik unpack'ünün **zaten çözülmüş** olduğu noktada belgelendi:
props `5D 00 00 00 01`, başlıksız+boyutsuz FORMAT_RAW akışlar, UNPACKED
bölümleri birebir (V374'te eski bir "%0 statik" rapor hatası düzeltildi).
V372'nin katkısı dürüst ölçüm cetveliydi: 7 fazlı koruma sıralaması
(ortam kontrolleri → Heaven's Gate → checksum → istisna-akış → bölüm
deşifresi → OEP/IAT → devirtualizasyon) ve kabuğun dosyanın ~%40'ı
olduğu bulgusu. "File corrupted!" mesajının, kopyanın GERÇKTEN yamalı
olmasının DOĞRU cevabı olduğu anlaşıldı.

## DÖNEM 1 — Bütünlük, Verdict, OEP (V374–V379)

**V374 — CRC-32 keşfi:** SBOX[i] = CRC32_tablosu[i] ⊕ K olduğunu ve
döngüdeki `^K` ile anahtarın kendini iptal ettiğini kanıtladık → aile
bütünlük hash'i = **düz CRC-32** (poly 0xEDB88320, init=0, final=NOT).
Handler kataloğu iz-tabanlı çıkarıldı (dispatch-add 385, VMREG-load 780,
fetch-d 612…): statik dispatch tablosu YOK. TSC ızgara diferansiyeli ×4
hizasını doğru model buldu. Bayt bayt 3/4033 ortak stub — **bayt-imzası
değil YAPI-imzası şart** (polimorfik stub kanıtı).

**V375 — "cmp aldatmacası" + İKİ OEP:** Verdict zincirindeki `cmp 0x5c454bb9`'un
bayraklarını HİÇBİR dalın tüketmediği bulundu → gerçek verdict = değer-etkili
`add ebp,ecx`. **MOB OEP = 0x10009EB0, SING OEP = 0x1005F070** statik bulundu
(TLS→CRT→DllMain zinciri). Üçlü eliminasyonle her iki DLL'nin de CRACK EDİLMİŞ
kopyalar olduğu kanıtlandı — bypass "doğru ortam"la imkânsız.

**V376 — İsim-KDF kırıldı:** `dec[i] = ((rol32(SEED, i mod 32) & 0xFF) + i) ^ enc[i]`
— SEED'ler MOB=0x37A93A62, SING=0x343C3DC2 (dosya-başı sabit). 521+444 isimlik
tam envanter + 23/29 modül (SoftICE sürücü seti, sbiedll Sandboxie tespiti).
Y61 düzeltmesi: 0x1010b334 thunk sanılan yapı aslında CFG-Guard; importlar
tamamen sanallaştırılmış.

**V377–V378 — Zehir + doğal geçiş:** Δk=0x8a231d78'lik zehirin doğum anı
(#128,066,654) ve kaynağı (1,2 KB'lık .retard1 anahtar-malzeme akışı)
izlendi; anahtar formülü `k@verdict = 0x10615fe0 ⊕ Σ(mutate(D_i))` çözüldü;
**EBX ^= Δk tek yazmaç yamasıyla verdict YAMASIZ FORMÜLLE geçti** — ama OK
yolu host/enjektör EXE'sine el-sıkışmasıyla (0x042bb869) çıkıyor: DLL-taraflı
analizin yapısal tavanı.

**V379 — Statik devirtin kanıtı:** `δ = pipeline_site(D ⊕ k)` modeli üç kanalla
doğrulandı; slot fazı 361/361, bytecode fazı 214/214 adım birebir statik
hesaplandı; ilk IAT rebuild tablosu üretildi (.idata planı RVA 0xC03000).

## DÖNEM 2 — Saf-Python Motor ve %100 Üretim (V380–V388)

**V380–V384:** `v380_motor.py` (saf-Python x86 yürüyüş motoru) kuruldu; kör
pencerenin aslında "File corrupted!" **dize çözücüsü** olduğu ortaya çıktı
(126 karakter × 33.488 talimat). V381–V384'te kurulum + kör pencere +
post-handshake uçtan uca **insn-numarası düzeyinde %100** üretildi
(159.938/159.938 kayıt; MessageBoxW→FreeLibrary→MAGIC_RET #128,178,817).
"1.492 fark" gizemi ring-buffer sınırı olarak çözüldü. ESP0 ret-okuma
cebriyle bulundu (Y137).

**V385–V387 — Üç kanal + kanıt kanalları:** a/b/c kanalları tek-IV ailesinden
tam durumla üretildi; kanal seçicinin kuyruk-delta hücresinin bit-0'ı olduğu
kesfedildi. Motor 14 düzeltmeyle (bsr, SHLD/SHRD QEMU bayrak modeli, 16-bit
özellikler) Unicorn 2.1.4 ile hizalandı. Okuma kanıtı 193.770/193.770
(miss=0), imaj-okuma 175.452/175.452 — beş canlı kopyaya karşı insn-düzeyi
birebirlik. SING çatlağının ≥4-bayt/yapısal sınıfta olduğu MITM taramalarıyla
 dışlandı (beklenen tesadüf 122 ↔ gözlenen 120).

**V388 — Mini-host 43 senaryo:** kalan ~516 tembel ismin canlı izlenemezliği
dört hipotez sınıfıyla kesin olumsuz kapatıldı; δ-boru mekanizması çözüldü:
`δ = T_site([ESI] ⊕ EBX) → EBX ⊕= δ; EBP += δ; jmp EBP` — verdict sabiti
0x5c454bb9'ın borunun ARA DEĞERİ olduğu ortaya çıktı.

## DÖNEM 3 — Statik Devirt Tamamlanıyor (V389–V399)

**V389:** site→boru tarayıcısı 2.822 statik dispatch sitesi (MOB) çıkardı;
**462/462 statik boru ≡ ring borusu; 1.096/1.096 δ statik üretildi (%100)**.
.retarD1 statik ≡ runtime: %99,998 bayt.

**V390–V391:** motor'suz SafVM (93'lük kesintisiz seri; k := esi köprüsü;
K=0 kuyruk kuralı); el-sıkışma hash algoritması çözüldü (SBOX-CRC yuvarlanan
hash, 1652/1652); yöntemler SING'e devredildi (2.106 dispatch + 1.283
mutasyon — Y167 aile-devri kanıtı).

**V392–V393 — MOB %100:** SING app-check'in **hash-as-key** tasarımı
deşifre oldu (sentinel cmp = çıktı-obfuscation); SEED avı 2.837 adayla
tükendi: ikinci tablo/SEED yok. **MOB'un elde-edilebilir bilgiye %100'e
ulaştığı** ve koruma sınıfının ULTRA (Virtualization+Mutation) olduğu ilan
edildi.

**V394–V399 — Kapalı formüller:** 6 mesajlık statik şifreli envanter SING↔MOB
6/6 birebir çözüldü; **aile mesaj şifresi: pt[m+1] = XNOR(ct[m], NOT((ROL(SEED,m+1)&0xFFFF)+(m+1)))**
— üç boru hattı (isim-KDF, mesaj şifresi, b-seçici) TEK sabitte (SEED)
birleşti. MOB koşusunun ~%88'inin zincirli S-box dosya-bütünlük özeti
olduğu, .retard0'ın uyku ikiz-katmanı olduğu (gerçek akış-rezervi 536 KB)
kanıtlandı. TotalGuided.md + Algo.md teslim edildi.

## DÖNEM 4 — Komut/Üretici Çözümü (V400–V435)

**V400–V404:** "Anahtarlı-CRC" yanılsaması 4 makinede 256/256 kanıtla çöktü —
tümü düz CRC-32. Zehir doğum denklemi `zehir = EBX ⊕ (rol2([slot] ⊕ EBX) + 1)`
çözüldü; **tek-slot yama teoremi** (slot değeri ANAHTAR-XOR + İMLEÇ-ADD çifte
görevli → içerik yamasıyla geçiş yapısal imkânsız). Verdict anahtarının
**F(dosya baytları)** olduğu 4 fark-koşusuyla mühürlendi — çevre hipotezi öldü.

**V405–V412 — SVM deşifresi:** üçlü-çözücü {LLA, GMHA, GPA} canlı %100
(MOB 521+521+53; SING 1.172+1.172+118); 200 "anahtar tablosunun" maskeli TEK
CRC-32 master olduğu (S[0]-kanunu); SVM (bayt,dword) dili 17 formül ailesiyle
tam çözüldü; **VERİ-BAĞIMLI KARAR DALI YOK** — karar hesaplanan değerin
kendisinde (dispatch). MOB'un doğal bitişi #128.178.817 ile ilk kez uçtan
uca koştu; M2/M3 kontrollerinin geçtiği kanıtlandı (CRC + ikinin-tümleyeni
= 0).

**V413–V427 — Öz-checksum yasası:** 197 bölge · yürüyüş semantiği
mikro-temelde çözüldü (T[i] = MASTER[i] ⊕ 0x23824eda, 256/256; iz-prova
3.494.659 adım 0 uyumsuzluk); **konum denklemi: commit = yürüyüş-başı +
16×boyut + 5** (37/37 TAM SIFIR FARK); bölge sayısı her koşuda önceden
hesaplanarak 147'ye kadar büyüdü — hep birebir. Bölge programının imajda
tablo olmadığı, VM bytecode'un her bölge sonrası sonrakini ÜRETTİĞİ keşfedildi.

**V431–V435 — Üretici (GAP) çözümü:** 5-imza yaşamdöngüsü (EAX_kolu → ECX_kolu
→ RVA → CRC → TABAN); **ÜÇLÜ KOL YASASI (De Morgan): EAX=A&B, ECX=~A&~B,
RVA=A⊕B, TABAN=0x10000000|(A⊕B)**; A-çizelgesi ikiliye gömülü (12-bayt
girdiler); B = XNOR(u,v); **ilk koşu-öncesi TABAN öngörüsü** (b148) birebir
tuttu. Yürüyüş b197'de tasarımsal sınırında bitti (81 blokluk zincir; ~320
çizelge girişi ölü kapasite kanıtı).

## DÖNEM 5 — Verdikt + Mesaj Fabrikası (V436–V459)

**V436–V443:** w=‾(P|Q) üretim sitesi, P⊥Q bölüşümü (‾w=P+Q), **Q = gövde &
‾in1** ve **gövde = Q|δ** kapalı formülleri; +39.494 zincir kanunu kırıldı →
yeni faz: stack-VM.

**V444–V445 — Verdikt olayı:** MessageBoxW yakalandı ve İKİ koşuda AYNI
talimanda tekrarladı — bütünlük kapısı uçtan-uca DETERMİNİSTİK.

**V446–V448 — Stack-VM çözümü:** hesaplanmış dispatch (0 mutlak atlama);
CFB-geri-beslemeli handler şablonu; **tam periyot: 126 tur × 238 handler,
tur süresi 32.730 SABİT** — veri-bağımsız program; 0x44c220fe'nin DECOY
olduğu çift-karşılaştırma deseniyle elendi.

**V449–V454 — Mesaj fabrikası:** 126 tur = 126 karakter; üretim-depolama-çıktı
hücre zinciri (0x2f705c #9 → 0x2f711c+2t ızgarası → LPCWSTR); imgdump 3×
sıfır-farkla kendi-kendini-değiştiren kod elendi; **char = (~A)|(~B)** pay
mimarisi; t-rotasyon şifresi (rcl ax,cl); indeks tiyatrosu (ALU(0x99,0xc0)=12
— 126/126); **79-mnemonic mikro-emülatör 743.586 adımı bağımsız yürüttü,
oracle 5.901/5.901** → SING 100,0.

**V455–V459:** kampanya 2-shard paralel; en sert sandbox geri-dönüşümleri
sha-kanıtlı kurtarmayla sıfır kayıpla atlatıldı (determinizm 8 kanıt);
429 kıstımının sandbox egress katmanı (nginx) olduğu teşhis edildi (Y450);
MOB mesaj makinesinin 17/17 yazma kanalı kimliklendi.

## DÖNEM 6 — Araçlaşma ve Aile-Dışı (V460–V477)

**V460–V465:** açık kanallar #1/#11 (VM kontrol sözcükleri — gizli durum
YOK); L2 sözlük 41/41 tam döküm; **faz(t)=0x83|(b2<<2)|(b4<<4) kapalı
formül 126/126**; VM kontrol sözcükleri (t, karakter)'in saf izdüşümü.

**V466–V468 — Monorepo + tek-komut araç:** KAPASITE_ENVANTERI (12 bileşen
EVET) → tespitçi 7/7 → **DEV_PROJECT_GUIDE.md + vmp394 paketi v0.1.0**:
5-adım reçete (Y16/Y22), malzemeleştirme kuralı (rsz=akış uzunluğu, sıralı
append, EP dokunulmaz), altın sha256 BAYT-ÖZDEŞ yeniden-inşa 2/2, OEP 32/32,
27/27 test. Y17 çapa hatası düzeltildi (enc[0]=pt[0]^key[0] → tam ofset
taraması) ve **kısa-kayıt belirsizlik teoremi** kanıtlandı (<24 baytlık tüm
kayıtlar key[1]'in altı bitini temelden belirsiz bırakır).

**V469–V470 — Tohum + kapsül:** dispatch-site taraması izsiz yeniden-türetildi
(MOB 2.970 / SING 1.997 — bant ±%5,2 gerekçeli); x86mini sıfır-bağımlılık
çözücü (%99,5 capstone paritesi); karşı-üretim kapsülü 5 ayar × 7 halka TAM —
**66 yeşil testin gizlediği İKİ ölü-yol hatasını ilk koşuşta yakaladı**
(hiç koşmayan yol = kanıtlanmamış yol dersi).

**V471–V472 — Aile-dışı genelleme:** kullanıcının IMGUIM çifti (paketli+özgün)
projede İLK KEZ tam doğrulama fırsatı verdi: .text %99,5, veri bölümleri
bayt-özdeş, CRT 32/32; EXE-OEP yolu (e8??e9??cccc) kapatıldı; BL_07/BL_08
yöntem katalogları (Y13/Y14/Y15/Y31/Y32/Y73).

**V473–V475 — Aşama H:** IMGUIM 408 ff-koçanı + IAT geri-yazımı → **.text
752128/752128 BAYT-ÖZDEŞ**; SING2 5. örnek (tespit 5/5, 4 akış, OEP 0xc81a0,
tohum 2.719); decoy-yama yapısı (Ö56: pushfd; add [esp+4],imm32 dönüş-adresi
yamar); sıfır-bağımlılık x86 emülatör + belirsizlik-izli ÇATAL arama
(deterministik terminal 14/14 tekil küme); yöntem kataloğu 445/445 makine-
denetlenebilir kapatıldı (yontem_endeksi.yaml).

**V476–V477 — H4-2a/b KAPANIŞI:** .idata yapı-haritası; kopyasız FULLUNPACK
(Y458); .rdata metadata-sıyırma kimliklendirilmesi (Y457: DEBUG/PDB · TLS ·
safe-SEH — 100+ raporda gözden kaçan fark, DataDirectory KİMLİĞİYLE okunur);
**.Okv çözümleyici tablosunun statik kırığı**: deterministik okuma kestirimi
(Y459) → koçan-tablo paylaşım kanunu (Y460: aynı API = aynı T = aynı V) →
kayıt dizisi (Y462) → **konumsal-XOR isim şifresi (Y463)** → çapa-oylamalı
referanssız K önyüklemesi (Y464) → e8-atıf düzeltmesi (Y466: ±16 pencere
87/257 stub'ı komşuya atıyordu — hata ölçümdeymiş). **Koçan↔API ad bağlaması
%94,5 referanssız / %99,5 tam-K; FULLUNPACK v2 .text farkı 2284→53 bayt.**
GOD_SSS_TIER_REHBERI.md (dört-a tanımı · M1-M12 ~%94).

## DÖNEM 7 — TEK PROJE (bu tur, v0.6.0)

Kullanıcı talimatı: *"Tek klasör proje yok mu? Project.py'ye bastığımda
vXXX klasöründeki tohum.py'i kullanıyım diye saçmalık mı olur?"* — doğruydu:
V476/V477 halkası yalnız scripts/ betiklerinde yaşıyordu.

**Yapılanlar:**
1. **asama_okv.py** — V476/V477 zincirinin genelleştirilmiş paket portu
   (kayıt dizisi + K önyüklemesi + import tablosu + FULLUNPACK v1/v2).
   Sabit kodlanmış hiçbir yol/yok; bölümler yapısal kurallarla bulunur.
2. **Beraberlik çözücü** — çapa-oylamasındaki eşit-oy konumları (IMGUIM
   konum 30: 18-18 beraberlik) artık tam-geçerli-çözüm sayısıyla
   deterministik ayırt edilir. V477 koşusu set-yineleme sırası şansıyla
   doğru değeri bulmuştu; TEK PROJE kurala bağladı.
3. **izleme.py** — İzleme-6 + λ=3,0 protokolü pakette (K9/K10: salt-okur;
   hit gelirse hazır komut + tek insan onayı; otomatik restart YOK).
4. **Project.py** — tek giriş noktası; okv aşaması CLI'ya eklendi
   (asla hata üretmez — K13 yumuşak mod).
5. Test 134 → **154** (sentetik OKV fikstürü + IMGUIM altın K + aile
   envanteri). knowledge/okv.yaml YENİ.

**Entegrasyon kanıtı:** `Project.py unpack ImguimDemo.vmp.exe --stage okv
--referans ImguimDemo.exe` → **FULLUNPACK_v2.exe sha256 = 5fcef2e2…dae7a —
V477 betik zinciri üretimiyle BAYT-ÖZDEŞ**. Tek komut, aynı çıktı.

**Ö79 KEŞFİ (entegrasyonun anında ödülü):** OKV kayıt dizisi + konumsal-XOR
isim şifresi **AİLE-GENELİ** import korumasıymış — V477 yalnız IMGUIM'de
denemişti. TEK PROJE'deki tek-komut hat 4/4 örnekte referanssız çalıştı:

| Örnek | Kayıt | K boyut | Referanssız dll!api | Bağımsız teyit |
|-------|-------|---------|---------------------|----------------|
| MOB | 408 | 31 | 298 | PathStripPathA (V390 mini-IAT) |
| SING | 472 | 34 | 308 | d3dx9_43 (V376 modül envanteri) |
| SING2 | 411 | 35 | 351 | d3dx9_43 (V473 soy analizi) |
| IMGUIM | 1031 | 35 | 262 | FULLUNPACK_v2 bayt-özdeş |

Kural mühürlendi: **K dosya-başına özgüdür ama önyükleme zinciri her
örnekte çalışır (Y167 aile-devri).**

---

## KEŞFEDİLEN MATEMATİK — FORMÜL ENVANTERİ

| # | Formül | Keşif | Yaşadığı yer |
|---|--------|-------|--------------|
| 1 | Bütünlük hash'i = düz CRC-32 (SBOX=tab⊕K, ^K kendini iptal eder) | V374/V400 | knowledge/lzma.yaml · Yontemler.md Y51 |
| 2 | `dec[i] = ((rol32(SEED,i%32)&0xFF)+i) ^ enc[i]` (isim-KDF) | V376 | knowledge/import.yaml · Y17 |
| 3 | `δ = boru_site([akış] ⊕ k)`; `EBX ⊕= δ; EBP += δ; jmp EBP` | V379/V389 | asama_tohum.py · Y100/Y158 |
| 4 | Verdict: `transform(w,k)=~rol1((w^k)−0x4b994f98)`; k = 0x10615fe0 ⊕ XOR(361 δ) | V375/V414 | Y76/Y281 (arşiv) |
| 5 | Zehir doğumu: `EBX ⊕ (rol2([slot]⊕EBX)+1)` | V401 | Y205 (arşiv) |
| 6 | El-sıkışma hash: `h=(h>>8)^SBOX[(b^h)&0xFF]^SBOX[0]` | V391 | Y166 (arşiv) |
| 7 | Mesaj şifresi: `pt[m+1]=XNOR(ct[m], NOT((ROL(SEED,m+1)&0xFFFF)+(m+1)))` | V397/V398 | Y117/Y192 (arşiv) |
| 8 | Yürüyüş semantiği: `crc=(crc>>8)^T[(b^crc)&0xff]^K`; T=MASTER⊕K | V425 | Y361 (arşiv) |
| 9 | Konum denklemi: `commit = yürüyüş-başı + 16×boyut + 5` | V426 | Y362 (arşiv) |
| 10 | Üçlü kol yasası: `EAX=A&B · ECX=~A&~B · RVA=A⊕B · TABAN=0x10000000|(A⊕B)` | V433 | Y395 (arşiv) |
| 11 | B-payı: `B=Y⊕(w⊕ROL(w,7))`; `w=~(P|Q)`; `P⊥Q ⇒ ~w=P+Q`; `Q=gövde&~in1`; `gövde=Q|δ` | V436–V443 | Y405–Y420 (arşiv) |
| 12 | Faz makinesi: `faz(t)=0x83|(b2<<2)|(b4<<4)`; `b4=(t mod 8 ∈ {1..5})` | V465 | v465_vm_durum_makinesi (arşiv) |
| 13 | Karakter payı: `char = (~A)|(~B)`; t-sayacı hücresi [0x2f705c]=t | V453 | Y445/Y446 (arşiv) |
| 14 | Y17 import şifresi: `enc[i]=pt[i]^uint8(rotl32(key,i)+i)` — 4-dilim key türetme (yanlış-pozitif < 10⁻⁶⁰) | V334/V468 | vmp394/asama_import.py |
| 15 | Kısa-kayıt belirsizlik teoremi: <24 baytlık tüm kayıtlar key[1]'in 6 bitini temelden belirsiz bırakır | V468 | doc/BL_03 · Ö15 |
| 16 | LZMA 5-adım reçete: props 5D 00 00 00 01 · PACKER_INFO Src=RVA · FORMAT_RAW dict 1<<24 lc3 lp0 pb2 | V468 | vmp394/asama_lzma.py · Y16/Y22 |
| 17 | Malzemeleştirme: rsz=len(akış) · sıralı append · EP dokunulmaz (yalnız 8 alan değişir) | V468 | vmp394/asama_bolum.py · Y32/Y33 |
| 18 | OKV isim şifresi: `isim-blob[j] = isim[j] ⊕ K[j]` (konumsal XOR, dosya-başı sabit K) | V477 | **vmp394/asama_okv.py** · Y463 |
| 19 | K önyüklemesi: ≥2-farklı-isim × ≥2-farklı-blob çapraz destek → oy → istatistiksel kuyruk (tüm-geçerli) | V477 | **vmp394/asama_okv.py** · Y464/Y465 |
| 20 | e8-atıf kuralı: koçan e8'i ff-konumunun +1'inde (push+call) | V477 | knowledge/okv.yaml · Y466 |
| 21 | Poisson kampanya modeli: λ=3,0×kapsam · P(0)=e^(−λ) | V455 | vmp394/izleme.py |

## HATA DÜZELTME DİSİPLİNİ — ÖĞRENİLEN DERSLER

Projenin en değerli alışkanlığı, kendi hatalarını İSİMLENDİRİP düzeltmesi oldu
(V377'nin 12 maddelik geriye-dönük hata taramasından V477'nin e8-atıf
düzeltmesine):

| Hata | Nasıl yakalandı | Ders |
|------|-----------------|------|
| "LZMA %0 statik" | UNPACKED bölümlerinin birebirliği yeniden ölçülünce | eski rapor hataları da arşivlenir, düzeltilir |
| Y61 "thunk tablosu" | CFG-Guard ayrımı yapılmadan | isim benzerliği kanıt değildir |
| ZFPF/ZFACC bypass umudu | OK yolu hash-türetilmiş veriyle çalışıyor | flag-zorlama ≠ veri-doğrulama |
| ε-MITM yetersizliği | pozitif kontrol tek hit vermedi | tarayıcı her zaman pozitif-kontrollü yazılır |
| "1.492 yazma farkı" | API-emülasyon sınıfı sanıldı → ring-buffer sınırı çıktı | ölçüm kapları da ölçülür |
| Ham/RVA ofset karışıklığı | decode sessizce boş döndü | aşama dönüşümü AÇIK yapar, boş çıktı hata sayılır (katı mod) |
| Ö22: Mod-B KB yolu yanlış | kapsülün Ayar C'si KeyError ile | hiç koşmayan yol = kanıtlanmamış yol |
| Ö60: anatomi ham-yanlış-ofset | VM bölümü rsz=0 → baytlar decode akıştan okunur | bölüm kaynağını (ham/decode) her zaman sor |
| Y466: e8-atıf ±16 penceresi | düzeltilmiş referansla %65,7→%99,5 | atıf pencereleri komşu hedeflerden çalmaz doğrulanmalı |
| Konum-30 K beraberliği (18-18) | TEK PROJE turunda — deterministik çözücü kurala bağlandı | set-sırası şansı kurala dönüştürülür |

**Kalıcı yapısal sınırlar (kanıtlanmış):** (1) host/enjektör bağlamı bu
kopyalarda fiziksel olarak yok — el-sıkışma tek-yönlü; (2) SING app-check
farkı ≥4-bayt/yapısal sınıfta (orijinal .UzA0 gerekir — hash-as-key); (3)
MOB verdict tek-yazmaç yamasıyla geçer ama OK yolu host'a devirle biter;
(4) her yeni örnekte VM VERİSİ (adres/SEED/akış) baştan çıkarılır — yöntem
transferi anında, veri çıkarma saatler (Y167).

---
*Bu belge download/DURUM_RAPORLARI/ içindeki 100 raporun damıtımıdır;
her sayı orijinal raporunda kanıtıyla yaşar. Tek gerçeğin üç yüzü:
doc/ (neden) · knowledge/ (ne) · vmp394/ (nasıl).*


## DÖNEM 8 — H4-2c: ÇALIŞTIRILABİLİRLİK (V478-V479, 2026-12-11)

TEK PROJE kurulumu (V478: 100 raporluk tam arşiv taraması → GELISIM_TARIHI
+ KALAN_ISLER + KAYNAK_HARITASI; V476/V477 zinciri asama_okv.py olarak
paketleşti; Ö79: OKV kırığı aile-geneli) → **V479 AŞAMA İDATA**: FULLUNPACK
yükleyicide açılsın — K-kuyruk sözlük-düzeltmesi (Y467: K 35→43 B; uzun
CRT isimleri bilinen-düzmetin oylamasıyla çözüldü), IAT yuva keşfi çift-yolu
(Y468: 168/168), ASCII-betik grup eşleme (Y469), şifresiz-yuva boşluk
yerleştirme (Y470: VMP'in sanallaştırmadığı API'lerin yuvaları şifresiz
kalır — koruyucunun yaptığıyla yapmadığı arasındaki bilgi), TLS (Y471),
çerez (Y472), taşma koruması (Y473). Sonuç: .idata 163/168 referanssız ·
168/168 %100 kabul · test 146→163 · katalog 457→464 · ağırlıklı genel
~%94→~%95. Ders: "kalan 5 isim" koruyucunun isim-TABLOSU şifresine bağlı —
düzmetin OFT çapaları (5 adet) kırımın bilinen-düzmetin kapısıdır (V480).

## DÖNEM 9 — Y474 SEMANTİK + STRING ŞİFRESİ KEŞFİ (V480, 2026-12-11)

İki cephe: (1) **Y474 çağrı-bağlam semantiği** — "kalan 5 isim" sorusunu
şifre kırmadan çözen yöntem: ismin KANITI çağrı bölgesinde yaşar
(_wassert: UTF-16 ImGui assert stringleri 'DrawList == &DrawListInst' +
imgui_sdk derleme yolu; _purecall: .rdata vftable işaretçisi; fclose:
fflush→fclose aynı-FILE* ikilisi). OFT şifresi per-koçan VM aritmetiği
(LCG/afin/ikame/yerleşim elendi) — ama Y474 kilidi aşar: isim türetmede
yapı→sözlük→referans→**çağrı-bağlam** dördüncü kanal. (2) **Singularity
.data string şifresi**: 70 menü tablosu (01-xx-00 imza), 0x01=ayraç,
8-bayt anahtar döngüsü (dolgu-koşusu faz kanıtı), Metin2 cheat sözlüğü
(.rdata düzmetin) — VM anahtar türetmesi açık (yol haritası 4 adım).
Katalog 464→465 · ağırlıklı ~%95→~%95,5 · MVP eşiği sürüyor.
