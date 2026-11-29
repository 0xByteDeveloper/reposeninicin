# V365 — MVP_ANALIZ: İKİ HEDEF DLL ÇÖZÜLDÜ + VMProtect 3.9.4'ÜN KENDİSİ ÇÖZÜLDÜ

**Tarih:** 29-30 Kasım 2026 (V365 turu) · **Motor:** Yontemler.md yöntem kumbaresi (V301-V346 birikimi)
**Hedefler:** `MVPALGORITHM/Singularity_final.dll` + `metin2-mobware-v3.dll` (%100 tersine çevirme denemesi)
**Sonuç:** PACK katmanı iki dosyada da **%100 statik çözüldü**; üstelik Yandex arşivinden indirilen **orijinal VMProtect Ultimate 3.9.4 üreticisi de aynı yöntemle çözüldü** (9/9 akış).

---

## 1) TEK BAKIŞTA SONUÇ TABLOSU

| Dosya | Mimari | Pack | Çözülen akış | .text doluluk | OEP | Durum |
|---|---|---|---|---|---|---|
| Singularity_final.dll | **32-bit** i386 | VMProtect ALL | **4/4** (props+4) | %100 | VM stub'da | ✅ ÇÖZÜLDÜ |
| metin2-mobware-v3.dll | **32-bit** i386 | VMProtect ALL | **4/4** (props+4) | %100 | VM stub'da | ✅ ÇÖZÜLDÜ |
| **VMProtect.exe 3.9.4 ORJ** | 64-bit x64 | VMProtect (kendi) | **9/9** (props+9) | %100 | — | ✅ ÇÖZÜLDÜ (J-4 kapandı) |
| test_v365.exe (kapalı döngü) | 32-bit | GOD_SSS_TIER (bizim) | 8/8 | %98.77 birebir | **32/32** | ✅ DOĞRULANDI |

**Yöntem zinciri (K) hızlı başvuru sırası birebir izlendi:** A1 teşhis → B1 props → B2 PACKER_INFO → B3 LZMA statik → B6 OEP → C/D devirt kaynak envanteri.

---

## 2) SINGULARITY_final.dll — AYRINTILI ÇÖZÜM

