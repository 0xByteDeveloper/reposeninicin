# DURUM RAPORU V414 — HÜKÜM KAYNAĞI KAPANDI (YÜRÜYÜŞ+MOTOR3+ZİNCİR TEK İZDE) · BYPASS ÇALIŞTI: "File corrupted!" YOK, OK-YOLU 0x042bb869 EL-SIKIŞMASINA İNDİ · PARAM TABLOSU = BÖLGE-GEÇİŞ PROGRAMI (+20.697 DÜZENLİLİĞİ 196/196)

**Tarih:** 6 Aralık 2026 · **Önceki:** V413 (GitHub 38c6fb2..7c45fb7)
**Hedef (kullanıcı V414 önerisi):** (1) k5 izinden VM adım dizisi → hüküm
karşılaştırması kimliği → bypass noktası; (2) bypass — tutarlı-durum üretimi
(Y59 dersi); (3) param tablosu [0x10741180+) kayıt-çözümü → 197 bölgenin statik
üretimi; (4) SING kapı-öncesi karar zinciri (NtRaiseHardError'ı besleyen yuva);
(5) orijinal dosya insan-oturumu (Joe 1413717).
**Talimat:** "full devam + neresi eksikse nereler geliştirilmeliyse ne
yapılması gerekiyorsa devam".

---

## ÖZET

Beş koşu (k1 hüküm-penceresi tam izi + k2 param-tablosu fetch izi + s3 SING
kapı-öncesi izi + k4 Δk-bypass + s4 SING-bypass aynası — ÇALIŞTI) + statik
dalgalar. Turun başlıkları:

**(A) HÜKÜM KAYNAĞI TAM KAPANDI (Görev 1) — yürüyüş, motor ve zincir TEK izde
birebir:** v414k1 tam-yazmaç izi (#128.05M-#128.14M, 91.565 satır) hüküm
makinesinin tamamını yakaladı:
- **YÜRÜYÜŞ:** reset `mov ebx,esi` @0x10bb2276 #128,056,235 (EBX←akış-tepe
  0x10615fe0) → **360 saf-XOR** güncellemesi (xor ebx,eax×160 · xor bl,cl×98 ·
  xor ebx,ecx×63 · xor ebx,edx×37 + 2 bayt değişkeni). Anahtar-malzeme akışı
  [0x10615b63, 0x10615fe0) 5-bayt (bayt,dword) kayıtlarıyla yukarı-aşağı
  yürünür (EA deltaları: -4×255, -1×99). **Formül kanıtlandı: k =
  0x10615fe0 ⊕ XOR(361 delta) = 0xf3faa6e0 BİREBİR.**
- **MOTOR_3 (hash2):** CRC-32(init=0, final-NOT) [0x10719ff1, +1653) =
  0x28381adf → [0x2f7104] — UNPACKED statik baytlarıyla birebir.
- **HÜKÜM ZİNCİRİ (#128,096,440-463):** `mov ecx,[esi]` (w=0xe4af1223) →
  `xor ecx,ebx` (w⊕k=0x1755b4c3) → sub 0x4b994f98 → rol1 → not →
  **0x688735a8** vs **SAHTE cmp 0x5c454bb9** (bayraklar neg ile ölü — Y55) →
  neg → +0x68d63ccd → not → dec → **xor ebx,ecx** (anahtar evrimi) +
  **add ebp,ecx** (GERÇEK tüketim: VIP iniş seçimi) → `jmp ebp` →
  **0x106da258 (FAIL iniş)** → corrupted yolu → LoadLibraryA(user32) →
  MessageBoxW.
- **w = STATİK dosya sabiti** ([0x10615b63]=0xe4af1223 UNPACKED'ten okundu) →
  sapma %100 anahtarda: **Δk=0x8a231d78 = çatlak imzası.** Anahtar-malzeme
  akışı bölge-136 [0x1060f327, 0x1061a307) içinde — bölge CRC'si gömülü
  beklentiyle eşleşiyor → **çatlak yeniden-imzalı; yalnız derleme-zamanı
  anahtar takvimi yakalar.**

**(B) BYPASS ÇALIŞTI (Görev 2, k4) — tutarlı-durum üretimi uçtan uca:**
REGPATCH `EBX ^= 0x8a231d78 @#128,066,700` (güvenli pencere
[128,066,654, 128,096,460): EBX'e dokunan YALNIZ hüküm xor'u — keylog'la
yeniden kanıt):
- Hüküm fetch'inde **EBX=0x79d9bb98 (tasarım anahtarı)**;
- cmp'de **ECX=0x5c454bb9 TAM DEĞER — doğal geçiş** (zorlama değil);
- İniş: EBP=0x10bca97f + delta **0xf36f0eea** = **0x042bb869 HOST
  EL-SIKIŞMASI**; anahtar evrimi 0x8ab6b572 (tasarım değeri).
- **"File corrupted!" MESAJI HİÇ OLMADI** — koşu #128,102,513'te mesajsız
  bitti. Y59'un "tutarlı-durum" dersi tek 32-bit yamayla kanıtlandı.

**(C) POST-EL-SIKIŞMA (k4) — DLL-dışı yapısal tavan DOĞRUDAN GÖZLEM:** El-sıkışma
0x042bb869'daki minihost ret'i yığın tepe [0x2f705c]=**NULL**'ı çekti → EIP=0 →
6.022 talimat sıfır-bellek kayması (add [eax],al; EIP 0x0→0x2f6c) →
FETCH-UNMAPPED 0x3000. Yorum: **OK-yolu DLL'den tek-yönlü çıkış** — gerçek
süreçte 0x042bb869 host/enjektör EXE bölgesidir (0x400000+0x2bb869). Y157'nin
protokol eliminasyonu (dönüş-yok + zincir-devamsızlık) artık izle teyitli:
**payload aktivasyonu host EXE'nin taze VM bağlamını gerektirir.**

**(D) PARAM TABLOSU DÜZELTMESİ (Görev 3, k2) — 400B = SABİT BÖLGE-GEÇİŞ
PROGRAMI:** 27.885 okuma (17.114 dword + 10.151 bayt):
- Tablo [0x10741180, 0x10741310) = **80 kayıt × 5 bayt** (dword@X + bayt@X+4;
  ardışıklık hatası 0);
- **196/196 bölgede crc_write(bölge-N)'den TAM +20.697 talimat sonra yürüyüş**
  (bölge-N+1 hazırlığı); 200 yürüyüş = 1 init (tam 400 okuma) + 198 geçiş +
  final;
- Yürüyüş giriş durumu 198 kez ÖZDEŞ (EBX=imleç 0x10741184, ESI=0x10753097)
  → **tablo parametre dizisi DEĞİL — SABİT dispatch programı**; bölge
  parametreleri yürüyüş-sonrası ~16.9k-talimatlık makinede VM-yuva durumundan
  hesaplanıyor (taban düz-metin 0/197 korunur). V413 hipotezi düzeltildi.
- **İlk kaydın tam decode'u:** D=0xf1307141 → `xor ecx,ebx` (**anahtar =
  imlecin kendisi 0x10741184!**) → ror1 → sub 0x31b03663 → bswap → dec →
  delta 0xfff9f1bd → anahtar evrimi (xor ebx,delta) + VIP dispatch
  (add esi,delta; jmp esi: 0x10753097→0x106f2254). Baskın boru ailesi (kayıt
  2-11): `^ebx → +0x43cb2bf6 → rol1 → inc`. VIP zinciri karşılaştırma-okuma
  sitelerinden (0x105f1b25!) geçiyor — program geçişin karşılaştırma
  okumalarını da sürüyor. Statik üretim yolu: v380 motoru (%100 üretim) +
  bu yapısal çözüm.

**(E) SING KAPI-ÖNCESİ ANATOMİ (Görev 4, s3) — MOB aynası kendi diyalektinde:**
SING hüküm anahtarı **0x8128c1fc** @#141,307,683'te oluşur (`xor bl,cl`),
kullanım #141,307,692 (`xor edx,ebx`). Fetch: `mov edx,[esi]` ESI=0x1070ec39,
D=0x328c1d26; boru: D⊕k=0xb3a4dcda → +0x3e3939ae → ^0x1c005f1f → +0x69c66569
→ **rol24** → delta. Doğal delta **0x0057a4af** → iniş 0x105229b9+0x0057a4af =
**0x10a9ce68 (FAIL)** → 78 talimat → **NtRaiseHardError(0x50000018)
@#141,307,785** (arg makinesi: sayaçlar EAX 6→0 / EBX 4→0, durum
0x50000018, KSD 0x7ffe0300, ntdll 0x77c166b2). Tasarım: k=**0x0702c7c1**
(**Δk_sing=0x862a063d**) → delta 0xf3d98eb0 → iniş **0x042bb869** — v403s
öngörüsü matematiksel olarak yeniden türetildi; s4 koşusuyla AMPİRİK TEYİTLİ: EBX 0x8128c1fc→0x0702c7c1; **el-sıkışma
0x042bb869 @#141,307,707** (v403s öngörüsü adres+talimat-no BİREBİR);
**NtRaiseHardError HİÇ OLMADI**; post-el-sıkışma: ret→0x2f78e0 (yığın)→SEH
handler 0x101d51a0→1,67M talimat devam→INSN_INVALID 0x2f7fb4; API çağrısı yok —
SING için de DLL-dışı tavan kanıtlı.

**(F) İZ FORMAT DÜZELTMESİ + DETERMİNİZM 5. KEZ:** Emülatör kaynağı kanıtladı:
tamiz sütunları (insn, eip, eax, ebx, ecx, edx, esi, edi, **ESP, EBP**) —
v413_6a'nın p[8]='ebp'/p[9]='esp' etiketlemesi TERSDİ. V413'ün "ESP=akış
imleci" bulgusu aslında **EBP=VIP/akış imleci** (hüküm anında EBP=0x10bca97f —
EIPS çapraz kanıtı); "EBP=VM yığın" aslında ESP=gerçek yığın. Fiziksel olgular
aynı, etiketler düzeltildi. Determinizm: MOB doğal bitiş **#128,178,817 5. kez
birebir**; SING kapı #141,307,785 birebir (v412s3=v414s3).

