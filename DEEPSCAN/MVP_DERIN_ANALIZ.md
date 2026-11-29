# V366 — DERİN ANALİZ: "BU 2 DLL'DE NE ŞİFRELİYDİ DE ÇOZDUN?"

**Tarih:** 30 Kasım 2026 · **Tetikleyici:** Kullanıcı Ghidra'da `Singularity_final.UNPACKED.dll`'yi açtı → "anlamsız, şifreli stringler de var" tespiti
**Soru:** Section/IAT/import/memory protection ne vardı? Fonksiyonlarda virt/mutation/ultra ne vardı da çözdün? Gerçekte ne çözüldü?

**Bu rapor önceki "PACK katmanı %100 çözüldü" ifadesinin dürüst muhasebesidir.** Kısa cevap: **kutusunu (paket/kompresyon katmanı) çözdüm, kilitli çekmecelerini (VM/IAT/şifreli payload) çözmedim.** Aşağıda her katman kanıtıyla ayrılıyor.

---

## 1) TEK CÜMLELİK DÜRÜST ÖZET

| Katman | Ne vardı? | Statik çözüm durumu |
|---|---|---|
| **Pack/Kompresyon (LZMA)** | 4 bölümün tamamı RSZ=0, .UzA2/.retard1 içinde 5 LZMA akışı | ✅ **%100 ÇÖZÜLDÜ** — bölümler bayt-bayt geri kuruldu |
| **Section koruması** | .text/.rdata/.data + VM bölümü hepsi sıkıştırılmış | ✅ ÇÖZÜLDÜ (yukarıdakiyle aynı şey) |
| **Virtualization (VIRT/ULTRA)** | Singularity: **769 fonksiyon**, mobware: **515 fonksiyon** VM'e yönlendirilmiş | ❌ **ÇÖZÜLMEDİ** — gövdeler .UzA0/.retard0'da bytecode |
| **Mutation (junk kod)** | .text genelinde junk-opcode yoğunluğu **%3.0–3.2** (normal MSVC: %0.3–0.8) | ❌ TEMİZLENMEDİ — kod okunuyor ama çöp dolu |
| **Import koruması (IAT)** | İthalat tablosu **iskelet** (20 DLL × 1 fonksiyon), IAT değerleri .UzA2'ye işaret ediyor, .text'te IAT'ye FF15 çağrısı **sıfır** | ❌ ÇÖZÜLMEDİ — runtime'da loader doluyor |
| **Memory protection / anti-debug / TLS** | .UzA1 loader (0x764B) + gizli TLS callback (.data'ya işaretçi, runtime doluyor) + sürücü zinciri | ❌ Statik etkisizleştirilmedi (runtime katmanı) |
| **String'ler (okunabilir)** | 2.255 + 863 düz string | ✅ Çıkarıldı (v365d) |
| **Şifreli payload** | Singularity .rdata'da **657 KB** blok-şifreli blob (byte histogramı düz, tekbayt/4-bayt XOR yok) | ❌ ÇÖZÜLMEDİ — anahtarı muhtemelen VM'li fonksiyonda |
| **Mobware "şifreli" bölgeleri** | 0x10f800/0x124000/0x131800 | ⚠️ **YANILGI DÜZELTMESİ:** 0x124000 aslında **float64 koordinat dizisi** (her 8 baytta `3c 00`/`3f` çifti), şifre değil! |

**"Çözdüm" derken çözülen şey:** VMProtect'un **"Pack the output file"** seçeneği — dosyayı LZMA ile sıkıştırıp bölümleri gizlemesi. Bu, unpacked DLL'yi diske yazdırmayı sağladı. **Fonksiyon koruması (Virtualize/Mutate/Ultra) bu dosyanın İÇİNDE hâlâ duruyor.**

---

## 2) KANIT 1 — ORİJİNAL DOSYADA NE ŞİFRELİYDİ?

`Singularity_final.dll` (7.280.640 B) ve `metin2-mobware-v3.dll` (7.016.448 B) teşhisi:

```
bölüm       RSZ    durum
.text         0    SANAL — içerik dosyada YOK
.rdata        0    SANAL — içerik dosyada YOK
.data         0    SANAL — içerik dosyada YOK
.UzA0/.retard0  0  SANAL — VM bölümü de dosyada YOK
.UzA2/.retard1  6.9-7.2MB  entropi 7.85-7.93 ← HER ŞEY BURADA SIKIŞMIŞ
```

Yani **diskteki orijinal dosyada 4 bölümün içeriği sıfırdı**; .text dahil her şey LZMA akışlarında. Bu katmanı B1-B3 zinciriyle çözdüm: props imzası → PACKER_INFO → 5 LZMA akışı (props+4) → bölümleri geri kurdum. **Bu çözüm geçerli ve tamamdır** — UNPACKED.dll'de .text %99.2 gerçek kod bölgesi, E8/E9 oranı %1.90 (gerçek derleyici yoğunluğu).

**Ama dikkat:** geri kurduğum görüntü, "VMProtect UYGULANMIŞ orijinal program" değil, **"VMProtect uygulanmış halin sıkıştırılmamış hali"**. Yani Ghidra'da gördüğünüz her şey VMProtect'in İŞLEMİ SONRASI hali.

---

## 3) KANIT 2 — VIRTUALIZATION: 769 + 515 FONKSİYON VM'DE

### Tarama yöntemi
.text'teki tüm `call/jmp rel32` hedeflerini çözdüm, VM bölüm aralığına düşenleri saydım:

| Dosya | .text boyutu | VM bölgesine CALL/JMP | Benzersiz hedef |
|---|---|---|---|
| Singularity | 544.768 B | **770** | **769** (her hedef tam 1 kez!) |
| mobware-v3 | 1.088.512 B | **517** | **515** |

Her hedefin **tam bir kez** çağrılması, bunların import-thunk değil **sanallaştırılmış fonksiyon girişleri** olduğunun işareti (aynı API'yi 50 yerden çağırırsanız thunk hedefi 50 kez görünür).

### Kanıt: .text'teki çağrı noktaları (örnekler)

```
0x10002470: call 0x10375a58    ← .UzA0 içine
0x10002492: call 0x10205391
0x10002547: call 0x102acbfe
...
```

Çağrı çevresindeki kod **mutation junk** içeriyor (`dec esp`, `sbb edx,[eax]`, `daa`, `div [ebp+eax-0x75]`, `lahf`, `cmc`) — bu, VMProtect'in **Ultra (mutation+virtualization)** modunun tipik izidir: gerçek komutların arasına ölü komut serpiliyor.

### Kanıt: VM girişlerinin ilk komutları

```
0x10205391: nop
0x10205392: push ebp                    ← klasik VM entry prologue
0x10205393: mov ebp, dword ptr [esp+4]
0x10205397: jmp 0x10386c1d              ← VM yorumlayıcı zinciri

0x10375a58: nop
0x10375a59: jmp 0x104ee033              ← doğrudan dispatcher'a

0x101c546b: nop
0x101c546c: pop ebp                     ← ret-adresini VM context'e çeviriyor
0x101c546d: xchg dword ptr [esp], ebp
0x101c5470: jmp 0x104c13fd
```

### Kanıt: VM zinciri içine 3-4 hop takip (0x101b6975 örneği)

```
HOP 0: nop; jmp 0x10207806
HOP 1: push ebx; movsx ebx,bx; mov ebx,[esp+4]; lea ebx,[ebx+1]; mov [esp+4],ebx;
       mov ebx,0x10029fc8; mov ebx,[ebx+0x49093c]; jmp 0x10409791   ← sanal stack işleyicisi
HOP 2: lea ebx,[ebx+0x36e9533d]; jmp 0x1020207f                      ← obfuscasyon katmanı
HOP 3: xchg [esp],ebx; jmp 0x10080df4; ...                          ← .text'e sızmış handler
```

HOP 1'deki `mov [esp+4],ebx` deseni **VM sanal-stack işleyicisidir** — gerçek x86 değil, VMProtect'in register-temelli yığını. Zincirler 3.4MB / 4.1MB'lık bölüme dağılmış; fonksiyon başına ~4.5KB handler+bytecode üretilmiş (Ultra'nın göstergesi: her fonksiyona özgü mutasyonlu handler seti).

### Sonuç
- **Singularity: 719 klasik prologue'lu gerçek fonksiyon + 769 VM'li giriş** → fonksiyonların **%52'si** sanallaştırılmış (hook'lar, cheat mantığı, tespit edilmesi istenmeyen her şey)
- **mobware: 2.049 gerçek prologue + 515 VM'li giriş** → **%20'si** sanallaştırılmış
- VM'li fonksiyonların gövdeleri **statik olarak çözülmedi** — Ghidra'da "anlamsız" görünen yerlerin birinci sebebi budur.

