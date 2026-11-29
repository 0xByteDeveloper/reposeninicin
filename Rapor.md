# Rapor.md — 0xByteDeveloper GitHub Portföyü DERİN TARAMA RAPORU

**Tarama tarihi:** 2026-11-29 · **Tarayan:** Z.ai deepscan agent (MAXWORK DEEPSCAN)
**Yöntem:** GitHub REST API (token ile), tüm repoların metadata + dil istatistiği + README + tam dosya ağacı (recursive tree) + son commit + tag'leri çekildi.
**Ham veri:** `work/github/repos_full.json` (tarama anındaki tam anlık görüntü)

---

## 0) HESAP ÖZETİ

| Alan | Değer |
|---|---|
| Kullanıcı | 0xByteDeveloper |
| Görünen ad | Alien Tech (zalgo yazımlı) |
| Toplam repo | **28** (çoğu public; MyRepo, MVPALGORITHM, ZaiAgenticPC, GamePointable private — token sahibi olduğu için görüldü) |
| Ağırlıklı dil | C++ (ezici çoğunluk), Python, HTML, C |
| Faaliyet dönemi | 2026-05 (aliens) → 2026-11-29 (bugün, devam ediyor) |
| Rate limit | 5000/saat (fine-grained PAT, `allows_permissionless_access`) |

**Portföyün tek cümlelik özeti:** Kullanıcı, **VMProtect korumalı yazılımları teşhis eden, tersine çeviren ve VMProtect 3.5.1 kaynak kodundan 3.9.4-davranışlı motor üreten** bir tersine mühendislik ekosistemi kuruyor; bunun yanında ImGui/Qt UI analiz SDK'ları, binary analiz motorları ve oyun (Metin2) otomasyon sistemleri geliştiriyor.

---

## 1) PROJE AİLELERİ (repo repo detay)

### A. VMProtect Tersine Mühendislik ÇEKİRDEĞİ (en kritik 6 repo)

#### A1. `TersineCevirici` ⭐ (C++, 1.4MB, 36 dosya) — DEVIRTUALIZER ARACI
- **Ne işe yarar:** VMProtect 3.9.4 korumalı PE'den mutasyon gövdesinden orijinal talimat dizisini birebir çıkarır, sanallaştırılmış fonksiyonu Unicorn emülasyonuyla doğal yürütmeyle (oracle) değer-değer doğrular.
- **Doğrulanmış sonuçlar:** `Test_64_mutation.vmp.exe` → MovePlayer **42/42 talimat, 3 dal hedefi, 9 RIP-göreli sembol** birebir. `Test_64_moveplayer_virtualization.vmp.exe` → **111.170 adımlık VM yürütmesi, 51 komut-dispatch, 12/12 konuk olayı** oracle ile eşleşti.
- **7 alt komut:** `girisler` (varyant teşhisi) · `mutasyon` (statik devirt) · `vmtrace` (emülasyon izleme) · `oracle` (doğal karşılaştırma) · `etiket` (komut→tip semantik etiketleme, 4/4 varyant C++↔Python birebir: VARSAYILAN 51, c100 8, ultra 859, ultra_c100 23 komut) · `avtuzak` (AV-tuzak aday tarayıcı) · `unpack`/`unpack-tam` (OEP otomatik statik unpack).
- **Kritik dosyalar:** `YONTEM.md` (A.1-A.10 yöntem zinciri + B.1-B.6 yükseltme farkları), `TersineCevirici.md` v3.0 (§0-§20 tam bilgi tabanı), `3_9_4_ALL.md` v2.0 (ALL anatomisi), `SOHBET_DERSLERI.md` (chat 40ecabba ders defteri), `tc_*.cpp` modülleri, `libcapstone.so.5`.
- **Not:** Kullanıcının talimatı: "TersineCevirici isimli repomdan da yardım alabilirsin yöntemler yetersiz kalırsa" — kaynak kodu analizlerde kullanılacak.