**(G) ORİJİNAL DOSYA (Görev 5):** Joe Sandbox 1413717 → **5. kez 403** (curl bu
tur). İnsan-oturumu zorunluluğu sürüyor. NOT: Δk bayt-atfüzyonu artık
oturumdan bağımsız hazırlanabilir — yürüyüşün tam kaydı (361 delta + fetch
EA/değerleri, v414_1b) tam-bilgili MITM için hazır (Y103 tek-bayt dışlaması +
Y147 ≥2-bayt sınıfının üstüne).

---

## KANIT TABLOSU

| Test | Sonuç |
|---|---|
| Yürüyüş formülü k=0x10615fe0⊕XOR(361 delta) | **= 0xf3faa6e0 BİREBİR** (keylog simülasyonu) |
| Yürüyüş yazan-talimatlar | 360 saf-XOR (ebP/eax×160, bl/cl×98, ebx/ecx×63, ebx/edx×37, +2) |
| Anahtar-akışı yürüyüş yönü | AŞAĞI; 5-bayt kayıt (EA -4×255, -1×99); 360/361 fetch akıştan |
| Motor_3 statik doğrulama | CRC-32(init=0,final-NOT)[0x10719ff1,+1653)=**0x28381adf** birebir |
| Hüküm sözcüğü w | **[0x10615b63]=0xe4af1223 statik** (UNPACKED) — w tasarım sabiti |
| Hüküm değeri @cmp (doğal koşu) | **0x688735a8** ≠ 0x5c454bb9 (fail) — bayraklar ölü (sahte cmp) |
| FAIL iniş (doğal) | **0x106da258** (imaj içi; Y156 "doğal VIP" tahmini birebir) |
| Bypass: k@verdict | **0x79d9bb98** (tasarım) — EBX^=Δk @#128,066,700 |
| Bypass: ECX@cmp | **0x5c454bb9 TAM** — doğal geçiş |
| Bypass: iniş | **0x042bb869 el-sıkışma** (delta 0xf36f0eea + tasarım anahtar 0x8ab6b572) |
| Bypass: mesaj | **"File corrupted!" YOK** — koşu-sonu olayı mesajsız #128,102,513 |
| Post-el-sıkışma | ret→**NULL**→sıfır-kayma 6.022× add [eax],al→FETCH 0x3000 — tek-yönlü çıkış |
| Param tablosu yapı | 80×5B kayıt · 27.885 okuma · ardışıklık hatası 0 |
| Geçiş düzenliliği | **crc_write→+20.697→yürüyüş: 196/196 birebir** |
| Geçiş yürüyüşü giriş durumu | 198 kez ÖZDEŞ (EBX=0x10741184=imleç, ESI=0x10753097) |
| İlk kayıt decode | ^imleç→ror1→sub 0x31b03663→bswap→dec→0xfff9f1bd (delta) |
| Baskın boru ailesi | ^ebx→+0x43cb2bf6→rol1→inc (kayıt 2-11) |
| SING k@verdict / tasarım | 0x8128c1fc / **0x0702c7c1** (Δk_sing=0x862a063d matematiksel teyit) |
| SING doğal iniş | **0x10a9ce68** → 78 talimat → NtRaiseHardError @#141,307,785 |
| SING tasarım iniş | 0x105229b9+0xf3d98eb0 = **0x042bb869** @#141,307,707 (s4 ampirik — v403s öngörüsü birebir) |
| SING bypass: mesaj | **NtRaiseHardError HİÇ OLMADI** — kapı sonrası 1,67M talimat SEH-devamı, API yok |
| İz sütun sırası | kaynak: ...EDI, **ESP, EBP** — v413_6a etiketleri tersdi (düzeltildi) |
| Determinizm | MOB #128,178,817 **5. kez** · SING kapı #141,307,785 birebir |
| Joe Sandbox 1413717 | **403** (5. kez) |