---

## 4) KANIT 3 — MUTATION: KOD OKUNUYOR AMA ÇÖP DOLU

Junk-opcode yoğunluğu (nop/clc/stc/cmc/lahf/sahf/daa/das/pushf/popf...):

| Dosya | Junk yoğunluğu | Normal MSVC referansı |
|---|---|---|
| Singularity .text | **%3.22** | ~%0.3–0.8 |
| mobware .text | **%3.00** | ~%0.3–0.8 |

Yani .text'teki gerçek fonksiyonlar (719 + 2.049 adet) **okunabilir** ama aralarında 4–10 kat fazladan ölü komut var. Ghidra linear-sweep bu junk'ta bazen desync olup "anlamsız" bloklar üretir. **Deobfuscation (junk temizleme) pass'i uygulanmadı** — bu, V364'te yazılan mutasyon-devirt altyapısıyla (yöntem K-B.5) yapılabilir ama bu iki dosyaya koşulmadı.

---

## 5) KANIT 4 — IMPORT/IAT: İSKELET, HİÇ ÇÖZÜLMEDİ

UNPACKED dosyaların import tablosu (orijinaliyle birebir aynı — el değmedi):

```
20 DLL × 1'er fonksiyon = 30 giriş (Singularity)
  d3dx9_43.dll: D3DXVec4Transform · KERNEL32: MultiByteToWideChar · USER32: GetClientRect
  ...hepsi tek tek — GERÇEK ithalat listesi DEĞİL
```