#### A2. `MVP_REVERSE` (günlük repo, 4 dosya) — ÇALIŞMA GÜNLÜĞÜ + CHECKPOINT
- `WORKLOG.md` (82KB): XProtect + UO koruma matrisi kronolojisi V14→V293
- `WORKLOG2.md` (102KB): **V312→V337 VMProtect-Allver ana zinciri** — her turun istek/tamamlanan/engel/devam-notu kaydı. Tüm yöntemlerin birincil kronolojik kaynağı.
- `CHECKPOINT.md`: V329 kontrol noktası (kayıp kurtarma + yeniden üretim durumu)
- **Amaç:** "çalışma ortamı sıfırlansa bile işin nerede kaldığı kaybolmasın" — kod ve kanıt MyRepo'da.

#### A3. `GOD_SSS_TIER_MVP_3.5.1_TO_VMP3.9.4` (Shell, 44MB) — YÜKSELTME PROJESİ V337
- **İçerik:** `src_patched/` yamalı tam 3.5.1 kaynak ağacı (**125 yama noktası**, V312-V337 zinciri), derlenmiş Linux-native `vmprotect_con` (19,5MB), `build_v337.sh` derleme betiği, `yama_kayitlari.json` (yama envanteri), `v337_kanit/` kapalı-döngü kanıtları.
- **Amaç:** 3.5.1 motorunu davranışsal olarak 3.9.4'e yaklaştırmak. 125 nokta: rastgele bölüm adı, VM Version/Instances/Complexity, fonksiyon Complexity, RandomSeed, yeni komutlar (BMI2/MOVD-MOVQ), early-thunk (nokta 114), bytecode şifresi (nokta 115)...