---

## DÜZELTMELER (bu tur)

1. **"Param tablosu = bölgeler 10-197'nin parametre kaynağı" (V413 Görev 4
   yapısal cevap)** → tablo bir SABİT bölge-geçiş dispatch programıdır (198
   özdeş yürüyüş); bölge parametreleri yürüyüş-sonrası makinede VM-yuva
   durumundan hesaplanıyor. (+20.697 düzenliliği tablonun gerçek rolünü
   kanıtladı.)
2. **"ESP = akış imleci" (V413, tamiz etiketi)** → iz sütunları kaynakta
   ...EDI, ESP, EBP sırasıyla yazılıyor; V413_6a'nın etiketi tersdi. Doğrusu:
   **EBP = VIP/akış imleci** (site-bazlı ESI ile birlikte), ESP = gerçek VM
   yığını.
3. **"Post-OEP payload = bypass'la açılacak kapı arkası" (V412/V413 modeli)** →
   bypass ÇALIŞTI ve kapı açıldı: kapının arkası **host EXE bölgesine tek-yönlü
   çıkış** (NULL dönüş doğrudan izlendi). Payload DLL-içinde bir "oda" değil,
   host+oyun bağlamlı aktivasyon.

---

## TAMAMLANMA ANALİZİ (V413 modeli güncellemesi)

