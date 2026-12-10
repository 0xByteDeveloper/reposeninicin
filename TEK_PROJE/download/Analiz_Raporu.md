# Analiz_Raporu.md — DerlenenSonuclar.rar TAM TERSİNE MÜHENDİSLİK RAPORU

**Tarih:** 2026-11-29 (MAXWORK DEEPSCAN) · **Tarayan:** Z.ai deepscan agent
**Kaynak:** `disk.yandex.com.tr/d/CxsxspjInUeFfQ` → DerlenenSonuclar.rar (85.265.977 B, MD5 835fee95fc0c9adc20c97ccd1d3e28d9)
+ `disk.yandex.com.tr/d/lRuNaDTy6a3waQ` → test641.vmp.rar (34.088.820 B, MD5 06ef7da57cb72660c10eb23de53c2569)
**Yöntem:** chat 40ecabba'da öğrenilen tüm yöntemler (Yontemler.md Bölüm 2) + bu tura özgü araçlar.
**Korpus:** test641.exe (12.800 B, x64, EP=0x13B0, MovePlayer @RVA 0x14C0, WrapPos @0x1470,
semboller: dx 0x140003230 / dy 0x140003240 / g_px 0x140004008 / g_py 0x14000400C / g_maze 0x140004010 /
g_score 0x140004140 / g_dots 0x140004144) — **kullanıcının verdiği 42 satırlık MovePlayer
disassembly'siyle giriş baytları birebir aynı** (`56 57 48 83 EC 28 89 C8`).

---

## 0) ÖZET SONUÇ TABLOSU

