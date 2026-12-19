# DURUM RAPORU — V483 (2026-12-12) · VM DENEY ZİNCİRİ: MOBWARE GERÇEK AÇILIMI + D3D11 KÖK NEDEN + HOST STABİLİZASYONU

**Tur türü:** Yönetim talimatı — 4 iş birden (god-mod): (A) yarım kalan
VM deney zincirinin tamamlanması (kalkansız orijinal Mobware canlı host
üzerinde menü etkileşimi + ekran görüntüsü) · (B) d3dx_host V483
stabilizasyonu (init-sonrası çökmeler kök nedene bağlandı) · (C) D3D11
imkânsızlığının sistem-düzeyi teşhisi (dxdiag + Event1000 + çift-mimari
PowerShell + sfc) · (D) kanıt arşivi + teslimat + yol haritası güncellemesi.

## 0) BAĞLAM — OTURUM KURTARMASI

Sandbox yenilenince paho-mqtt + zig + son betikler silinmişti. Kurtarma:
`zbx.py` (çalışan protokol çözümü: `ZBX4.` + AES-256-GCM, AAD=`ZBX4`,
zarf `{"v":4,"from":"ai","token":…,"cmd":…,"args":…}`) `scripts/`
içinde bulundu; zig 0.17.1 yeniden kuruldu (`work/zig/` — kalıcı);
C kaynakları `work/tools_src/` altında sapasağlam çıktı. Ajan kesintisiz
canlı (uptime 16487→17974 sn — VM reboot YOK; presence 15 sn'de bir).

## 1) İŞ-A: MOBWARE GERÇEK AÇILIM KANIT ZİNCİRİ (kaldığı yerden)

Deney: **orijinal metin2-mobware-v3.dll** (dokunulmamış, Themida bütünlük
tam) kalkansız host'a inject — önceki turda 45 sn stabil gözlenmişti.

| Kanıt | Gözlem | Yorum |
|---|---|---|
| Inject | S1–S7 TAM (base 0x72F20000, Themida açılımı 1336 ms) | enjektör aşama logu tam |
| Yaşam | **36 dakika** KALP (kare=2225, sonda bile 61 fps) | kalkansız orijinal UZUN VADE stabil |
| Kanca kurulumu (önceki koşu) | fps 62→19 kademeli düşüş (inject'ten ~dk'lar sonra) | D3D9 EndScene kancası + render yükü |
| **Menü tuşu = F12** | 62→**30** fps toggle; HOME/END/DELETE/INSERT menü-içi tepki (44/52/41/51) | **F12 = menü aç/kapa; diğerleri menü-içi işlevler** |
| INSERT ilk basış | 19→62 (menü kapandı→yük kalktı) | önceki koşudaki asimetri açıklandı |
| Ekran görüntüsü | D3D9 penceresi = düz Clear rengi; menü YOK | menü D3D11'e çiziliyor (aşağıda) |
| ImGui kanıtı | string tablosunda `imgui_impl_dx11`, `ImGui_ImplDX11_SetWindowSize`, `imgui.ini` | menü = Dear ImGui **DX11** backend |
| `imgui.ini` | oluşMAdı (arama: boş) | ImGui render init olmadı → D3D11 cihazı yok |

**Sonuç:** Mobware'in gerçek açılımı kanıtlandı: DLL D3D9 EndScene'i
kancalıyor, menü tuşu F12, menü altyapısı ImGui-DX11. Menünün ekranda
görünmesi D3D11 cihazına bağlı — bu da bu VM'de imkânsız (İş-C).

### 1a) MENÜ İÇERİĞİ VE İÇ MİMARİ (mw_strings, 48.094 satır)

Menü özellikleri (string tablosundan, birebir): `WaitHack Radius`,
`Detector Radius`, `Show Npc/Ores/Stones/Bosses/Portals/Players/Monsters`,
`Exploit Radius`, `Hit Mobs/Stones/Players`, `Mob Filter`, `Safe Damage`,
`Skip Paths`, `Skill 1–6`, `[ MOVEMENT ] finding path from my_x/my_y`,
`Teleporting to:`, waypoint dosyası `C:\mobware_mt2\points\points.txt`.

**Kritik mimari bulgu — "pointerlı fonksiyonlar"ın kökü:** DLL, Metin2
istemcisinin singleton sınıflarını **imza taramasıyla** (pattern scan)
buluyor; imza maskeleri string tablosunda açık:

```
ETERPACKMANAGER_INSTANCE        x????xx????xx????x????x????
NETWORKSTREAM_INSTANCE          xxxx?x????x?????????x????????x?x?????????xx
PYTHONAPPLICATION_INSTANCE      x????????x?xxx?xxx?x????xx?xxx?xx?xxx
PYTHONBACKGROUND_INSTANCE       xxxxx?xx?xx?xx????x????xx?xx?xxxxxxxxxxxxxxxxxxxxxx
PYTHONPLAYER_INSTANCE           xxxxxx?xx?xx????x????xx
PYTHONAPPLICATIONPROCESS_FUNCTION / PYTHONBACKGROUNDGETWARPMAPNAME_FUNCTION
GETETER_FUNCTION                xx????xx????xxxxxx
```

Yani: boş D3DX host'unda bu imzalar HİÇBİR ŞEYE eşleşmez → oyun
instance pointerları NULL/çöp → **crash veren "pointerlı fonksiyonlar"**
(user tespiti birebir doğrulandı). A6 crash-guard tam bu noktada
çağırana 0 döndürüp fonksiyonu devre dışı bırakıyor; gerçek oyunda
imzalar eşleşir ve aynı fonksiyonlar normal çalışır.

## 2) İŞ-B: d3dx_host V483 — STABİLİZASYON ZİNCİRİ (f→k, 6 iterasyon)

Host her koşuda init bittiğinde öldü (log her seferinde 44–50 satırda
kesiliyor). Event1000 kayıtları: `kod=c0000005 adres=0x8 / 0x2c0000 /
0x445c6269` — rastgele adresler = **stack-bozulması deseni**.

| Sürüm | Değişiklik | Sonuç |
|---|---|---|
| V483-f | kademeli D3D11 (WARP/HW/REF), cihaz-önce | yaşadı (WARP-FL9_1 AV → longjmp erken çıkış yolu) |
| V483-g | + DXGI adapter enumerate | öldü (0x2c0000) — DXGI suçlu sanıldı |
| V483-h | FL listesi NULL/default | öldü (0x8) — parametre teorisi çürüdü |
| V483-i | WARP düşük FL (10_1/10_0/9_3) | öldü (0x2c0000) |
| V483-j | DXGI enum kaldırıldı (f setine dönüş) | öldü — **DXGI masum** |
| **V483-k** | **`SetWindowTextA` tamamen kaldırıldı** + ASAMA-2b/2c ara logları | **YAŞADI — tam koşu** |

**Kök neden:** `SetWindowTextA` bu VM'de init-bağlamında öldürüyor
(şüphe: IME/MSCTF yolu — host'un IME pencereleri envanterde mevcut).
V483-f'nin yaşaması tesadüf değil: WARP-FL9_1 AV'si longjmp ile erken
çıktığından başlık-değişim kod yolu hiç işlenmedi. V483-k çıktısı:
D3D9 OK (62 fps) · D3D11 AV longjmp ile karşılandı · D3DX ısınma
3/3 DOĞRU (Vec4Transform kimlik, SRVFromFile E_ beklendiği gibi,
D3DCompile ps_4_0 blob=396 B) · döngü sürekli. **VM'e yüklendi,
hash doğrulandı, 36 dk+ KALP.**

Ek altyapı (deneyler için): WM_KEYDOWN **tuş logu** (`TUS vk=… host'a
ulaştı` — kancanın tuş yutma kanıtı) + çıkış **CTRL+F12**'ye taşındı
(F12 menü tuşuyla çakışıyordu — Mobware F12'yi yutunca host ölmedi,
bu da kancanın varlık kanıtı oldu).

## 3) İŞ-C: D3D11 BU VM'DE AÇILAMAZ — SİSTEM-SEVİYESİ TEŞHİS

| Test | Sonuç |
|---|---|
| dxdiag | SVGA3D sürücü 9.17.9.6 · **DDI 10.1** · **WDDM 1.1** · FL: 10_1…9_1 · 2 GB RAM · DirectX 12 API |
| D3D11CreateDevice (host, WOW64) | TÜM kombinasyonlar (WARP/HW/REF × FL 11_0/10_1/10_0/9_3/9_1/default × adapter'lı/adaptersız × SINGLETHREADED) = `0x80070057` E_INVALIDARG; bazı koşularda **AV eip=d3d11.dll+0x53674** |
| DXGI adapter enumerate | ADAPTER[0]=SVGA3D (4 MB), ADAPTER[1]=Microsoft Basic Render Driver — DXGI katmanı sağlam |
| **PowerShell 64-bit** D3D11CreateDevice WARP | **AccessViolationException (0xC0000005)** — Event1000 17:40:52 |
| **PowerShell 32-bit** D3D11CreateDevice WARP | **AV 0x53674** (host'taki RVA ile birebir aynı) |
| sfc /verifyfile d3d10warp.dll | "integrity violations YOK" — dosya sağlam |

**Karar:** D3D11 runtime, bu eski SVGA3D sürücüsü (DDI 10.1/WDDM 1.1)
üzerinde ister donanım ister WARP yolunda çöküyor; WOW64'e özgü de
değil (64-bit de AV). Dosya hasarı yok. **Mobware menüsü (ImGui-DX11)
bu VM konfigürasyonunda ekranda asla görünmez.** Çözüm: VMware SVGA3D
sürücüsünü DDI-11 destekleyen sürüme yükseltmek (VMware Tools / farklı
Workstation sürümü) veya D3D11'i olan başka bir VM.

## 4) EMİR DURUM ÖZETİ (kalıcı 4 iş + VM ana emri)

| Emir | Durum |
|---|---|
| DLL'ler inject'le açılır, gerçek davranış | **KANITLANDI** — Singularity.vmp.dll DllMain 3 sn'de TAMAM (asılma yok); orijinal Mobware 36 dk stabil; UNPACKED'ler Themida bütünlük dialogu veriyor ("File corrupted!" — OK sonrası ERROR_DLL_INIT_FAILED, kalkan watchdog geri yükleyerek anti-kapanışı kanıtladı) |
| D3DX boş panel kodla + inject | **TAMAM** — d3dx_host V483-k (D3D9 döngüsel + D3DX9/D3DX11/D3DCOMPILER_43 ısınması); D3D11 kısmı VM kısıtına belgeli |
| Oyun-içi pointerdan kapanmasın | Kalkan V482-i: refcount ×6, FreeLibrary/ExitProcess/NtTerminateProcess muhafızları, watchdog. **Bulgu:** Themida kancaları algılıyor (kalkanlı koşu → fast-fail); kalkansız koşu stabil → stealth (VEH-only, patch'siz) mod gerekiyor |
| Her aşama debug (inject stack, koşu nerede) | zbx_inject S1–S7 + kalkan A1–A6 telemetri (inject stack: zbx_inject→KERNEL32!LoadLibraryA→LdrpLoadDll→DllMain; asılma dökümü EIP+stack+deadlock topolojisi) + host KALP/MOD/TUS logları — hepsi dosyalı |
| **Crash veren (pointerlı) fonksiyon çalışmasın** | **ÇALIŞIYOR** — A6 VEH crash-guard: `IPTAL Singularity.vmp.dll!+075361 hedef=00000001 (AV OKUMA)` → çağırana 0 döndü, 2 kurtarma, host yaşadı; tekrarlayanlar kara listeye; mod=canli|tespit `kalkan.cfg` |

## 5) KANIT ARŞİVİ (download/v483_kanit/)

- `v483_host756_mobware36dk.log` — Mobware'li host'un 36 dakikalık tam logu
- `v483_host4932_v483i_crash.log` — V483-i çökme anı (stack-bozulması örneği)
- `v483_dxdiag.txt` — tam sistem teşhisi (DDI/WDDM kanıtı)
- `mw_strings_48094.txt` — Mobware UNPACKED string envanteri (48.094 satır; ImGui-DX11, menü metinleri, API adları)

## 6) KALAN İŞLER (sonraki turlar)

1. **Menü görsel kanıtı** → VM SVGA3D sürücüsü DDI-11'e yükseltilirse
   D3D11 açılır → ImGui menüsü ekranda görünür (F12). (Kullanıcı aksiyonu:
   VMware Tools güncellemesi ya da izin.)
2. **Stealth kalkan (V484)** — Themida anti-hook: inline API patch'leri
   kaldırıp VEH-only crash-guard + refcount + watchdog (patch'siz yol).
3. **İş-1 (string şifreleri)** — FULLUNPACK_v3.exe sandbox yenilenmelerinde
   kayboldu; `vmp394/asama_idata.py` kaynak zinciri `download/TEK_PROJE/`
   GitHub'da (v0.6.0, d4b09e4) — yeniden üretilebilir. VM'de
   Singularity_final.UNPACKED.dll hazır; tablo-anahtar türetme koşusu
   ayrı tur.
4. **İş-2** — "isim-tablosu = import fonksiyon-adı stringleri" açıklaması
   V481'de teslim edildi; Mobware string envanteri (48k) bu işin
   malzemesini büyüttü.
5. İş-3 devirt: Singularity asılma RVAları (+5282D8, +BE0184, +BEE4F9 —
   .UzA2 VMP sanal makine bölümü) hedef RVA olarak hazır.