| DLL | V413 | **V414** | Değişim |
|---|---|---|---|
| MOB | %74,6 | **%78,2** | Tetikleyici/hüküm 72→100 · payload 0→10 (tavan kanıtlandı) · statik üretim 45→60 |
| SING | %65,1 | **%67,1** | Tetikleyici 68→95 · payload 0→8 · statik üretim →50 |
| **GENEL (MOB %60 + SING %40)** | %70,0 | **%73,8** | +3,8 — en büyük tek-tur kazanç (hüküm kapanışı) |

**Yapısal tavan notu:** V414 ile DLL-taraflı RE'nin erişilebilir tamamına
ulaşıldı: hüküm kaynağı + bypass + post-el-sıkışma kanıtlandı; payload
aktivasyonu yalnız host EXE (arşivlerde yok) + canlı oyun süreciyle mümkün.
Kalanlar: (1) post-OEP payload ~%18 etkin — host EXE arama (insan-oturumu) /
canlı oyun; (2) Δk bayt-atfüzyonu ~%2 — tam-bilgili MITM (v414_1b verisiyle
hazır); (3) geçiş programı tam devirt ~%2; (4) ~~s4 teyidi~~ TAMAMLANDI — iki DLL de bypass+el-sıkışma+tavan kanıtlı; (5) orijinal dosya
insan-oturumu ~%2. Bileşen tablosu: `v414_tamamlanma_analizi.json`.

