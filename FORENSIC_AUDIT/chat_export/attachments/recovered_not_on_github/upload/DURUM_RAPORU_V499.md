# DURUM RAPORU V499 — MobWareHost: Enjeksiyon Zinciri KIRILDI, Combo Seçimi Tek Engel

Tarih: 15.12.2026 (V498'in devam turu)
Hedef (değişmedi): MobWare DLL'inin ImGui menüsünü ekranda görmek. **"Menü görünene kadar devam."**

---

## 1. BU TURUN İKİ DEV ROLLERİ

### A) QEMU REGISTER ÇEVİRİ YAMASI → ENJEKSİYON ZİNCİRİ %100 ÇALIŞIYOR

V497'nin kalan tek adımı "register-op yaması" idi. Yapıldı — hem de -EIO değil **GERÇEK ÇEVİRİ**:

- `qemu 10.0.13` kaynak ağacı yeniden derlendi (`linux-user/syscall.c`):
  - `PTRACE_GETREGS(12)` → hedef (64-bit qemu thread) x86-64 `user_regs_struct` okunur
    (`PTRACE_GETREGSET/NT_PRSTATUS`), **i386 17-long yapısına alan alan çevrilir**, misafire yazılır.
  - `PTRACE_SETREGS(13)` → ters çeviri + `PTRACE_SETREGSET` (korunan bayrak maskesiyle).
  - Bellek op'ları (PEEK/POKEDATA) ve ATTACH/DETACH/CONT doğrudan geçer.

**Kanıt (`alloc_matris.exe` — sunucu -d9 + strace altında, temiz oyun hedefinde):**

```
[MATRIS] OpenProcess(ALL_ACCESS)            -> 0x30  err=0
[MATRIS] VirtualAllocEx(NULL, 0x104)        -> 00ce0000  err=0     (dll-yolu stringi boyutu)
[MATRIS] VirtualAllocEx(NULL, 16MB)          -> 02c70000  err=0
[MATRIS] VirtualAllocEx(NULL, 82MB RWX)      -> 02c70000  err=0     (payload boyutu 0x4EA6000)
[MATRIS] VirtualAllocEx(0x10000000, DLL evi)-> 10000000  err=0
[MATRIS] VirtualAllocEx(0x042B0000, 82MB)   -> 042b0000  err=0     (payload evi!)
...
[TEST]  WriteProcessMemory -> geri okuma EŞLEŞİYOR ('MOBWARE_DENEME_123')
[TEST]  CreateRemoteThread(Sleep@7BB7E2D0) -> handle, tid=128
[TEST]  thread bitti: wait=0 (WAIT_OBJECT_0)  → UZAK THREAD OYUNDA KOŞTU VE BİTTİ
```

**Sonuç: wine'ın çapraz-süreç altyapısı (VirtualAllocEx + WPM + CreateRemoteThread) bu tezgahta
artık birebir çalışıyor.** V497'nin "enjeksiyon tıklamasında loader çakılıyor" engeli çözüldü;
geriye kalan sorun tamamen loader'ın kendi hedef seçimi (aşağıda).

### B) HOST v1.0.7 — GÖLGE REBASE İLE PAYLOAD "KENDİ KENDİNE YETER" OLDU

V498'de transplant'ın çöküş zinciri (`jmp [0x48F3FC]` → identity'de locale.nls çöpü) çözüldü:

- **Kök neden**: wine'ın kendi sabit eşlemeleri (apisetschema@0x420000, locale.nls@0x460000,
  sortdefault.nls@0x5E0000=3.4MB, tmpmap, wine heap'leri) exe girişinden ÖNCE identity bölgesinin
  ilk 9.2MB'ını işgal ediyor → identity transplant **tasarım gereği asla tamamlanamaz**.
- **Çözüm (gerçek loader'ın inject'te yaptığının taklidi)**: payload'ı **gölge dünyasına rebasla** —
  v1.0.7'de `BsRebaseShadow()`: .text için **opcode-desenli tarama** (FF15/FF25/A1/A3/B8-BF/C705/
  ALU-x5 disp32'leri; **3027 disp32 yamalandı**), veri/VMP-context bölgeleri için hizalı DWORD
  taraması ([0x400000,0x28B0000) aralığı +delta; ~10.000 işaretçi), VMP baytkod bölgeleri
  (0x4E4000/0xCB0000/0xDF0000/0x1860000) **bilinçli olarak dokunulmaz** (yanlış pozitif felaketi
  ölçüldü: 0xDF0000'da 410.083 dizisel-desen vuruşu).
- Sonuç: DLL'in el-sıkışması (`jmp ebp → 0x042BB869`) artık **gerçek loader kodunu** koşturuyor;
  payload VMP'i 5+ TB blok ve dakikalarca öğüttü, çöküş noktası `0x01971863`'e (dump'ta olmayan
  bölge = **loader'ın inject-anı VMP context'i**) kaydı — yani UI-zamanı dump'ı payload için
  teorik olarak yetersiz: **enjekte-anı state gerekli** → gerçek loader enjeksiyonu (A şıkkı)
  doğru yol olarak doğrulandı.

## 2. LOADER ENJEKSİYONU — TEK ENGEL: `open_process(pid=0000)`

Sunucu `-d9` (istek günlüğü) ile loader'ın inject akışı birebir yakalandı:

```
0050: open_process( pid=0000, access=001fffff ) = INVALID_CID { handle=0000 }
0050: queue_apc( handle=0000, call={APC_VIRTUAL_ALLOC, addr=0, size=0x25, op_type=0x1000, prot=4} ) = INVALID_HANDLE
0050: queue_apc( handle=0000, call={APC_VIRTUAL_QUERY} )          = INVALID_HANDLE
0050: queue_apc( handle=0000, call={APC_CREATE_THREAD, func=7bb7d0ec} ) = INVALID_HANDLE
   → loader log: "Dll path allocated at: 00000000" → ~40sn retry → "test crosh" kendi çöküş diyaloğu → ölüm
```

**Loader her şeyi doğru yapıyor; elindeki hedef PID = 0.** Süreç listesi çalışıyor
(NtQSI(5) 4 süreç), combo açılıyor ve **"metin2client.exe (56)" öğesi görünüyor**
(kanıt: `combo_acik.png`/`popup_gec.png` + VLM okuması), ama **seçim hiçbir yöntemle
register olmuyor**:

Denenenler (hepsi belgelendi): XTEST tıklar (hızlı 50ms / basılı 0.8-2.5sn), 20+ noktada
süpürme (metin bandı x125-230, y168-204), klavye (m / Down / RETURN), "top most" işaretleme
(çalışıyor! `set_window_pos new_ex_style=00080008` = HWND_TOPMOST kanıtı), X-odak+raise
(Xlib), **wine-düzeyi PostMessage/SendMessage** (WM_MOUSEMOVE×3 + WM_LBUTTONDOWN/UP doğrudan
loader penceresine `00110064`, sınıf='a'), CB_SETCURSEL denemesi (Win32 combo çocuğu YOK —
UI tamamen kendi çizimi).

İşleyenler: **inject butonu** tıklaması akışı her seferinde tetikliyor (queue_apc +6 her
tıkta), **"hide names"/"top most"** işaretleniyor, **combo oku** popup'ı açıyor/kapatıyor.
Yani girdi hattı canlı; yalnızca **combo öğesi seçimi** bir türlü kod tarafına ulaşmıyor.

Ek bulgular: loader ~115sn ölmez — **girdiyle canlı kalıyor** (etkileşimli süpürmede 150+sn);
başıboş bırakılınca "test crosh" (kasıtlı test-crash diyaloğu) ile çıkıyor; penceresi
`(112,124) 800x520`, sınıf='a', kendi D3D11 swapchain'i; imleç takibi CANLI (fareyi
(500,300)'e götürünce sunucu sorguları `x=500,y=300` oldu); hit-test
`get_window_children_from_point` ile (yanıt doğru: kendi penceresi) ve girdi fare kancaları
(`start_hook_chain`×170 = LL hooks) üzerinden.

## 3. BU TURUN TESLİM EDİLENLER

- **MOBBYPASS_TOOLKIT_V2.zip** — güncel araç seti (kullanıcının 1. isteği):
  - `qemu_ptrace_yama/syscall.c` — V499 register-çevirili passthrough (derleme tarifi dahil)
  - `sysenter_emu.c` (V499: KUSER dışı çıplak `sysenter 0F 34` + `int 0x2E CD 2E` yakalanır)
  - `zaman_dondur.c` (GetTickCount dondurma denemesi — wine unix_call tablosu aşması gerektiği
    için "loader girdiyle yaşar" bulgusuyla ikame edildi)
  - test araçları: `injector_test.c` (zincir kanıtı), `enum_test.c`, `alloc_matris.c`,
    `mesaj_inj2.c`, `combo_surucu.c`, `hizli_tik` + koreografi betikleri
    (`inject_komple_full.sh`, `secim_sweep.sh`, `inject_final.sh`…)
  - **work/v106_src/main.cpp — HOST v1.0.7** (erken-giriş identity rezervasyonu + gölge
    transplant + REBASE + EIP gözcü kuşu + DLL-evi garantisi) + `build_host_v106.sh`
  - `w32q_loader_zaman.sh` / `w32q_loader_strace.sh` başlatıcıları
- **mobware_v498_kanit/** — kanıt paketi: `combo_acik.png` (popup'ta "metin2client.exe (56)"),
  `popup_gec.png`, inject-deneme SS'leri, loader pencere bulguları.
- Sunucu -d9 izleri `/tmp/wserver_dbg.log` (1M+ satır; open_process/queue_apc zinciri) ve
  qemu strace izleri.
- Yeni derlenen `qemu-ptrace-i386` (register-çevirili, 16.7MB statik) tezgâhta kurulu.

## 4. SONRAKİ TUR — NET SALDIRI LİSTESİ (kanıtla sıralı)

1. **Loader'a combo seçimini doğrudan söyletmek — en güçlü aday**: loader penceresine
   (sınıf='a') `SendMessage(WM_LBUTTONDOWN..UP)` zaten gitti ve işlemedi. Sıradaki hamleler:
   - `WM_MOUSEACTIVATE` + `WM_NCHITTEST` + `WM_SETCURSOR` tam pencere protokolü (bazı özel
     UI'lar tıklamayı ancak bu zincir tamamlandıktan sonra sayar);
   - **item'e değil COMBO ALANINA çift-tık** + klavye `VK_RETURN` (ImGui olmayan özel
     combo'lar alan tıklamasıyla seçim kipine girer);
   - **sürekli hareket**: basılı tutarken fareyi item bandında 2-3px sallamak (bazı özel
     hit-testler "basılınca hareket" ister).
2. **Loader'ın girdi işleyicisini bulmak**: `start_hook_chain` = LL hook → **LL hook olayları
   sunucudan gelir** — sunucu -d9'da `send_hook_event`/mouse event kayıtlarını incele: tık anında
   loader'a WH_MOUSE_LL olayı GİDİYOR MU? Gitmiyorsa sebep orada (LL hook teslimi wine'da
   "odaklı süreç" ister olabilir → oyun penceresini kısa süreliğine gizleyip loader'ı tek
   görünür pencere yap, tıkla, geri getir).
3. **VMP hit-test tamponu**: loader'ın item tık kontrolü muhtemelen `GetAsyncKeyState(VK_LBUTTON)`
   "pressed since" bitiyle. QEMU `x86` bloğunda `GetAsyncKeyState`'in misafir tarafındaki SSN'ini
   (NtUserGetAsyncKeyState) izle; tık anında çağrılıyor ama sıfır dönüyorsa **wine'ın async state
   güncellemesi XTEST'ten beslenmiyor** demektir → çözüm: XTEST yerine **x11 XSendEvent (pressed
   button state'li MotionNotify+ButtonPress synthetic olayları)** veya gerçek `/dev/uinput`.
4. **En keskin plan-B: transplanti enjekte-anı state'iyle bitirmek** — A şıkkındaki zincir
   çalıştığına göre, loader'ı "yarı-enjeksiyonda" yakalayıp (retry döngüsü sırasında, handle=0
   başarısızken bile) **loader'ın belleğindeki inject-anı VMP context'ini** yeni dump'a almak;
   v1.0.7 host + yeni dump = handshake'in tamamlanması.
5. Menü ekranda: F12 → screenshot → teslimat.

**Durum özeti:** enjeksiyon omurgası (qemu+wine+sunucu) tamamen ayakta ve kanıtlı; DLL'in
el-sıkışması gerçek loader koduna ulaşıyor; tek kalan paredes = loader UI'ında süreç seçimini
yaptırmak (pid=0000 sorununu kapatmak) — menü oradan bir adım.
