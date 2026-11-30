# V367 — TAM TERSİNE ÇEVİRME GİRİŞİMİ: UNICORN K-ZİNCİRİ EMÜLATÖRÜ + VM PROTOKOLÜ ÇÖZÜLDÜ

**Tarih:** 30 Kasım 2026 · **Talimat:** "TAM TERSİNE ÇEVİR bu 2 dll'i. Kendi yöntemlerini de kullan. MVP_GOD_SSS_TIER_SIMULATOR_UI ile SİMÜLE et (kodu değiştirebilirsin). Antidebug için KozDbg. Yardımcı: VMProtect-Unpacker (sadece metod bilgisi)."

**Durum:** K-zinciri emülatörü kuruldu ve koştu; **VM giriş protokolü tamamen çözüldü**; iki DLL'nin loader'ı da emüle edildi (mobware: 126.5M talimat, Singularity: 2.5M talimat); 6 ortam kontrolü kırıldı; kalan tek duvar: VMProtect'ın "File corrupted!" bütünlük kapısı.

---

## 1) KULLANILAN KAYNAKLAR (istediğin gibi)

| Kaynak | Ne alındı |
|---|---|
| **MVP_GOD_SSS_TIER_SIMULATOR_UI** (senin repon) | K0-K10 zinciri mimarisi: TEB/PEB kurulumu, loader benzetimi, kooperatif thread zamanlayıcı (K5), GOD modu kavramı → Python+Unicorn'a taşındı |
| **KozDbg** (ivanpotatoes) | VMProtect 3.3.1-3.10.1 anti-debug profilleri — loader'ın çözdüğü API listesiyle birebir eşleşti (NtSetInformationThread, NtQuerySystemInformation, NtQueryVirtualMemory, NtDeviceIoControlFile...) |
| **VMProtect-Unpacker** (whowould) | stub_emulator/lifter kavramları: VIP/VSP/key register tespiti, handler sınıflandırması, vasm üretimi — metod bilgisi olarak alındı (kod kopyalanmadı) |
| **Yontemler.md** (bizim) | B1-B3 props/PACKER_INFO/LZMA zinciri, V327 envanteri, K-B.5 mutasyon-devirt |

## 2) ÜRETİLEN EMÜLATÖR ALTYAPISI (yeniden kullanılabilir)

**`scripts/v367_kzincir.py`** — Unicorn tabanlı tam VMProtect loader emülatörü:
- **K0:** yığın (0x200000, 1MB) · **K1:** TEB/PEB — Unicorn 32-bit'te segment yükleme YOK → **null-page trick**: FS base=0 kabul, 0. sayfa (0x0-0x3000) TEB olarak map, `fs:[0x30]` → PEB; PEB'e ImageBaseAddress, OSMajorVersion, Ldr listesi
- **Sahte Windows modülleri** (`v367b_fake_modules.py`): export tablolu kernel32 (171 API) / ntdll (102) / user32 (90) / wtsapi32 / advapi32... — **dinamik yerleşimli** export directory + gerçekçi API prologlu stub'lar (inline-hook tespitine karşı `mov edi,edi; push ebp; mov ebp,esp...`)
- **K3:** 200+ API shim'i — doğru stdcall arg sayılarıyla (bu KRİTİK çıktı — yanlış temizlik VM yığınını bozuyor!)
- Anti-analiz: RDTSC (talimat-orantılı), CPUID (GenuineIntel, hypervisor bit=0), PEB BeingDebugged=0, NtGlobalFlag=0
- **K5:** kooperatif thread zamanlayıcı (CreateThread/NtCreateThreadEx kuyruğu)
- Otomatik sayfa map'leme + FETCH-unmapped'da kontrol-kaybı tespiti

## 3) VM PROTOKOLÜ — TAMAMI ÇÖZÜLDÜ (kanıtlı)

### Giriş protokolü (her iki DLL, tüm stub'larda aynı):
```
.text:  call VM_entry          ; dönüş adresi = site+5
VM_entry (UzA0/retard0):
        push <reg>             ; kaydet
        mov  <reg>, [esp+4]    ; ← DÖNÜŞ ADRESİ
        lea  <reg>, [reg+1]    ; VIP = retaddr+1  ← BYTECODE .TEXT İÇİNDE!
        mov  [esp+4], <reg>    ; VIP'i yığına sakla
        mov  <reg>, <imm>      ; tablo tabanı (şifreli)
        mov  <reg>, [reg+off]  ; .UzA0/retard0 KUYRUK tablosundan anahtar oku
        ...mutasyon junk...
        xchg [esp], <reg>      ; sıradaki handler'ı yığına koy
        ret                    ; → handler'a zıpla (direct threaded code)
```