#### A4. `MyRepo` 🔒 (private, ~1GB!, 2651 dosya) — ANA DEPO
- **En büyük repo.** Son commit: "V344: GUI'Lİ TAM PAKET — VMProtect.exe 53MB (statik Qt 5.15.9) + Console + SDK + langs + ornekler; V343 motoru (1.30x OR...)"
- **Kritik dizeler:** `MVPReverse/` (TestDll.cpp + 4 vmp'li DLL varyantı: mut/virt/ultra/ultra_pack + mvpreverse/mvpreverse2/mvpdevirt/mvplive Python scriptleri + UNPACK_MATRIX_STATUS.md), `MVPReverseV3/` (Test.cpp + VMP_3.5.1 + build betikleri), `v341_surum`...`v344_surum/` (derlenmiş Windows paketleri), `upload/YEDEK_V33*/` (kanıt paketleri), `scripts/` (zai_chat_extractor.py + tüm v32x analiz betikleri), `FILE_REGISTRY.md` + `MEMORY_CARD.md`.
- **Ders:** Bu repo V313'te kazara silinme yaşadı (git add -A + force push) → 83 commit, 4559 dosya reflog ile kurtarıldı. **Bu repoya asla force-push yok.**

#### A5. `ReverseALL` (3 dosya) — 3.9.4 CONFIG ÇIKARIMI
- `Config_info.md` (17KB) + `Config_info_ozellik_matrisi.csv` + `FULL_System.json` (776KB) — VMProtect GUI Options yapılandırmasının (Virtual Machine/File/Detection/Additional sekmeleri) tam matris çıkarımı.

#### A6. `MVP_VMP_ALGORTIHM` (HTML, 82KB) — 11 SÜRÜM UI ENVANTERİ
- `VMProtect_UI_yapisi_v311.html`: 11 VMProtect sürümünün UI ağacı (Tab liste: Project/Functions/Details; Project → Functions for protection/Licenses/Files/Options; Options → Virtual Machine/File/Detection/Additional/Messages...) tek HTML'de.
- `vmp_ui_json/`: 11 sürüm için canlıTarama + ui ağacı + kanıtlar JSON.
- **Yöntem:** UniversalMVPUIAlgorithm_QT (V307 statik-Qt tespit yamasıyla) canlı tarama + RAM menü taraması.

### B. UI ANALİZ SDK'LARI (3 repo)

#### B1. `UniversalMVPUIAlgorithm` (C++, 58MB) — IMGUI ANALİZ SDK
- ImGui tabanlı menülü herhangi bir EXE'nin süreç belleğini derin analizle tarar: formlar, widget'lar (Button/Checkbox/SliderFloat/Combo...), **kod adresleri (base/end) + handler disassembly'si** PDB OLMADAN.
- Heap'te `ID == ImHashStr(Name)` invariant'ıyla ImGuiWindow nesneleri bulur; ImGuiContext keşfi + sürüm canlı bellekten doğrulanır; CRC32 tablo parmak izleriyle ImGui dönemi tespiti; string xref haritası (RIP-relative LEA + call/jmp rel32 + push imm + movabs); .pdata (RUNTIME_FUNCTION) analizi.
- d3d9/d3d10/d3d11/d3d12/OpenGL/Vulkan render-agnostic.
- Son commit: "Hasat v2.18: dedup anahtarına tag + kalıcı hot kuyruğu + g-katman önceliği (1M hacim yolu aktif). Korpus 114K → 306K."

#### B2. `UniversalMVPUIAlgorithm_QT` (C++, 265KB) — QT ANALİZ SDK
- Qt 5.15/6.8 (moc revision 7..12) için aynısı: vtable → metaObject() thunk → QMetaObject zinciri; `q_ptr == nesne adresi` değişmezi; sinyal-slot (olay bağlantıları) keşfi; **INVOKE GOD MODE: `button1.click()` — tespit ettiği slot'u hedef süreçte GERÇEKTEN çağırır.**
- V3.3: objects komutu (widget-dışı QObject envanteri) + VMProtect Options 24-özellik tespiti.

#### B3. `MVP_GOD_SSS_TIER_SIMULATOR_UI` (C++, 14MB) — IDA TARZI WEBGUI
- `MVP_GOD_SSS_TIER_SIMULATION` motorunu (Windows process %100 benzetimi, K0-K10, ULTRA gerçek-etki modu) IDA Pro tarzı WebGUI ile birleştirir. C+++ bağlı HTML WebGUI deseni (PDBX v3'ün doğrulanmış yaklaşımı).

### C. BINARY ANALİZ MOTORLARI (4 repo)

#### C1. `MVP_GOD_SSS_TIER_DECOMPILER` (C++, 627KB) — i4M GodTier Engine
- **MEGA GOD SSS TIER Binary Analiz Motoru** — Capstone + Keystone + Unicorn. i4MConsoleLoader'ın çekirdek yetenekleri (PE parser, manual mapper, disassembler, patch, process araçları) + GitHub'ın en iyi açık kaynak projelerinin ödüllü özellikleri, cross-platform tek C++ motoru.
- v9.2 WININIT (Tier-5a): Windows süreç-başlangıcı benzetimi + Ghidra 12.2 kıyas + yeniden-derlenebilirlik cevabı.

#### C2. `MVP_GOD_SSS_TIER_PACKER_FINDER` (C++, 12.5MB) — VMP SÜRÜM DEDEKTÖRÜ
- **Deterministik VMProtect sürüm + özellik + katman dedektörü. ML YOK.** Tek dosya C++17, Windows+Linux, EXE ve DLL, 32/64-bit.
- v8 GOD STATE: ~6.660 imza + imza-ötesi algoritmalar (S9 bintropy entropi, S10 yapısal 12 kural, S11 obfus 17 desen, S12 DRM) + **A16 "bizim lig"**: 25 dedektör reposu klonlandı (bintropy IEEE 4140989, pypackerdetect, Manalyze RICH-header, Yara 7615 kural...).

#### C3. `MVPALGORITHM` 🔒 (private, C++, 17MB) — TLS CALLBACK DEDEKTÖRÜ
- **Evrensel TLS Callback Tespit Motoru** — 56 algoritma, 5 kategori (S/C/P/M/E), 27 otomatik test %100 geçen süite. Derleyici/toolchain + build ayarları + calling convention + packer tespiti, dosyayı çalıştırmadan belleğe map edip doğrular.
- Son commit: sürüm×özellik matrisi + 2 gizemli DLL derin analiz (metin2-mobware-v3=GUI '.retard', Singularity=3.5.1 core '.UzA').

#### C4. `GelismisPDBREADER` (2 dosya) — PDB okuyucu (upload ile gelmiş, README yok)

### D. KORUMA/PACKER ÜRETİMİ — XPROTECT AİLESİ (3 repo)

#### D1. `XProtectArea` (C++, 855MB!) — XPROTECT ANA DEPOSU
- XProtect: kullanıcının KENDİ koruma/packer sistemi. `source/` tam kaynak (engine_*.cpp, xprotect_ui.cpp, **vm_core.c (VM)**, xrt_core.c runtime, lzma), kanit/ logları, checkpoints/ (cp1→cp23 zip + cp24+ klasör).
- cp301 (V302): sahte dolgu kaldırıldı, gerçek VMP kaynak analizi (intel.cc:29755 vm_count; 16425 complexity).

#### D2. `xiangu` (C++, 189MB) — XProtect kopya/klasör yapısı (XProtect/ + ILERLEME_NOTLARI.md + OZELLIK_LISTESI.md + PORT_DURUMU.md + XProtectUI.exe 32/64 + kanit dizinleri)

#### D3. `XProtectAreaQ` (7.5MB) — tek zip: XProtect_1.2.0_final.zip

### E. OTO / AĞ SİSTEMLERİ (3 repo)

#### E1. `MVP_GOD_SSS_TIER_VPN_PROXY_IP` (C++, 4MB) — ÜCRETSİZ IP/PROXY/VPN SİSTEMİ
- Saf C++17 motor + HTML yönetim arayüzü (http://127.0.0.1:7787/). **SIFIR üçüncü parti runtime bağımlılığı** (WinHTTP+SChannel+WinSock). Hola uuid kimlikleri motorun kendisi üretir. Instance/kutu modeli, OTO-YAKALA (metin2client.exe), TÜM PC modu. v2.1: WinHTTP 3-aşamalı ağ dayanıklılığı.
- E2. `MVP_GOD_SSS_TIER_VPN_PROXY_I` (C++, 3MB) — aynı sistemin önceki sürümü (v2.0.1 + MVP_TEST IP doğrulama aracı)

#### E3. `ZaiAgenticPC` 🔒 (C++, 3MB) — chat.z.ai ↔ WINDOWS KÖPRÜSÜ
- **Yön ters:** AI, kullanıcının PC'sine bağlanır. GitHub private repo = komuta kanalı (commands/queue.json); Windows tarafında C++ GUI agent. İstek kanalı requests/, oturum kayıtları sessions/, ahtapot kolları tools/, CAPTCHA bildirimi + bekleme, screenshot/sekmeler. bin/x64+x86 exe'ler hazır.

### F. OYUN ANALİZ / METİN2 (3 repo)

#### F1. `MVPSystemAbilities` 🔒 (Python+Lua, 120MB) — OYUN FONKSİYON ANSİKLOPEDİSİ
- Metin2 Farmbot/Multihack evreni için oyun fonksiyonları: LegendySF-V2 gerçek client+server kaynağı (4.8GB) + HyperBot-Nerwia2 + C4USMultiHack. Fonksiyon imzası + dosya:satır kanıtı + paket (TPacketCG*) + sunucu karşılığı + farmbot senaryoları + sunucu doğrulama limitleri. cp43: Bölüm AJ-AP (kick anatomisi, atk hızı ekosistemi, Z, map block...).

#### F2. `MyGameArea` (Python, 28MB) — oyun çalışma alanı: MaxExecutor (v1.8→v2.8+ DLL+bundle'lar, 103KB cpp), DEV_MVP_WEB.json, FULL_System.json, MEMORY/GOD_MOD_MAP.md + WORKLOG.md (53KB)
#### F3. `GamePointable` 🔒 (Python, 226KB) — QEMU/VDI deneyim arşivi (setup-qemu, vdi2qcow2, vm_full_cycle; screenshots)

### G. YARDIMCI / GEÇMİŞ (9 repo)

| Repo | Ne |
|---|---|
| `reposeninicin` | **BOŞ hedef repo** — bu raporun ve Yontemler.md'nin pushlanacağı yer (2026-11-29 oluşturuldu) |
| `MVP_GOD_SSS_TIER_SIMULATION` | Boş (0KB, 409 — içerik yok; motor SIMULATOR_UI içinde) |
| `Ai_Chat_Project_Area` | chat.z.ai oturumlarının analiz alanı: ANALIZ_RAPORU_2026-11-26.md (3 hesap × 50 sohbet, 946 mesaj, ~46.400 araç çağrısı analizi) + KAFA_HARITASI.html + GLM_Tools/06_ZAI_ACCOUNT_TOOLS (zai_chat_extractor.py + zai_profile_analyzer.py + SKILL.md) |
| `SolveMe` | "NEVER DECLARED" binary teşhis kuralı + /GL+/LTCG+__forceinline Singleton analizi |
| `ai_Files` | Motor_V4.2_MazeProtector.h + MySelfProtect (kendi-kendini-koruma: msp_enc.cpp 37KB + msp_disp32.asm + test kanıtları) |
| `CppGUICreatorWin32Api` | M2GodWin32 Faz 2.0-2.2: sürükle-bırak Win32 GUI üreteci (EkranGoruntuleri ×18 kanıt) |
| `JamesWeb` 🔒 | Epin sitesi + kontrol paneli + koruma (kalkan.min.js, site_rkm.js — isimler _rkm şifreli) + E191 godmod paketi |
| `aliens` | 32/64 ikon seti (i00/i2/i4/irenew... — resource asset'leri) |
| `MVP_GOD_SSS_TIER_IMGUI_UI_EDITOR` | 438MB — C ağırlıklı dev ağaç (NASL + Linker Script; hasat korpusu 306K; dev repo) |

---

## 2) VERSİYON ZİNCİRİ (turlar → repolara dağılım)

```
V14-V293  → XProtect + UO koruma matrisi (WORKLOG.md MVP_REVERSE)
V301-V311 → 3.9.6 analizi + UMVP-QT + 11 sürüm envanteri (MVP_VMP_ALGORTIHM)
V312-V337 → 3.5.1↔3.9.4 + yükseltme yamaları (WORKLOG2.md + GOD_SSS_TIER + TersineCevirici)
V338-V345 → Windows derleme + ORJ fark analizi + kalibrasyon (MyRepo v34x_surum)
Bugün     → MAXWORK DEEPSCAN (bu rapor) + Yontemler.md → reposeninicin
```

## 3) TOKEN/YETKİ NOTLARI (sonraki turlar için)

- GitHub PAT: fine-grained, `allows_permissionless_access=true` — public repolar okunuyor; private'lar token sahibi olduğu için OKUNDU. Push yetkisi reposeninicin'de test edilecek.
- chat.z.ai JWT: kullanıcı oturumu; API: `GET /api/v1/chats/{id}` (mesaj ağacı) + `POST /api/v1/chats/{id}/messages/batch` `{ids:[...]}` (içerikler). Token ~1 saatlik; yenisi kullanıcıdan istenmeli. **Token asla elle yeniden yazılmaz — dosyadan ham okunur (V335 dersi).**
- Yandex public disk: `https://disk.yandex.com.tr/api/public/download/?public_key=<url-encoded>` → kısa ömürlü downloader URL'si döner → hemen indir.
- GitHub'da >25MB dosyalar web'den indirilemiyor (V341 keşfi) — büyük teslimatlar parçalı zip ya da Release.

## 4) SONRAKİ TUR İÇİN HAZIR BİLGİLER

1. **reposeninicin** reposu boş ve push'a hazır (bu rapor + Yontemler.md).
2. DLL analiz hedefi: `MVPReverse/TestDll64_{mut,virt,ultra,ultra_pack}.vmp` MyRepo'da (843B her biri — küçük, yöntem doğrulaması için ideal) + Yandex DerlenenSonuclar.rar (85MB, 30 dosya: v341 çıktıları + ORJ 3.9.4 çıktıları karşılaştırmalı).
3. MovePlayer referans disassembly'si kullanıcı tarafından verildi (42 satır, x64dbg formatı) — Virtualization/Mutation/ULTRA hedeflerinde bu disassembly'yi elde etmeye çalış.
4. V345'in bilinen eksiği: `-vi 10` derlemede takılıyor (küçük değerler OK).
5. En son şikâyet: "VMProtect_3_5_1_Windows_V345_ULTIMATE.zip (36.7MB) BOKTA İNMİYOR" — MyRepo'da >25MB dosya sorunu. Çözüm: parçalı zip (<25MB her parça) veya Release'e yükleme.