---

## TESLİMATLAR

- `DURUM_RAPORU_V414.md` (bu dosya) · `v414_kritik_bulgular.json` (8 bulgu) ·
  `v414_gorev_ciktilari.json` · `v414_tamamlanma_analizi.json`
- Emülatör çıktıları: work/v393 (k1 tamiz 91.565 satır + keylog + EIPS ·
  k2 OKP/OKPREG/IZP 27.885+400k · s3 tamiz 207.785 + keylog · k4 bypass tamiz
  52.513 + EIPS 4 çapa)
- Analiz çıktıları: `v414_1a_hukum_zinciri.json` (zincir+yürüyüş) ·
  `v414_1b_yuruyus_adimlari.json` (361 adım) · `v414_2a_param_ozet.json` ·
  `v414_2b_tablo_programi.json` (86 kayıt) · `v414_3a_sing_kapi.json`
- Betikler: v414_1a/1b (hüküm+yürüyüş) · v414_2a/2b (tablo) · v414_5a/6
  (teslimat) · koşular: v414_kosu_k1/k2/k4/s3/s4.sh
- `Yontemler.md` → **Y281+** · `TotalGuided.md` → V414 bölümü

---

## SIRADAKİ ADIMLAR (V415 ÖNERİSİ)

1. **Δk bayt-atfüzyonu (tam-bilgili MITM):** v414_1b'nin 361 delta + fetch
   EA/değer kaydıyla çatlak aday ailesinin yeniden sayımı (Y103 tek-bayt +
   Y147 ≥2-bayt sınıfları üstüne) → çatlak baytlarının konumları; orijinal
   dosya geldiğinde doğrudan doğrulama.
2. **Geçiş programının tam devirtü:** 80 kaydın tamamının decode'u (kayıt
   başına boru kataloğu) + VIP zinciri + yürüyüş-sonrası parametre üretim
   makinesi → 197 bölgenin tablodan-tamamına statik üretim (v380 motoruyla
   çapraz).
3. **SING bypass ampirik kapanışı (s4):** koşu sonuçlandığında MOB-k4 aynası
   (Δk_sing ile el-sıkışma + NULL dönüş) kayda geçirilir.
4. **Host EXE / orijinal dosya avı (insan-oturumu):** Joe 1413717 +
   metin2resources + elitepvpers/UC/metin2hub — 5. kez 403; operatör
   oturumu gerekiyor. Host EXE bulunursa V388 mini-host sürücüsüyle payload
   senaryoları.
5. **Yöntem kataloğu güncellemesi:** Y281-Y285 (bu turun dersleri) sonrası
   v413_6a sütun düzeltmesinin türev analizlere uygulanması.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
