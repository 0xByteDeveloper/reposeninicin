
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