| Hedef | Yöntem | Sonuç |
|---|---|---|
| **ORJ 3.9.4 MUTASYON** | Y13 statik devirt | **42/42 talimat + 3/3 dal birebir — ORİJİNAL DISASSEMBLY TAM ELDE EDİLDİ** |
| **ORJ 3.9.4 VIRTUALIZATION** | Y9-Y12 emülasyon+oracle | **7/7 + 14/14 olay birebir (sıra-duyarsız), RAX=0, temiz dönüş** |
| **ORJ 3.9.4 ULTRA (3 varyant)** | Y9-Y12 | **Hepsi 7/7 + 14/14 birebir** |
| **V341 VIRT + ULTRA** | Y9-Y12 | **7/7 + 14/14 birebir** (kendi motorumuzun çıktısı da çözüldü) |
| **ORJ PACK (packtheoutputfile)** | Y22 5-adım statik unpack | **.text 5766/5766 = %100,0 + OEP 32/32** |
| **ORJ ALL (fileALLTRUE)** | Y22 + Y17 | **.text %96,5 + OEP 32/32 + KEY 0x8083A827 + 36.753 string çözüldü** |
| **ORJ IMPORTPROTECTION** | Y17 | **KEY 0xE3AEAD25 + .text %96,8 (thunk'lar görünür)** |
| **V341 ALL (40MB test641.vmp.exe)** | Y22 | **.text %93,8 + OEP 32/32 + 24.038.400 bayt VM bölümü decode** |
| Kalan 6 varyant (memory/debugger/virt_tools/resource/bos) | anket | .text %100 (fonksiyon seçilmemiş), .pdata ~%58, yeni VM bölümleri envanteri |

---

## 1) KORPUS ENVANTERİ VE TEŞHİS (Y30)

```
VMProtect3.9.4/  (ORIJINAL motorun çıktıları — 16 dosya)          v341_3.5.1_yukselt_3.9.4e/  (bizim motor)
MovePlayer_Mutation        14.336 B   E9→0x1400062EB gövde-içi     13.824 B   E9→0x14000600C
MovePlayer_ULTRA        2.531.840 B   E8-CALL stub (+0x6D)       1.060.352 B   (0.42x)
MovePlayer_ULTRA_C1     2.612.224 B   E9→+6 köprü                 1.060.352 B
MovePlayer_ULTRA_C100   2.883.584 B   E8-CALL stub                1.091.072 B   (0.38x)
MovePlayer_Virtualization 2.530.816 B E8-CALL→.JuH stub           1.052.672 B
improtprotection        8.960.000 B   MovePlayer NATIV            3.749.888 B
memoryprotection       12.601.344 B   MovePlayer NATIV            6.373.888 B
debugger_usermode      10.516.992 B   MovePlayer NATIV            5.011.968 B
debugger_um_kernel     10.496.000 B   MovePlayer NATIV            4.996.608 B
virtualization_tools   10.056.192 B   MovePlayer NATIV            4.822.016 B
packtheoutputfile       7.904.768 B   5 SANAL bölüm + PACKER_INFO 3.342.848 B
resourceprotection         14.336 B   +1 küçük bölüm (.5.a)           13.312 B
vmp_bos                    14.336 B   +1 küçük bölüm (.9$u)           13.312 B
fileALLTRUE            11.542.016 B   5 SANAL bölüm + PACKER_INFO 5.869.056 B
test641.exe                12.800 B   ORİJİNAL (korumasız)            12.800 B (aynı)
```

**Boyut oranı V341/ORJ = %38-51** → kullanıcının "aynı sonuç vermiyo" şikâyeti ölçümsel doğrulandı.
(Sohbetteki V345 kalibrasyonu bu oranı %100-103'e çekmişti; arşivdeki dosyalar V341 döneminden.)

**Yeni keşif (bu tur):** ORJ 3.9.4'te Virtualization/ULTRA girişi **E8-CALL stub** ile yapılıyor
(V341'in E9-JMP'sinden farklı — sohbetteki V342 bulgusunun birebir teyidi).

---

## 2) MUTASYON DEVIRT — ORİJİNAL DISASSEMBLY TAM ELDE EDİLDİ (Y13)

Gövde: `.$K-` rastgele adlı bölümde, RVA 0x62EB, 789 bayt, 104 doğrusal talimat.
**42/42 referans talimat + 3/3 dal hedefi doğrulandı** (kullanıcının 42 satırlık listesine karşı):

```
push rsi; push rdi; sub rsp,0x28; mov eax,ecx; dec eax; sub ecx,ecx(≡xor); mov edi,0;
cmp eax,3; ja→add ecx,[g_px]; mov eax,eax; lea rcx,[dx]; mov ecx,[rcx+rax*4]; lea rdx,[dy];
mov edi,[rdx+rax*4]; add ecx,[g_px]; add edi,[g_py]; mov edx,0xF; call WrapPos; mov esi,eax;
mov ecx,edi; mov edx,0xB; call WrapPos; movsxd rdx,eax; shl rdx,4; lea rcx,[g_maze];
add rcx,rdx; movsxd rdx,esi; movzx r8d,byte[rdx+rcx]; cmp r8b,0x23; je→sub eax,eax;
mov [g_px],esi; mov [g_py],eax; cmp r8b,0x2E; jne→sub eax,eax; add dword[g_score],0xA;
mov byte[rcx+rdx],0x20; dec dword[g_dots]; sub eax,eax(≡xor); add rsp,0x28; pop rdi; pop rsi; ret
```

- **Derleyici eşdeğerleri kanıtlandı:** `sub ecx,ecx`≡`xor ecx,ecx`, `sub eax,eax`≡`xor eax,eax`
- **Junk:** 62 talimat (%60) — sınıflar: ölü-yazmaç (cmovno/rcl/xor di/bts rdi/sar di...),
  ölü-bayrak (cmc/clc/test/cdq), akış-jmp (`e9 00000000`)
- **Dal hedefleri çözümlü adreste doğrulandı:** ja→0x140006358 (=add ecx,[g_px]) ✓,
  je/jne→0x140006415 (=sub eax,eax) ✓
- V341 mutasyonu da **42/42** (gövde `.,wJ0` bölümünde, 1012 bayt)

## 3) VIRTUALIZATION + ULTRA — VM EMÜLASYON + ORACLE (Y9-Y12)

**Giriş kaskadı çözüldü (ORJ):** `0x14C0: E8 → .JuH stub: push rdx; pushfq;
add qword[rsp+0x10],-0x400014C5 (dönüş adresi manipülasyonu); movabs rdx,<anahtar>;
call .text-decryptor(0x14000151A); lea rsp,[rsp+0x10]; call VM(0x1401B1881)`
— .text içi decryptor + rolling-key türetme (lea/neg/not/rol/ror zincirleri) + pcode fetch.

**VM iç yapısı (canlı gözlem):** VIP=**r11 İLERİ yönde** (3.5.1/Test_64'deki geriye-yürüyüşten
farklı — "her kopya kendi yazmaçlarını seçer" bulgusunun kanıtı), pcode 2 baytlık
`movzx ebp,word[r11]; add r11,2; xor bp,r8w` okumalarıyla XOR rolling-key ile çözülüyor.

**Emülasyon sonuçları (Unicorn, Y9 kurulumu: yığın 0x7FFF00000000, dönüş yığına,
tüm GP'ler geçerli işaretçi, RCX=yon, RDX=0x11, düşük bellek eşli, otomatik sayfa açma):**

| Varyant | YÖN=1 (duvara) | YÖN=2 (yem ye!) | adım/dispatch (yön2) |
|---|---|---|---|
| ORJ-VIRT | **7/7** | **14/14** | 161.602 / 809 |
| ORJ-ULTRA | **7/7** | **14/14** | 235.179 / 589 |
| ORJ-ULTRA-C1 | **7/7** | **14/14** | 219.986 / 626 |
| ORJ-ULTRA-C100 | **7/7** (sıralı!) | **14/14** (sıralı!) | 102.096 / 309 |
| V341-VIRT | **7/7** | **14/14** | 72.111 / 0* |
| V341-ULTRA | **7/7** | **14/14** | 134.011 / 95 |

\* V341'in dispatch'i `jmp rbx/rsi/rbp` (FF E3/E6/E5) değil — farklı işleyici mimarisi (3.5.1 taban).

**YÖN=2 olay zinciri (tam oyun semantiği):** dx[1] oku → dy[1] oku → g_px/g_py oku →
WrapPos(2,15) çağr → WrapPos(1,11) çağr → g_maze[+0x12] oku ('.') → **g_px=2 YAZ** →
**g_py=1 YAZ** → g_score oku(0) → **g_score=10 YAZ** → **g_maze[+0x12]=' ' YAZ** →
g_dots oku → **g_dots dec YAZ** → RAX=0 dön.
**Sıralı eşleşme 12/14** — 2 olaylık fark = g_px/g_py OKUMA SIRASI transpozu
(sohbetteki "füzyon YENİDEN SIRALAR — sıra-duyarsız eşleşme gerekir" dersinin canlı kanıtı;
ULTRA-C100'de bile sıralı 14/14).

## 4) STATİK UNPACK — PACK + ALL + 40MB V341 (Y22 5-adım)

### 4.1 ORJ packtheoutputfile (7.904.768 B)
- 5 sanal bölüm (.text/.rdata/.data/.pdata/.DI<) + paket .?&+ (0x7894EC)
- props TEK aday @dosya 0x4B6648 (RVA 0x8A1048) → PACKER_INFO @0x3AA20 → 5 gerçek akış
  (+11 çöp girişi — tablo 5 akışla biter, sonrası rastgele VM verisi)
- 5 LZMA akışı FORMAT_RAW (dict 1<<24, lc3 lp0 pb2) decode: 6144+4096+512+512+4.077.056 bayt
- **.text 5766/5766 = %100,0 birebir + OEP 0x13B0 32/32** (SIFIR fark!)

### 4.2 ORJ fileALLTRUE (11.542.016 B)
- 5 sanal bölüm + paket .W`L (0xB01574) → props @0x5DD161 → PACKER_INFO @0x5BE709 → 5 akış
- **.text 5566/5766 = %96,5 + OEP 32/32** — 200 baytlık 62 fark bloğunun TAMAMI bilinçli:
  - **20 import-thunk** (ff25/ff15 → e8) @0x2151-0x2580
  - **42 erken-thunk K5 ailesi**: `48 8b 3d <IAT>` → `5f e8 <thunk>` (mov rdi,[IAT] → push rdi; call)
    @0x105A, 0x1332, 0x1E45, 0x20F0, 0x21A7... — sohbetteki V337 nokta-114 deseninin birebir teyidi
  - **VM-jmp 0 blok** (MovePlayer bu konfigürasyonda seçilmemiş — File seçenekleri yalnız)
- **.pdata 2/216 = %0,9 → TAMAMEN ŞİFRELİ** (orijinal ilk kayıt 0x1020/0x13AC/0x3D8C akışta yok;
  çözülen `f66573a5aea5ba00...` rastgele görünümlü — loader koşu-anında yeniden yazar)

### 4.3 V341 ALL — test641.vmp.exe (40.344.064 B, kullanıcının 20dk/39MB şikâyeti)
- 7 bölüm: 4 sanal + .i7)0 (23MB sanal) + .i7)1 (tablo) + .i7)2 (40MB paket)
- props TEK aday @0x11880EE (RVA 0x287B2EE) → PACKER_INFO @0x12A97B → 6 gerçek akış
- **.text 5408/5766 = %93,8 + OEP 32/32 + VM bölümü 24.038.400 bayt decode**

## 5) IMPORT ŞİFRESİ — KNOWN-PLAINTEXT (Y17)

**Mekanizma:** `enc[i] = pt[i] XOR uint8(rotl32(key,i)+i)`, key = rand32() dosya-başına.

| Dosya | KEY | Konum |
|---|---|---|
| ORJ fileALLTRUE | **0x8083A827** | @0x74B800 (bilinen-düzmetin api-ms-win-crt-environment-l1-1-0.dll, i=0/8/16/24 dilimleri) |
| ORJ improtprotection | **0xE3AEAD25** | .rdata bölgesinde |
| (sohbet referansı: Test_64 3.5.1=0xADF33A3C, 3.9.4=0x7114E936) | | dosya-başına rastgelelik kanıtlandı |

**Çözülen string evreni (fileALLTRUE): 36.753 string**, içinde:
- **DLL seti:** KERNEL32.dll (×3 farklı konum), kernel32.dll, user32.dll, ntdll.dll,
  **sbiedll.dll (Sandboxie tespiti!)**, api-ms-win-crt-{environment,heap,locale,math,private,
  runtime,stdio,string}-l1-1-0.dll
- **Anti-debug sürücü seti (sohbetle BİREBİR AYNI):** sice.sys, ntice.sys, siwvid.sys,
  iceext.sys, syser.sys (SoftICE ailesi + Syser)
- **Nt/Zw API (22):** ZwQueryObject, ZwMapViewOfSection, ZwQueryInformationProcess,
  ZwQuerySystemInformation, ZwUnmapViewOfSection, ZwOpenFile, ZwSetInformationThread,
  ZwDelayExecution, **ZwCreateDebugObject**, ZwQueryInformationThread, ZwCreateSection,
  ZwProtectVirtualMemory, ZwQueryVirtualMemory, ZwOpenSection, ZwRaiseHardError, ZwClose,
  ZwWriteFile, ZwDeviceIoControlFile, ZwSetInformationProcess
- **Anti-analiz:** IsDebuggerPresent, VirtualProtect/Alloc/Free, **RtlVirtualUnwind**
  (istisna-tabanlı unpacker altyapısı), wine tespiti ("WiNe" stringi @0x171780)

**improtprotection (pack'siz, RSZ'li):** .text %96,8 — import thunk'ları (ff25→e8) dosyada
DOĞRUDAN görünür; 656 string ilk 2MB'da çözüldü (DLL adları 4,9MB'lık .f+! bölümünde).

## 6) KALAN VARYANT ANKETİ

| Varyant | .text | .pdata | Yeni bölümler | Not |
|---|---|---|---|---|
| memoryprotection | %100 | 297/512 | .FPa 6,4MB + .ffp + .y}n 6MB | MovePlayer NATIV |
| debugger_usermode | %100 | 297/512 | .sWF 5,3MB + .n#* + .k+D 5MB | |
| debugger_um_kernel | %100 | 298/512 | .!Jb 5,3MB + .68. + .,>> 5,1MB | |
| virtualization_tools | %100 | 296/512 | .0o3 5MB + .&ou + .[l# 4,9MB | |
| resourceprotection | %100 | 299/512 | .5.a (0x600 küçük) | |
| vmp_bos | %100 | 298/512 | .9$u (0x600 küçük) | hiçbir seçenek açık değil |

Bölüm adları her dosyada farklı rastgele (`.DI<`, `.7|>`, `.?&+`, `.sS_`, `.kN0`, `.W\`L`,
`.i7)0/1/2`, `.$K-`, `.,wJ0`...) → **bölüm adına güvenilmez, RSZ=0 kalıbına bakılır** (Y22 Adım 1).

## 7) BU TURDA YAZILAN ARAÇLAR (scripts/)

| Araç | İşlev | Yöntem kaynağı |
|---|---|---|
| `tc_analiz.py` | PE teşhis: bölümler/entropi/ilk-bayt/props/PACKER_INFO | Y30+Y22+Y16+Y15 |
| `tc_toplu.py` | 30 dosyalık toplu teşhis + ORJ/V341 oran tablosu | Y30 |
| `v364b_mutasyon_birebir.py` | Sıralı akış takibiyle mutasyon devirt + dal doğrulama + junk sınıflandırma | Y13 |
| `v364c_virt_emulasyon.py` | Unicorn emülasyon + doğal oracle + değer-değer + sıra-duyarsız karşılaştırma | Y9-Y12 |
| `v364d_statik_unpack.py` | 5-adım statik unpack (props→PACKER_INFO→LZMA→key→OEP) | Y22+Y17+Y18 |
| `v364e_import_fark.py` | Hızlı string evreni taraması + .text fark sınıflandırması | Y17+Y6.5 |
| `v364f_kalan_varyantlar.py` | RSZ'li varyant anketi + known-plaintext pencere taraması | Y17 |
| `yandex_indir.py` | cloud-api.yandex.net public indirme (OAuth'suz) | sohbet reçetesi |

## 8) AÇIK KALEMLER (sonraki turlar için)

1. **VEH değeri** — ALL koşu-anı kızlağının son parçası (Windows/x64dbg dökümü gerektirir)
2. **.pdata koşu-anı şifresi** — loader'ın çözücü rutini .FYP açık loader kodundan statik aranabilir
3. **ULTRA devirt C++ taşınması** — bu tur Python/Unicorn ile değer-doyrulama yapıldı;
   komut→talimat atfı (etiketleme) test641 korpusuna uygulanabilir
4. **debugger_usermode akış analizi** — ZwCreateDebugObject/IsDebuggerPresent kullanan
   anti-debug akışının emülasyonla izlenmesi
5. **improtprotection'ın 4,9MB'lık .f+! bölümündeki import tablosu** — zincir-filtre ile
   tam kayıt envanteri (bu tur ilk 2MB tarandı)