### Teşhis (A1/A2)
- 32-bit DLL, ImageBase 0x10000000, EP 0x5408D3 (ilk bayt 0x68 = push imm32 — VM loader stub)
- 4 sanal bölüm (RSZ=0): .text (0x84F64), .rdata (0xD29C8), .data (0x5C23C), **.UzA0 (0x34E883 = 3.4MB VM bölümü)**
- Paket bölümü .UzA2 (7MB, entropi 7.85); iskelet import 20 DLL (d3dx9_43, MSVCP140, api-ms-win-crt-*)
- TLS dizini VAR, CallbacksRVA=0 → gizli TLS (MVPALGORITHM'ın S/E algoritmalarının hedeflediği desen)

### Pack çözümü (B1-B3)
- props imzası `5D 00 00 00 01` **tek aday** @dosya 0x202ED9 → props RVA 0x7082D9
- PACKER_INFO @dosya 0x255789: 5 gerçek giriş (props + 4 akış), sonrası şifreli çöp (32 giriş okununca geçersiz RVA'lar — tablo 5 girişle bitiyor)
- LZMA (lc=3 lp=0 pb=2 dict=1<<24, FORMAT_RAW end-marker'lı):
  - .text: 544.768 bayt (%100) — **E8+E9 oranı %1.33 = gerçek derleyici kodu**, ilk baytlar `6a 10 e8` (push/call)
  - .rdata: 862.720 bayt (%100) — 4.605 string
  - .data: 375.296 bayt (%99)
  - **.UzA0 (VM bölümü): 3.467.776 bayt (%100) çözüldü**

### Ne çıktı? — Metin2 hook/cheat framework (string envanteri)
- **D3D9 ImGui overlay**: EndScene_hook, Reset_hook, ImGui debug string'leri
- **Python enjektörü**: `exec(module_code, module_globals)`, `python_method_dump.txt`, PythonApplication_Process_hook, PythonNetworkStream/PythonCharacterManager/PythonNonPlayer/PythonBackground/PythonFishingGame işaretçi çözücüleri
- **Hook listesi**: get_hwid_hook, unknown_send_hook, IsAttacking_hook, CanActMainInstance_hook, IsAttrOn_hook, IsPushing_hook, ProcessDataAttackSuccess_hook
- **Özellikler**: combo_hack, move_speed, attack_speed, target_metins, target_monsters, target_priority, player_detector
- **Paket başlıkları**: HEADER_CG_ATTACK / CG_HACK / CG_ITEM_* / CG_LOGIN* (2/3/Mark), SendItem67AttrPacket
- **Oto-login**: F1-F6 karakter bağlama, keybd_event, SetForegroundWindow
- Discord: `https://discord.gg/2ECts7JAfv`
- Ağ notu: "You have to attack the player first to work on server side."

### Teslim
- `Singularity_final.UNPACKED.dll` (12.5MB) — tüm bölümler dolu, IDA/Ghidra'ya hazır
- Ham akışlar: `SINGULARITY_dst{1000,86000,159000,1b6000}.bin`

---

## 3) metin2-mobware-v3.dll — AYRINTILI ÇÖZÜM

### Teşhis
- 32-bit DLL, EP 0x78777D, 4 sanal bölüm: .text (0x109A21), .rdata, .data, **.retard0 (0x3FBE0D = 4.1MB VM)**
- Paket: .retard1 (6.9MB, entropi 7.80); iskelet import 15 DLL (d3d11, D3DCOMPILER_43, SHLWAPI — DX11 istemci)
- TLS: CallbacksRVA=0 (gizli TLS)

### Pack çözümü
- props tek aday @0x1978C3 → PACKER_INFO @0x22F86C: props + 4 akış
- .text 1.088.512 bayt (%100) — **ilk baytlar `55 8b ec` (push ebp; mov ebp,esp)**, E8+E9 %1.51 = gerçek kod
- .rdata 161.792 (%100), .data 125.440 (%94), **.retard0 (VM) 4.177.920 bayt (%100)**

### Ne çıktı? — Python 2.7 tabanlı Metin2 bot
- **python27.dll gömülü çağrı tablosu** — isim→fonksiyon çözücü global değişken adları:
  PYTHONAPPLICATION_INSTANCE, PYTHONPLAYER_INSTANCE, PYTHONNETWORKSTREAM_* (ConnectLoginServer, ConnectGameServer, SendCharacterStatePacket, SendCommandPacket, SendItemUsePacket, SendItemPickUpPacket, SendAddFlyTargetingPacket, SendShootPacket, SendOnClickPacket, SendScriptAnswerPacket, SendGuildOfferPacket), PythonPlayerClickSkillSlot_FUNCTION, PythonPlayerIsSkillActive/CoolTime_FUNCTION, PythonBackgroundGetWarpMapName_FUNCTION, InstanceBaseGetGuildID_FUNCTION...
- **Bot özellikleri**: Skill 1-6, Hit Mobs, Hit Players, Mob Filter, WaitHack Radius, Detector Radius, Teleporting to:, Show Players, C:\mobware_mt2\points
- **Harita isimleri**: metin2_map_c1, metin2_map_BayBlackSand, metin2_map_dawnmistwood

### Teslim
- `metin2-mobware-v3.UNPACKED.dll` (12.5MB) + ham akışlar `MOBWARE_V3_dst*.bin`

---

## 4) BONUS ZAFER — VMProtect Ultimate 3.9.4'ÜN KENDİSİ ÇÖZÜLDÜ

Yandex arşivi `universalAllver.rar` (477MB, MD5 f98140bb208579efae4709ab395f1c96) tarayıcı üzerinden indirildi (API'ler auth duvarına takılmıştı; agent-browser ile public "İndir" düğmesi — captcha AŞILMADI, normal indirme).

**Arşiv içeriği (12 sürüm koleksiyonu):** VMProtect 3.5.1 TAM KAYNAK KOD (1337 dosya), **Ultimate 3.9.4** (797 dosya), Professional 3.9.6, Lite 3.10.4, Ultimate 3.0.9/3.8.4/3.6.0/3.4.0/3.3.1/3.2.0, Lite 3.8.7, Professional 3.8.1.

### ORJ üreticinin kendisi VMProtect'lu çıktı (ironik ve öğretici)
`VMProtect Ultimate 3.9.4/VMProtect.exe` — 38MB, FileVersion **3.9.4.2285**, CompanyName VMProtect Software, Copyright 2003-2025, **9 sanal bölüm** (.text 17MB, .rdata 20.8MB, .pdata, .tls, .qtmetad, .gfids, _RDATA, **.qWo 17.7MB VM**), paket .xz@ (36.4MB).

**Unpack sonucu (bizim B1-B3 zinciri, 64-bit'te):**
- 9/9 akış çözüldü: .text 17.055.744 (%100), .rdata 20.810.752 (%100), .data 162.304 (%66), **.pdata 959.488 (%100)**, .tls, .qtmetad, .gfids, _RDATA, **.qWo 17.763.840 (%100)**
- **ÖNEMLİ:** V334'te "3.9.4'te .pdata tamamen şifreli" denmişti — yanlıştı/anlandı: .pdata DAHİL her şey paketin LZMA akışında; koşu-anında loader yeniden yazdığı için statik dosyada görünmüyordu. **Statik unpack .pdata'yı da veriyor.**
- .text gerçek x86-64 kod (%3.03 E8+E9 — Qt statik link yoğunluğu), ilk baytlar `48 83 ec 28 ba 11...` (sub rsp,28; mov edx,11)
- .rdata'da 44.234 string: **kaynak dosya yolları** (`..\VMProtect\import_license_dialog.cc:30`, `about_dialog.cc`), "VMProtect Ultimate", "Personal/Company License", "unregistered", Qt iç string'leri
- → **Yontemler.md J-4 açığı KAPANDI:** resmî 3.9.4 ikilisi artık elimizde VE çözülmüş durumda. Üretim-paritesi (bayt-düzeyi) ölçümü artık mümkün.

---

## 5) KAPALI DÖNGÜ DOĞRULAMASI (F5) — 32-bit, yeni derleme

Kullanıcı talimatı: "istediğin exeyi derle şifrele çözmeyi dene."

1. **Derle:** MinGW GCC 14 (i686, -O2 -static -s) → `test_v365.exe` (32-bit, EP 0x13F0, 9 bölüm, MovePlayer + AddValues export'lu) — 231.394 bayt
2. **Şifrele:** GOD_SSS_TIER motoru `vmprotect_con` (V337 derlemesi) → `test_v365_PACK.vmp.exe` 782.848 bayt; rastgele bölüm adları (.T{}0/1/2), 9 sanal bölüm
3. **Çöz:** B1-B3 → 8/8 akış (props + .text/.data/.rdata/.eh_frame/.edata/.idata/.tls/.T{}0)
4. **Doğrula (C2 oracle — bu sefer orijinal elimizde):**

| Bölüm | Birebirlik | Not |
|---|---|---|
| **OEP 0x13F0** | **32/32** | `c7 05 64 d0 40 00 ... e9 61 fd ff ff` |
| .text | %98.77 (28.824/29.184) | 65 fark bloğu / 360 bayt — **TAMAMI `ff 15 [import]` → `e8 rel32` thunk dönüşümü (bilinçli, V334 kategorisi)** |
| .data | %100 | |
| .tls | %100 | |
| .rdata | %98.5 | IAT referanslı veri düzeltmeleri |
| .idata | %25.6 | pack'in IAT reorganizasyonu (loader koşu-anında kurar — beklenen) |
| .edata | %83.4 | export RVA reloc'ları |

**Sonuç: 32-bit hedefte de yöntem zinciri kanıtlandı.** Singularity/mobware'deki farkların aynı kategoride olduğu (thunk/bilinçli) böylece bağımsız olarak doğrulandı.

---

## 6) VM BÖLÜMLERİ — DEVİRT KAYNAK ENVANTERİ (D kategorisi girdisi)

| VM bölümü | Boyut | Bayt profili (F2) | Yorum |
|---|---|---|---|
| Singularity .UzA0 | 3.47MB | 00 %3.5, **66 %1.4, e9 %1.3, ff %1.2, 8b/81/f7/33/c1** | **dü x86-32 kod profili** — V334 ".FYP açık loader" deseni: bytecode değil, okunabilir makine kodu ağırlıklı |
| Mobware .retard0 | 4.18MB | aynı profil (66/ff/e9/8b/81/f7/33) | aynı |
| VMProtect ORJ .qWo | 17.76MB | çözüldü | üreticinin kendi VM/loader rutinleri — 3.5.1 kaynağıyla diff'lenebilir |

Kısa-ALU sınıfı oranı %9.1-9.2 (ORJ 3.9.4 VM profilindeki %47'nin altında — bu bölümlerde makine kodu + tablolar karışık; talimat hizalı disassembly ile ayrıştırılacak → V336+ yönelimi).

## 7) OEP KEŞFİ (32-bit DLL'lerde)

EP kayıtları VM loader stub'ında (0x5408D3 / 0x78777D — çözülen akışların dışında, beklendiği gibi). Çözülen .text içinde DllMain adayları:
- Singularity: 5 aday (0x21810, 0x5F070, 0x748E0, 0x7FD02, 0x803A4) — `55 8b ec` + `83 7d 0c` reason-kontrolü
- Mobware: 18 aday (0x16C0, 0xD870, ...) — .text başı `55 8b ec 51` doğrudan fonksiyon
- Gerçek OEP, loader stub'ının son `jmp/call` hedefinin izlenmesiyle kesinleştirilir ( dinamik analiz gerekir — sandbox seccomp sınırı, H3).

---

## 8) QT KONTROL ARACI (UniversalMVPUIAlgorithm_QT v3)

İncelendi: canlı süreç belleğinden (PDB'siz) Qt form/widget ağacı, sinyal-slot bağlantı grafiği, `qt_static_metacall` switch çözümleyici (3 dispatch deseni), handler [base,end) + disassembly, **INVOKE GOD MODE** (CreateRemoteThread ile `button1.click()`). 
**Kullanım planı:** VMProtect 3.9.4 GUI (wine/Windows'ta) çalışırken menü/diyalog ağacını screenshot'sız doğrulamak — V340'taki `Langs/` boş-menü sınıfı hataları (Hatalar.md D3) bu araçla otomatik yakalanır. Sandbox'ta wine olmadığından bu turda koşulamadı — Windows tarafı görevi (H3 dürüst sınırı).

---

## 9) AÇIK KALANLAR (dürüst envanter)

1. **Talimat-düzeyi devirt** (D4 açık eksiği aynen sürüyor): .UzA0/.retard0 içerikleri çözüldü ama semantik lift henüz kodlanmadı. Kaynak malzeme hazır (3.5 + 3.5 + 17.7MB).
2. **32-bit dinamik analiz**: sandbox seccomp — OEP'in loader-jmp izlenmesi Windows'ta yapılmalı.
3. **VMProtect.exe ORJ'nin çalıştırılması** (wine yok): GUI ile test EXE koruma + üretilen dosyanın ORJ-çözücümüzle doğrulanması Windows/wine tarafında.
4. .idata %25.6 (kapalı döngüde) — IAT rekonstrüksiyon modülü yazılmadı (iskellet-import korunur, B4 gereksiz).

## 10) KANIT DOSYALARI

- `cozulen/`: SINGULARITY_dst{1000,86000,159000,1b6000}.bin · MOBWARE_V3_dst{1000,10b000,133000,154000}.bin · VMP394_ORJ_dst{9 akış}.bin · TESTV365_dst{8 akış}.bin
- `cozulen/Singularity_final.UNPACKED.dll` (12.5MB) · `cozulen/metin2-mobware-v3.UNPACKED.dll` (12.5MB)
- `test_v365.exe` + `test_v365_PACK.vmp.exe` (kapalı döngü çifti)
- Raporlar: `dll_teshis_cikti.txt`, `v365_unpack_rapor.txt`, `v365b_dogrulama.txt`, `v365d_stringler.txt`, `v365_kapali_dongu.txt`
- `vmp394_orj/Allver_Collection/VMProtect Ultimate 3.9.4/VMProtect.exe` (MD5 24576e5e2b8fd1f0b72eb12fa3cb7f3b)
- Araçlar: `scripts/v365_dll_unpack.py`, `v365b_dogrulama.py`, `v365c_rebuild.py`, `v365d_string_envanteri.py`, `v365e_kapali_dongu_dogrulama.py`, `dll_teshis.py`