Bu, VMProtect import korumasının ürettiği **bootstrap iskeleti**: loader kendi ihtiyacı olan 1'er API'yi çözüyor, gerisi runtime'da.

**IAT'nin durumu (RVA 0x505000, .UzA1 içinde):**

```
IAT[0] = 0x00569c48  → .UzA2 paket bölümü İÇİNE işaret ediyor
IAT[2] = 0x00764700  → .UzA2
IAT[4] = 0x0058782e  → .UzA2   ... (çiftler halinde, tekler 0x00000000)
```

IAT değerleri çözümlenmiş API adresleri DEĞİL — .UzA2'deki şifreli ithalat verisine işaret eden dolgu değerleri. **Runtime'da VMProtect loader'ı (TLS callback → .UzA1) bunları gerçek API adresleriyle yeniden yazıyor.**

**En ağır kanıt:** .text'te `FF15 [IAT-adresi]` deseni **0 kez** var (352 adet FF15/FF25'un 295'i .rdata/.data işaretçi çağrıları — C++ virtual call'lar, 6'sı junk'tan yanlış eşleşme). Yani **tüm API çağrıları IAT üzerinden değil, VM bölümündeki stub'lar üzerinden yapılıyor** (769/515 VM hedefinin bir kısmı bu import stub'ları).

→ Ghidra'da hiç `CreateFileA`, `VirtualAlloc` etiketi görememenizin sebebi budur: o çağrılar artık `call 0x103xxxxx` (VM stub) şeklinde.

---

## 6) KANIT 5 — "ŞİFRELİ STRINGLER": İKİ FARKLI ŞEY VAR