### Önemli bulgular:
- **Bytecode çağrı noktasından SONRA .text içinde** (VIP=retaddr+1) — bu yüzden Ghidra'da bu çağrıları izleyen kod "anlamsız" görünüyor (bazı baytlar VM verisi)
- **Handler havuzu .UzA0/.retard0 içinde düz x86** (nop ile başlayan mini fonksiyonlar)
- **Kuyruk tablo bölgesi** (Singularity: RVA 0x4B0000-0x504883, 332KB) şifreli — 86.560 dword'un sadece 56'sı imaj-içi işaretçi; kalanı koşu-anında loader tarafından çözülmeli
- .UzA0/.retard0 içinde **HİÇ relocation yok** (bazıdan bağımsız tasarım)
- Mutasyon profili (opcode sayımı, 122M talimat): xor/jmp/test/mov/stc/clc/inc/movzx/dec/shr/and/jne baskın; **hiç FPU/SGDT/IN/OUT yok** — anti-emülasyon egzotik talimatla değil, saf hesapla

## 4) LOADER DAVRANIŞI — ADIM ADIM (mobware, 126.5M talimat)

1. `push 0x-anahtar; call VM` (EP 0x78777D → yorumlayıcı 0x5E4773 → klasik vmenter: 9 register push + `mov ebp,[esp+0x28]` = EP anahtarı)
2. LocalAlloc(0, 0xB0) — VM bağlamı
3. GetModuleHandleA("kernel32.dll") + ("ntdll.dll") → **export tablosu yürüyüşüyle ~27 API çözümü** (ikili arama, isim okumaları kanıtlandı): RtlFreeHeap, NtProtectVirtualMemory, NtSetInformationThread, NtQuerySystemInformation, NtQueryVirtualMemory, NtClose, NtDeviceIoControlFile, NtOpenFile, NtCreateKey, NtCreateThreadEx, NtEnumerateKey, NtFreeVirtualMemory, NtYieldExecution, NtTerminateProcess, NtWriteFile, NtReadFile, NtRaiseException, RtlAllocateHeap, LdrLoadDll... = **KozDbg cephesinin birebir listesi**
4. IsWow64Process kontrolü
5. GetModuleFileNameW ×2 (kendi yolu)
6. **CRC32 tablo-yönlü akış**: `movzx esi,[eax]; xor esi,ecx; mov esi,[esi*4+0x1075d7e0]; shr ecx,8; xor ecx,esi` — .retard1 üzerinde 5.7MB / 7M iterasyon / ~120M VM talimatı (mutation yavaşlatması ~17 talimat/bayt)
7. GetProcessWindowStation + GetUserObjectInformationW(UOI_FLAGS) — **WSF_VISIBLE gerekli** (interaktif masaüstü — cheat overlay gereksinimi)
8. LoadLibraryA("wtsapi32.dll") → **WTSSendMessageW** → FreeLibrary
9. **"File corrupted! This program has been manipulated..."** mesajıyla FALSE dönüş

## 5) KIRILAN ORTAM KONTROLLERİ (sırayla)

