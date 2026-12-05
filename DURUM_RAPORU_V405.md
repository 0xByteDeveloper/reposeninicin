# DURUM RAPORU V405 — fn2 = SVM YORUMLAYICI (ANAHTAR-ÇİZELGESİ + VM-YIĞINI) · ÜÇLÜ-ÇÖZÜCÜ = {LLA, GMHA, GPA} İMPORT ÜÇLÜSÜ · fn1×521 SÜPÜRME %100 BİREBİR · Orijinal-Dosya Yolları Genişletildi

**Tarih:** 5 Aralık 2026 · **Önceki:** V404 (tohum kanalı elendi + fn1 KDF kodda +
iş-listesi mesaj kuyruğu, commit 6f1e84b)
**Hedef (kullanıcı talimatı — "full devam"):** (1) fn2'nin isim-tablosu
yürüyüşünün algoritması (4.342/9.565 EIP); (2) SING üçlü-çözücülerinin haritası
(0x1058ed7e — isim-bölgesindeki site); (3) orijinal dosya temini (5 belgelenen
kaynak); (4) fn1'i 521 envanter adresiyle çağırma süpürmesi (tembel-isim fazının
canlı doğrulaması).

---

## ÖZET

Üç koşu (v405a/b/b-tekrar — ~28 dk saf x86) + statik dalgalar. Turun dört başlığı:

**(A) fn2 ÇÖZÜLDÜ — SVM YORUMLAYICISININ KENDİSİ (Görev 1):** fn2 (0x106e4c96) bir
veri-gezgini değil, **VM program girişi**: `push 0x6cce46ee; call 0x105590ba` →
prolog **tüm yazmaç bağlamını** (ebx, eflags, eax, edi, edx, esi, ebp, ecx, 0 — 11
push) VM yığına (0x2f6f00-0x2f7100) iter — izdeki 11 yığın yazması el-sıkışma
yazmaçlarıyla BİREBİR. Yorumlayıcı döngüsü ilk kez chunk-düzeyinde yakalandı:
`movzx esi,[eax]` (iş-listesi baytı!) → `xor esi,edx` (yuvarlanan anahtar) →
`mov esi,[esi*4+0x10780a9c]` — **256×4B anahtar-mutasyon sabit tablosu** (handler
adresi değil; görünüşte rastgele dword'lar) → `shr edx,8; xor edx,esi; inc eax;
dec ecx` → dispatch (`push reg;ret`/`jmp edi` gadget'ları). İkinci tablo
0x10b46d28 (ECX-anahtar varyantı) — çoğaltılmış çizelgeler V393'ün "1.346 kopyalı
decoder" ailesiyle örtüşüyor. Durdurma: yığın-sınırı `lea edx,[esp+0x60]; cmp
ebp,edx; ja` (27×/57× alt-döngüler) + sayaç. **Düzeltme:** "isim-tablosu yürüyüşü"
= isim VERİSİ gezintisi DEĞİL — 0x1055xxxx'teki EIP'ler o sayfalara dağılmış
**handler chunk'ları**; iki senaryoda da isim-oku 0. fn2 **API çağırmaz** — saf
hazırlık/kayıt kodu; 12-dword görev kaydını ([0x106e4c6e..0x106e4c9a], EBP
alçalan imleç: 0x46, self, user32.dll, 0xce46ee68, hash2, VM-yığın-ptr, δ,
çalışma-alanı 0x441ae86c, bayraklar) imaja yazar.

**(B) SING ÜÇLÜ-ÇÖZÜCÜ HARİTASI — MİMARİ = İMPORT ÜÇLÜSÜ (Görev 2):** Altı sitenin
(3 MOB + 3 SING) statik zincirleri uçtan uca çözüldü — **her dosyada LLA+GMHA+GPA
üçlüsünden birer tembel-isim çözücüsü**:

| API | MOB | SING | arg/cerceve |
|---|---|---|---|
| **LoadLibraryA** | fn1 0x106c4817 (SEED@0x106c4840) | 0x10b45994 (SEED@0x10b459c4) | EAX · 0x104 |
| **GetModuleHandleA** | 0x10b7fdf3 (SEED@0x10b7fe35) | 0x10b920ba (SEED@0x10b920ea) | EAX · 0x104 |
| **GetProcAddress** | 0x107180bc (SEED@0x107180d9) | 0x1058ed5a (SEED@0x1058ed7e) | YIĞIN [ebp+8]=handle, [ebp+0xc]=isim · 0x114 |

KDF çekirdeği (rol/add/xor, dosya-bazlı SEED) altısında ortak; döngü-kapanışları
statik kanıtlandı (her zincir kendi `jb → SEED` geri-dönüşüne sahip: MOB-LLA
0x1073a1d6, MOB-GMHA 0x105d7074, MOB-GPA 0x10b6e560, SING-LLA 0x10b7bba4,
SING-GMHA 0x10775bf7, SING-GPA 0x10b6f0e7). **V404 düzeltmesi:** "0x10b7fe35
birebir çözücü kopyası" yanlıştı — GMHA çözücüsü (kardeş, kopya değil). GPA
ailesi ebp'yi YENİDEN KULLANAN VM-thunk girişli (kendi prologue'u yok) ve
çıkışı `push handle; push isim; GetProcAddress`. SING fn1-eşdeğeri = 0x10b45994
(TEMİZ 55 8B EC prologue, EAX sözleşmesi, LLA slot 0x105050b8) — SING OK-yolu
iş-listesinin eksik fonksiyon-görevleri artık adres-düzeyinde biliniyor.

**(C) fn1 × 521 SÜPÜRME — 521/521 TAM EŞLEŞME %100 (Görev 4):** Her envanter
adresi EAX ile fn1'e yapay çağrıldı (push_ret=1 — null-gezinti YOK, 128-828
insn/senaryo, 521/521 temiz dönüş) → LoadLibraryA arg0 = **statik çözülen isim +
NUL, BİREBİR, 521/521**. Statik KDF (V376) = canlı davranış (V405) tüm envanterde.
**Yeni mekanizma bulgusu — NUL-sonlandırma:** döngü `xor al,[edi+esi]`'in ZF'inden
`je çıkış` ile **ilk çözülen NUL'da durur** (cmp 0x104 yalnız üst sınır);
tampondaki kuyruk baytları okunmamış YIĞIN verisi (sıfırlar + [232..259] bayat
yığın: 0x10b8b814, 0x2f7b2c...), tablo verisi değil. **Tablo biçimi kanıtlandı:**
her yuva = enc(isim)+enc(NUL) — `enc[slot+uz-1]==ks(uz-1)` **521/521**. Kontrol
(EAX=0 → TEB kaynağı): ilk bayt 0xd6 = ks(0)⊕TEB[0] = 0x62⊕0xb4 ✓ — formül +
null-sayfa-TEB eşlemesi canlı doğrulandı. Gürültü yuvaları ('KkW65'...) da aynı
SEED'le çözülür — gerçek tablo girdileri (ikinci tablo yok bulgusuyla tutarlı).

**(D) ORİJİNAL-DOSYA YOLLARI — YENİ 3 YOL + TAM BELGELEME (Görev 3):** Belgelenen
5 kaynağın tamamı bu kumboxtan otomatik erişime kapalı doğrulandı (elitepvpers
CF-duvarı, unknowncheats tarayıcı-kontrolü, metin2hub CF, 4metin.ro anti-DDoS
"Verificăm că ești om", hepsinde kayıt zorunlu). **Yeni bulgular:** (i)
**singu.space** — SING'in yapımcı markası hâlâ AKTİF ("Singularity — Premium
Gaming Tools", Metin2→Deadlock; ürünler: Advanced DLL Loader, External Python
Loader, STMod/HX Bot/WBot sızıntıları) — Discord-oturumu kapılı; (ii) **lalaker1
bağlantısı** — SING konusu lalaker1.app.v3 konusundan bağlantılı (lalaker1 =
Metin2 hile platformu, kaynak kodu kapalı) — aile-paylaşımlı mimarinin ekosistem
bağlamı; (iii) Wayback Machine: SING konusunun anlık görüntüsü var ama içerik
yok (CF duvarı çekim anında da aktifmiş); 4metin.ro/UC arşivlenmemiş. 4metin.ro
arama-önbelleği MOB'un komut yüzeyini verdi: "/wallhack /hack F6 — multihack,
auto potting, skill bot, /attacksel, attacksel_off".

---

## GÖREV 1 (V405-1) — fn2'NİN ALGORİTMASI: SVM YORUMLAYICI

### 1a. VM prologu — yazmaç-bağlam push'u (canlı birebir)

fn2 girişi: `push 0x6cce46ee; call 0x105590ba`; 0x105590ba gövdesi: `push ebx;
pushfd; push eax; push edi; push edx; push esi; push ebp; push ecx; mov edx,0;
push edx`. İzdeki (TRACEDUMP) ilk 11 yığın yazması: 0x6cce46ee, 0x106e4ca0
(dönüş), 0x8ab6b572 (ebx), 0x17 (eflags), 0x2f7104 (eax), 0x2f7104 (edi),
0x28381adf (edx), 0x10615b63 (esi), 0x106e4c96 (ebp=VIP), 0xf36f0eea (ecx=δ), 0 —
**el-sıkışma yazmaçlarıyla tam örtüşme**.

### 1b. Yorumlayıcı çekirdeği — anahtar-çizelgesi dispatch

```
0x10b77b24: movzx esi, byte ptr [eax]        ; iş-listesi baytından opcode
0x10b77b2a: xor  esi, edx                    ; yuvarlanan anahtarla çöz
0x10b77b2c: and  esi, 0xff
0x10b77b33: mov  esi, [esi*4 + 0x10780a9c]   ; 256×4B ANAHTAR-MUTASYON tablosu
0x10b77b41: shr  edx, 8                      ; anahtar güncelle
0x10b77b4a: xor  edx, esi
0x10758678: inc  eax; dec ecx; ...           ; imleç+sayaç; döngü
```
Tablo içerikleri rastgele görünümlü dword'lar (256/256 tekil, yalnız 1'i
imaj-içi) — handler adresi DEĞİL: `xor edx,esi` ile anahtara karışan sabitler.
İkinci çizelge 0x10b46d28 (`shr ecx,8; xor ecx,esi` — ECX-anahtar varyantı).
fn2-iz varyantının fetch'i: `movzx eax,[edi]; xor al,bl` (EDI imleç = doğal
iş-listesi sözleşmesi). Dispatch: `push esi;ret` / `push ebp;ret` / `push
edi;ret` / `jmp edi` gadget'ları.

### 1c. İz profilleri (TRACEDUMP — v405b)

| Senaryo | insn | tekil EIP | yazma | sıcak alt-döngü |
|---|---|---|---|---|
| fn2-iz (doğal; EAX=0, EDI=iş-listesi) | 10.591 | 4.342 | 426 (12 imaj + 414 VM-yığını) | 57× yığın-sınır; 27× `cmp ebp,edx;ja`; 6× fetch |
| fn2-eax-edi-iz (EAX=iş-listesi) | 39.294 | 9.565 | 1.378 (12 imaj + 1.366 VM-yığını) | **370× anahtar-çizelgesi** (iş-listesi baytları akış olarak tüketildi) |

VM yığını ESI ±4 slot push/pop; EDI ±5 (kod-imleç). İmaj yazmaları yalnız 12
dword görev kaydı. **API çağrısı 0** (IAT erişimi yok) — fn2 saf
hazırlık/kayıt kodu.

### 1d. 12-dword görev kaydı (bağlam-kayıt — alan sözlüğü)

[0x106e4c6e+0]=çalışma-alanı 0x441ae86c · +4=0 · +8=δ 0xf36f0eea (eax-edi
varyantında 0x1073a2c9) · +0xc=VM-yığın-ptr 0x2f7218 · +0x10=hash2 0x28381adf ·
+0x14=user32.dll 0x1058d892 · +0x18=0|1 · +0x1c=0xce46ee68 (giriş sabiti!) ·
+0x20=0x46 · +0x24=0 · +0x28=self/fn2|user32 · +0x2c=0x46|2 — EBP alçalan imleçle
tek-tek yazılır; OK-yolun tembel-isim fazının durum bloğu.

---

## GÖREV 2 (V405-2) — ALTI ÇÖZÜCÜNİN TAM STATİK ZİNCİRLERİ

Yöntem: hizalı ileri-disasm (SEED = bilinen iyi sınır) + bayt-pattern taramaları
(`8d a4 24` çerçeve, `8b f8`/`2b d8` sözleşme, `55 8b ec`/`81 ec` prologue) +
zincir takibi (jmp hedefleri) + IAT çözümü (pefile import dizini; MOB 27, SING 30
slot). Örnek tam zincir (SING-LLA):

```
0x10b45994: push ebp; mov ebp,esp; lea esp,[esp-0x104]   (temiz prologue)
0x10b459af: mov edi,eax                                   (EAX-arg)
0x10b459b6: lea eax,[ebp-0x104]; sub edx,edx; sub edi,eax
0x10b459c4: mov eax,0x343c3dc2 ★SEED → rol → lea esi,[ebp+edx-0x104] → add al,dl → xor al,[edi+esi]
0x10b459e6: jmp 0x10b7bb94: mov [esi],al; je çıkış; inc edx; cmp edx,0x104; jb → SEED ✓
0x10b7bbaa: lea ecx,[ebp-0x104]; push ecx; mov eax,[0x105050b8]=LoadLibraryA; → 0x10bd103f: call eax
```

**Aile kanıtı:** ikiz eşleşme MOB↔SING: fn1↔SING-2 (LLA), MOB-3↔SING-3 (GMHA),
MOB-2↔SING-1 (GPA) — üçlü mimari + KDF çekirdeği + zincir yapısı aile-paylaşımlı;
SEED dosya-bazlı. Üç prologue stili kataloglandı: gizli (`55 [junk] 8b ec` —
MOB fn1), temiz (`55 8b ec` — SING-LLA), leave-uzantılı (`leave; sub esp,0x104` —
SING-GMHA); GPA ailesi prologue'suz VM-thunk (çağıranın ebp'sini yeniden kullanır,
çerçeveyi AŞAĞI genişletir: [ebp-0x114]).

---

## GÖREV 3 (V405-3) — ORİJİNAL DOSYA: DENEYSEL DURUM TABLOSU

| Kaynak | Denem (bu tur) | Sonuç |
|---|---|---|
| elitepvpers 5149223 + 5248669 (MOB/SING) | WebFetch + arama-önbelleği + amp.html | CF "Verify You're Human" — içerik yok |
| unknowncheats downloads id=40993 | WebFetch + printthread | "Checking your browser" JS-kontrolü |
| metin2hub 3096 | WebFetch | CF Ray-ID duvarı |
| 4metin.ro t804 | WebFetch | "Verificăm că ești om" anti-DDoS; arama-önbelleğinden komut yüzeyi alındı |
| Wayback Machine | CDX + 4 zaman-damgası | SING anlık görüntüsü var/hamuş içerik; 4metin+UC arşivlenmemiş |
| **singu.space (YENİ)** | WebFetch | Yapımcı sitesi AKTİF; 9 ürün (Advanced DLL Loader, STMod, HX Bot, WBot sızıntıları); Discord-oturum kapılı |
| GitHub / paste-co.de / arama | 4 sorgu | mobware/singularity kaynak kodu YOK; paste-co.de CF-kapılı |
| lalaker1 ekosistemi (YENİ bağlam) | arama | SING konusu lalaker1.app.v3'ten bağlantılı; lalaker1 = kapalı-kodlu platform |

**Hüküm:** otomatik temin bu kumboxtan olanaksız (hepsi CF/JS/kayıt kapılı) —
insan oturumu gerekli; en verimli yol: singu.space'e Discord ile giriş (yapımcı
kendi ürünlerini dağıtıyor) + elitepvpers kayıtı. Δk'in tam bayt-atfı orijinal
kopyaya bağlı — dürüst sınır (değişmedi).

---

## GÖREV 4 (V405-4) — fn1 SÜPÜRMESİ: %100 CANLI DOĞRULAMA

v405a: 524 senaryo (2 fn2-iz + 1 kontrol + 521 süpürme), NAMELOG+FN1DUMP (260-bayt
arg0 + senaryo atfı). **521/521 TAM** · 0 önek · 0 farklı · 0 boş. Süpürme
istatistiği: insn 128-828 (ort 278), isim-oku 2-40 (kendi isim+NUL okumaları),
bitiş 521/521 minihost-dönüş (null-gezinti YOK). NUL-sonlandırma + enc(NUL) tablo
biçimi + TEB-kaynaklı kontrol — ÖZET (C)'de ayrıntılı. Bu sonuç V404'ün üç
düzeltmesini de canlı mühürledi: fn1 gerçek gövde 53 EIP (EIPDUMP kümesi
birebir), LoadLibraryA her senaryoda çağrıldı (522 çağrı), null-gezinti
artefaktı (push_ret ile 9.130→~278 insn/senaryo).

---

## DÜZELTMELER (bu tur)

1. **V404 "0x10b7fe35 birebir çözücü kopyası"** → GMHA (GetModuleHandleA)
   çözücüsü — kopya değil, farklı API hedefli kardeş; üçlü-çözücü = import
   üçlüsü {LLA, GMHA, GPA} (Y226).
2. **V404 "fn2 = isim-tablosu yürüyüşü"** → isim VERİSİ gezintisi yok (isim-oku
   0); yürüyüş = denize dağılmış handler chunk'ları üzerinden VM program
   yürütmesi (Y227).
3. **V404 "fn1 260-bayt çözüp öyle çağırır" modeli** → döngü İLK NUL'da durur
   (xor ZF → je); tampon kuyruğu okunmamış yığın; tablo biçimi enc(isim)+enc(NUL)
   (Y228).
4. **V405 kendi iç düzeltmesi:** TRACEDUMP dökümünde üreteç-kapsamı hatası
   (dış `_n` adı) — iki koşu kayboldu, betik düzeltildi, izler üçüncü koşuda
   temiz alındı (Y229).

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V404 | V405 |
|---|---|---|
| fn2 kimliği | "bağlam-kaydı + isim-tablosu yürüyüşü" | **SVM yorumlayıcı programı: yazmaç-bağlam push'u + anahtar-çizelgesi dispatch (2 tablo çözüldü) + 12-dword görev kaydı; API çağırmaz** |
| üçlü-çözücü | "3 site, 0x10b7fe35 kopya" | **import üçlüsü {LLA,GMHA,GPA}; 6 zincir uçtan uca; SING fn1-eşdeğeri = 0x10b45994 (EAX, LLA)** |
| tembel-isim fazı | "KDF kodda; 8 isim yeniden üretildi" | **521/521 canlı birebir + NUL-sonlandırma + enc(NUL) tablo biçimi** |
| orijinal dosya | "5 kaynak, hepsi kapılı" | **+3 yeni yol (singu.space aktif yapıcı sitesi, lalaker1 ekosistem bağlamı, Wayback durumu) — hepsi insan oturumu gerektiriyor** |

**Anlayış payı:** MOB **~%99,99+** (tembel-isim fazı uçtan uca canlı kanıtlı:
çözücü zincirleri + tablo biçimi + 521/521; kalan: çoklu-slot tasarım evreni —
orijinal dosya) · SING **~%98,5+** (üçlü-çözücü zincirleri + fn1-eşdeğeri
adres/sözleşme düzeyinde çözüldü; kalan: k_design hedef kanıtı + OK-yol
doldurma — host kodu).

---

## TESLİMATLAR

- `DURUM_RAPORU_V405.md` (bu dosya) · `v405_kritik_bulgular.json`
- Betikler: v405_0_senaryolar · v405_1_fn2_algoritma · v405_2_sing_cozucu ·
  v405_4_fn1_supurme; koşular: v405_kosu_a.sh / v405_kosu_b.sh; emülatöre yeni
  kanallar: **V405 push_ret** (yapay çağrı dönüşü) + **senaryo-bazlı
  butce/trace** + **TRACEDUMP** (EIP dizisi + yazma halkası + yazmaç örnekleri) +
  **FN1DUMP** (260-bayt arg0 + senaryo atfı)
- Koşu çıktıları: v405a (work/v381 — 524 senaryo, namelog 524, host_rapor) ·
  v405b (work/v382 — fn2 izleri 10.591+39.294 adım); analizler work/v380
  (v405_sing_cozucu.json, v405_cozucu_tablo.json, v405_fn1_supurme.json,
  v405_fn2_algoritma.json)
- `Yontemler.md` → **Y226-Y230** · `TotalGuided.md` → V405 bölümü

---

## SIRADAKİ ADIMLAR (V406 ÖNERİSİ)

1. **GPA/GMHA çözücülerinin canlı süpürmesi:** fn1'in 521/521 başarısını
   MOB-GPA (0x107180bc, yığın-arg: handle+işaretçi) ve MOB-GMHA (0x10b7fdf3)
   senaryolarına genişletme — işlev-adı yuvaları (MoveWindow,
   EnumSystemLocalesW...) GPA ile, modül-adı yuvaları GMHA ile doğrulanmalı
   (hangisi hangi çözücüye ait tablo?).
2. **SING fn1-eşdeğeri canlı çağrı:** SING el-sıkışma anlık-görüntüsünden
   0x10b45994'ü SING envanter adresleriyle çağırma (SING tembel-isim fazının
   ilk canlı kanıtı — yapısal erişilmezlik sınırını senaryo yöntemiyle aşma).
3. **fn2 görev kaydının tüketici avı:** [0x106e4c6e] kaydını OK-yolda kim
   okuyor? (imaj okuma izleyicisiyle [0x106e4c6e..0x106e4c9a] okuyucularının
   bulunması → kaydın anlamı).
4. **Orijinal dosya temini (insan oturumu):** singu.space (Discord) +
   elitepvpers — Δk'in tam bayt-atfı.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