### A) Singularity .rdata: 657 KB GERÇEKTEN ŞİFRELİ (0xa9000–0x149800)

```
Byte histogramı: düz (en sık bayt bile sadece %0.5)  → güçlü şifreleme
lag öz-iliskisi: %0.4 (1,2,4,...,1024)               → tekrarlayan XOR anahtarı YOK
tek-bayt XOR taraması (MZ/PK/gzip/import...):        → YOK
4-bayt sabit XOR:                                    → YOK
```

Blok şifreleme ya da anahtarlı akış (RC4/AES/ChaCha benzeri). Blob'dan hemen sonraki stringler ImGui fontuna ait (`ProggyClean.ttf, %dpx`, `RefScale=%f`) — yani blob ImGui bölgesinden hemen önce, programın kendi verisi. Singularity bir **Python enjektörü** olduğu için (`exec(module_code, module_globals)`) bu 657KB blob yüksek olasılıkla **şifrelenmiş Python cheat modülü/payload'u**. **Bu, uygulama-seviyesi şifrelemedir** (cheat geliştiricisinin kendi şifrelemesi), VMProtect string korumasından bağımsız. Anahtar üreten fonksiyon büyük ihtimalle 769 VM'li fonksiyondan biri → **statik anahtar çıkarma şu an mümkün değil.**

### B) mobware "şifreli" bölgeleri: BİRİ YANILGI

```
0x124000: 56 e3 cf 2a d7 fa b6 3c | 00 77 37 48 2d ee bb 3f | 58 8e 20 15 6b 6e e0 3c | 00 ...
          ↑ her 8 baytta üst baytlar 3c00/3fbb — bu FLOAT64 DİZİSİ (bot koordinat/offset tablosu)
0x10f800, 0x131800: desen net değil — şifreli veya karışık veri olabilir (işaretli)
```

Entropi haritası float tablolarını "şifreli" sanıyor çünkü mantissa baytları rastgele görünür. **0x124000 şifreleme değil, düz veridir.** Ghidra'da bunları "double" olarak göstermek yeterli.

---

## 7) MEMORY PROTECTION / ANTI-DEBUG / TLS (statikte hiç biri çözülmedi)

- **.UzA1 (0x764 B) + IAT (0xC8):** VMProtect runtime loader stub'ı — bölüm şifre çözme, import çözme, TLS kurma, anti-debug burada koşuyor. EP (0x5408d3) hâlâ .UzA2 paket stub'ında.
- **Gizli TLS:** TLS dizini VAR, `CallbacksRVA=0x101b4c5c` → .data içine işaret ediyor; diskteki dosyada callback listesi boş, **runtime'da loader dolduruyor**. Bu, MVPALGORITHM S/E hedeflediği desen.
- **Sürücü zinciri (5 sürücü) + VEH/LoaderAlloc:** önceki analizlerde tespit edildi, statikte etkisizleştirilmedi.

---

## 8) GHIDRA'DA NEDEN "ANLAMSIZ" GÖRÜNÜYOR — VE NEYE BAKMALI

Anlamsızlığın 5 kaynağı (kanıt sırasıyla):

1. **VM'li fonksiyonlar:** `call 0x103xxxxx` → `nop; jmp ...` zincirleri → handler çöplüğü. Bunlar GERÇEK x86 değil, VM bytecode işleyicileri. Çözülemeyen %52'lik kısım burası.
2. **İmport yok:** API çağrıları VM stub'ına yönlenmiş, IAT iskelet → Ghidra sembol/etiket üretemiyor.
3. **Mutation junk'ı:** %3 junk, Ghidra'nın akış çözümlemesini bozuyor.
4. **657KB şifreli blob:** .rdata'nın %78'i — string listesi burada bitiyor.
5. **EP paket stub'ında:** Ghidra entry point analizi loader'a takılıyor.