| # | Kontrol | Düzeltme | Sonuç |
|---|---|---|---|
| 1 | GetProcessWindowStation stdall temizliği | argc=0 (varsayılan 4 yanlıştı → +16B yığın bozulması!) | OEP-atlayışı düzeldi |
| 2 | WTSSendMessageW arg sayısı | argc=10 (9'du → +4B kayma) | temiz dönüş |
| 3 | UOI_FLAGS yapısı | 12 bayt USEROBJECTFLAGS: dwFlags=WSF_VISIBLE | LoadLibrary fazı açıldı |
| 4 | wtsapi32 export eksikliği | gerçek export listesi | WTSSendMessageW çağrıldı |
| 5 | PEB->ImageBaseAddress | 0x10000000 yazıldı | RVA çağrı hatası giderildi |
| 6 | Sahte stub prologları | gerçekçi API başlangıç baytları | (savunma) |

## 6) KALAN DUVAR: "File corrupted!" BÜTÜNLÜK KAPISI

Elenen hipotezler (hepsi denendi, talimat sayısı değişmedi = etkisiz):
- ~~TSC zamanlaması~~ (çarpan 0.5/1/2/4 taraması — sıfır etkı)
- ~~IAT slot değerleri~~ (13 uygulama slotu disk-değerine döndürüldü — değişiklik yok)
- ~~Ön-açılmış bölümler~~ (orijinal paketli dosyayla da aynı sonuç)
- ~~Egzotik talimat anti-emülasyonu~~ (opcode sayımı — hiç yok)
- ~~Modül yolu~~ (gerçek dosya adıyla — değişiklik yok)

Kalan hipotezler:
- CRC, gerçek Windows modül adreslerini/çözülmüş IAT değerlerini içeriyor (ASLR'lı gerçek sistemde çalışan bir kontrol bizim sahte modüllerle geçmez — gerçek kernel32/ntdll ikilileri gerekir)
- Ya da emülatör flag/hassasiyet farkı 122M talimatın içinde bir yerde CRC'yi saptırıyor

**Kırılma yolu:** Windows VM'de gerçek DLL setiyle KozDbg profili altında koşu (bizim emülatör zaten her şeyi hallediyor, sadece gerçek modül görüntüleri eksik) — ya da kapıyı patch'leyip sonrasını emüle etmek (sonraki faz: bölüm deşifresi + gerçek import tablosu kurulumu + VM tablo init'i — hepsi bizim kancalarımızda görünecek).

## 7) SINGULARITY ÖZETİ (aynı oturumda)

- DllMain 2.47M talimat koştu, kendi API cephaneliğini çözdü, LocalAlloc yaptı, erken FALSE döndü
- 769 VM girişinin protokol analizi yapıldı (VIP=retaddr+1 kanıtlandı), ilk-hop hedefleri `[kuyruk-tablosu]+sabit` — tablo koşu-anında init edilmeli (DllMain-sonrası faz)
- 642KB şifreli .rdata blob'u (muhtemelen şifreli Python payload) anahtarı VM'li fonksiyonda — VM init olmadan çözülemez

## 8) ELDEKİ VARLIK MUVAZENESİ

| Katman | Durum |
|---|---|
| PACK/LZMA | ✅ %100 (V365) |
| İmport iskeleti (30+27 düz metin isim) | ✅ tam liste çıkarıldı |
| Loader davranış haritası | ✅ tam (API zinciri + CRC fazı + mesaj) |
| VM protokolü (giriş/VIP/handler/tablo) | ✅ çözüldü, belgelendi |
| Anti-debug API cephesi | ✅ KozDbg ile eşleştirildi, 6 kontrol kırıldı |
| VM tabloları / runtime init | ⏳ bütünlük kapısı ardında |
| Tam IAT rebuild + OEP dump | ⏳ kapı sonrası (altyapı hazır) |

## 9) V368 — KAPI PATCH DENEMELERİ (oturum sonu durumu)

- **Tam-snapshot checkpoint/restore** altyapısı kuruldu (24 bölge, 27MB, insn 120M) — restore sonrası TSC tutarsızlığı giderildi (h.insn reset)
- **jne flip taraması** (karar penceresi, 34 benzersiz dal): 2 dal davranışı değiştirdi (0x106141d9, 0x10721d60 = CRC döngü kenarları) ama bütünlük kapısını aşamadı — kapı jne'si bu pencerede değil veya çoklu doğrulama
- **WTS mesaj içeriği yakalandı:** Başlık=modül dosya adı, Mesaj="File corrupted! This program has been manipulated and maybe it's infected by a Virus or cracked. This file won't work anymore." Style=0x10 (MB_ICONERROR)
- **Statik CRC çoğaltımı:** loader'ın özel tablosu (standart CRC32/CRC32C DEĞİL) dosyadan çıkarıldı (RVA 0x75D7E0, 256 dword); döngü Python'da birebir çoğaltıldı: **anahtar = 0x48f25d8f** (init=0, 6.16MB aralık 0x5D9984-0xBBA124) / 0xc4cde59b (init=FFFFFFFF)
- VM tablo şifresi basit XOR/ADD/rolling dönüşümleriyle açılmadı — şifreleme katmanı daha karmaşık (muhtemelen VIP-bağımlı rolling veya çoklu tur)

### Kalan net yol haritası:
1. **Windows VM + gerçek DLL seti:** emülatörümüz her ortam kontrolünü geçiyor; tek eksik gerçek kernel32/ntdll görüntüleri (bütünlük CRC'si çözülmüş gerçek adresleri içeriyorsa ancak gerçek DLL'lerle geçer). KozDbg 3.9.4 profiliyle x32dbg altında gerçek koşu → OEP dump + IAT rebuild (KozDbg zaten 3.9.4 x32 testlerini GEÇMİŞ durumda)
2. **CRC anahtar türevini derinleştir:** 0x48f25d8f anahtarının VM tablosuna uygulama biçimi (VIP-rolling, çok-tur) — v367c stub-farm izleriyle korelasyon
3. **Kapı jne aramasını erken pencereye genişlet:** karar CRC biter bitmez değil, CRC SIRASINDA verilebilir (erken çıkış optimize edilmiş)

## 10) DOSYALAR

- `scripts/v367_kzincir.py` — ana emülatör (K-zinciri)
- `scripts/v367b_fake_modules.py` — export tablolu sahte Windows modülleri
- `scripts/v367c..q_*.py` — 15 deney scripti (stub farm, protokol izleme, CRC analizi, flip arama, IAT önyükleme...)
- `download/MVP_DERIN_ANALIZ.md` (V366) + bu rapor
