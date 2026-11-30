
---

## §57 — V366 DERİN ANALİZ: "Ne çözmüşsün?" dürüst muhasebesi (30 Kasım 2026)

**Tetik:** Kullanıcı Ghidra'da Singularity_final.UNPACKED.dll'yi açtı → "anlamsız, şifreli stringler var".

**Bulgular (kanıtlı):**
1. PACK/LZMA katmanı %100 çözüldü (doğru) — ama UNPACKED görüntü VMProtect-SONRASI haldir.
2. VIRTUALIZATION çözülmedi: Singularity 769, mobware 515 benzersiz VM girişi (her biri 1 kez çağrılan). VM entry kanıtı: `nop; push ebp; mov ebp,[esp+4]; jmp <zincir>`. Zincir sanal-stack işleyicilerine (`mov [esp+4],ebx`) iniyor. Fonksiyonların ~%52 / ~%20'si VM'de.
3. MUTATION çözülmedi: junk-opcode %3.22 / %3.00 (MSVC normali %0.3-0.8). Çağrı çevresinde dec esp/daa/lahf/sbb junk — Ultra izi.
4. IMPORT koruması çözülmedi: import tablosu iskelet (20 DLL×1), IAT değerleri .UzA2 paket bölümüne işaret ediyor, .text'te FF15→IAT sıfır → tüm API çağrıları VM stub'larına yönlenmiş.
5. Singularity .rdata'da 657KB blok-şifreli blob (histogram düz, XOR yok) → muhtemelen şifreli Python payload; anahtar VM'li fonksiyonda. mobware 0x124000 "şifreli" bölgesi aslında FLOAT64 koordinat dizisi (entropi yanılgısı).
6. TLS gizli (CallbacksRVA→.data, runtime doluyor), .UzA1 loader + sürücü zinciri statikte etkisizleştirilmedi.

**Gerçek çözülme yüzdeleri (statik):** Singularity ~%48, mobware ~%78. Önceki "ÇÖZÜLDÜ %100" ifadesi PACK katmanı için doğruydu, genel okunuşta fazla iddialıydı.

**Üretim:** MVP_DERIN_ANALIZ.md, SINGULARITY_vm_girisleri.txt (769), MOBWARE_vm_girisleri.txt (515), 7 kanıt scripti (scripts/v366_*.py).

**V367 planı:** runtime dump (Windows VM) → IAT rebuild + OEP; .FYP handler semantiğinden statik VM lift; payload anahtarı VM lift sonrası.

---
## §58 — V367/V368: UNICORN K-ZİNCİRİ EMÜLATÖRÜ + VM PROTOKOLÜ + KAPI ANALİZİ (30 Kasım 2026)

Simulator (K0-K10) mimarisi Python+Unicorn'a taşındı; KozDbg + helper metod bilgisiyle güçlendirildi.

**Kanıtlı bulgular:**
1. VM protokolü çözüldü: VIP=retaddr+1 (.text içinde bytecode!), xchg/ret direct-threaded dispatch, kuyruk tablo bölgesi .UzA0/.retard0 sonunda şifreli (reloc YOK).
2. Loader emüle edildi: mobware 126.5M talimat (DllMain tam tur), Singularity 2.5M. 27 anti-debug API çözümü kanıtlandı (KozDbg listesiyle birebir).
3. 6 ortam kontrolü kırıldı: GetProcessWindowStation stdcall-0, WTSSendMessageW argc=10, UOI_FLAGS WSF_VISIBLE, PEB ImageBaseAddress, gerçekçi stub prologları, wtsapi32 exportlar.
4. WTS mesajı yakalandı: "File corrupted! ... cracked" — VMProtect bütünlük kapısı.
5. CRC statik çoğaltıldı: özel tablo (0x75D7E0), anahtar=0x48f25d8f (6.16MB, init=0). Tablo şifresi basit dönüşümlerle açılmadı.
6. jne-flip (34 dal) + tam-snapshot checkpoint/restore altyapısı — kapı çoklu-doğrulamalı çıktı.

**Üretim:** 22 script (v367_kzincir + v367b fake_modules + 20 deney), MVP_V367_EMULASYON.md.
**Sonraki:** gerçek Win DLL seti ile emülatör (tek eksik bu) veya KozDbg altında gerçek koşu → OEP dump.