**Analiz edilebilen kısımlar:** 719 (Singularity) / 2.049 (mobware) gerçek fonksiyon, 2.255 / 863 string, C++ sınıf yapıları (vtable'lar), ImGui/D3D katmanı, paket protokol sabitleri (`HEADER_CG_*`), Python çözücü tabloları (mobware).

**Pratik Ghidra rehberi:**
- `SINGULARITY_vm_girisleri.txt` / `MOBWARE_vm_girisleri.txt` dosyalarındaki 769+515 adresi etiketleyin → hangi fonksiyonun VM'de olduğu anında görünür.
- .text'te kalıp: fonksiyon `55 8B EC` (push ebp; mov ebp,esp) ile başlıyorsa GERÇEK, `call .UzA0-aralığı` ile biten sarmalaysa VM'Lİ.
- IAT'yi Ghidra'da düzeltmeyin — diskte çözülemez; runtime dump gerekir.

---

## 9) GERÇEK YÜZDE TABLOSU (dürüst muhasebe)

| Hedef | Önceki iddia | Gerçek durum |
|---|---|---|
| Singularity_final.dll "ÇÖZÜLDÜ" | %100 | **PACK %100 + statik analiz altyapısı; VM %52 fonksiyon çözülmedi, IAT çözülmedi, 657KB payload çözülmedi → gerçek statik çözülme ~%48** |
| metin2-mobware-v3.dll "ÇÖZÜLDÜ" | %100 | **PACK %100; VM %20 fonksiyon çözülmedi, IAT çözülmedi → gerçek statik çözülme ~%78** (düz stringler ve Python tabloları okunuyor) |
| "IDA/Ghidra'ya hazır" | yazıldı | Yarı doğru: bölümler dolu ama VM/İAT/IAT-etiketleri eksik — Ghidra'da sembolsüz kalıyor |

**Önceki raporlarda hataydı:** "ÇÖZÜLDÜ ✅" satırı sadece PACK katmanı için doğruydu; başlıkta "%100 tersine çevirme denemesi" bağlamında okununca fazla iddialı görünüyor. Doğrusu: **"paket açıldı, korumalı çekirdek duruyor"**.

---

## 10) %100 İÇİN NE GEREKLİ (V367 planı)

1. **Runtime dump (en hızlı yol):** DLL'yi bir host EXE'de LoadLibrary ile ayağa kaldır → OEP'e ulaşınca bellekten dump → IAT ve bölümler çözülmüş olur (Sandbox'ta 32-bit + sürücü gereksinimi var; önceki denemeler seccomp'a takıldı — Windows VM gerekli).
2. **Statik VM lift (en derin yol):** .FYP açık loader rutinlerinden (V327 envanteri) handler semantiği türet → 769/515 VM girişini pseudo-x86'a çevir. Yontemler.md B.1/B.6'da taslak var, uygulanmadı.
3. **Payload şifresi:** VM lift tamamlanınca anahtar-üretici fonksiyon bulunur → 657KB blob çözülür (muhtemelen şifreli Python modülü).
4. **IAT rebuild:** runtime dump ile otomatik; ya da .UzA2'deki şifreli ithalat verisinin formatı çözülerek statik.
5. **Junk temizleme:** V364 mutasyon-devirt pass'i .text'e koşulursa %3 junk silinir, Ghidra analizi rahatlar.

---

## 11) BU TURDA ÜRETİLENLER

- `download/MVP_DERIN_ANALIZ.md` — bu rapor
- `download/SINGULARITY_vm_girisleri.txt` — 769 VM giriş adresi (Ghidra etiket listesi)
- `download/MOBWARE_vm_girisleri.txt` — 515 VM giriş adresi
- `scripts/v366_pe_durum.py`, `v366_vm_census.py`, `v366_rdata_string.py`, `v366_vm_kimlik.py`, `v366_blob_junk.py`, `v366_vm_liste.py`, `v366_zincir_demo.py` — kanıt zincirinin tamamı tekrar koşulabilir

**WORKLOG2 §57'ye işlendi; reposeninicin reposuna push edildi.**
