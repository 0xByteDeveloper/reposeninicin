# DURUM RAPORU V503 — MENÜ NEREDE? (KESİN ÇÖZÜM)

Tarih: 2026-12-15 · Soru: *Cheat menüsü `metin2-mobware-v3.dll`'de mi, `metin2-mobware-v3-loader.exe`'de mi?*

## CEVAP: MENÜ %100 LOADER'DA

`metin2-mobware-v3-loader.exe` **kendisi bir ImGui 1.90.0 + DX11 menü uygulamasıdır** (external cheat).
`metin2-mobware-v3.dll` ise **oyun içi ajandır**: menü çizmez, Metin2 client'ının 44 Python/C++ fonksiyonunu imza-taramasıyla bularak hook'lar ve loader'ın komutlarını oyunda uygular.

## KANIT 1 — LOADER'IN İMPORT TABLOSU (unpacked, sha 7b283157...)

| DLL | Fonksiyon | Anlam |
|---|---|---|
| d3d11.dll | **D3D11CreateDeviceAndSwapChain** | kendi penceresi + kendi swap chain'i — menüsünü çizmek için |
| D3DCOMPILER_43.dll | D3DCompile | UI shader derleme (ImGui DX11 backend) |
| d3dx11_43.dll | **D3DX11CreateShaderResourceViewFromFileA** | `maps/*.jpg` haritalarını menüde texture olarak yükleme |
| dwmapi.dll | DwmExtendFrameIntoClientArea | modern çerçeveli menü penceresi |
| IMM32.dll | ImmReleaseContext | menüde metin girişi (IME) |
| WTSAPI32.dll | WTSSendMessageW | oturum mesajı |
| WS2_32.dll | WSAGetLastError | ağ (DLL ile haberleşme) |

## KANIT 2 — LOADER'DAKİ İMGUI STRINGLERİ (dosya içinde okunur)

`"Dear ImGui 1.90.0 (19000)"` · `"imgui_impl_dx11"` · `"iimgui_impl_win32"` · `"imgui.ini"` · `"imgui_log.txt"`
· ImGui iç adları: `##ComboPopup`, `###SizeOne`, `##Background`, `##Cfg`...
· Gömülü HLSL shader kaynakları: `vs_4_0` / `ps_4_0` / `Texture2D texture0` (ImGui DX11 backend'in shader'leri)

## KANIT 3 — LOADER'IN MENÜ SEKME/DOSYA STRINGLERİ

`"Client ["` · `"##Cfg"` · `"items"` · `"route"` · `"server_name"` · `"_port"` — menü sekmeleri.
`C:\mobware_mt2` + `.ini` + `.items` + `saved_items` + `.route` (yazar ReadMe'sindeki veri klasörü).
Tüm `VK_LBUTTON..VK_F24` tablosu = menü içi tuş atama (hotkey) seçici. `VK_INSERT` + `Insert` = menü açma/kapama tuşu.
`".jpg"` + `metin2_map_c1`, `metin2_map_BayBlackSand`, `metin2_map_dawnmistwood`, `metin2_map_Mt_Thunder` = harita görüntüleyici.
`" metin2client.exe"` + `"metin2client.bin"` = süreç seçme filtresi; `"\metin2-mobware-v3.dll"` + `LoadLibraryA` + `"Dll path allocated at:"` = inject kodu.
`xinput1_4/xinput1_3/xinput9_1_0/...` + `XInputGetState` = menü girişi/controller desteği.

## KANIT 4 — DLL'DE GRAFİK YOK, OYUN HOOK'LARI VAR

DLL importları: yalnız KERNEL32 / USER32 / SHELL32 / SHLWAPI / WS2_32 — **hiçbir D3D/DXGI importu yok**.
DLL'in imza veritabanı: **44 adet `_FUNCTION` imzası** (byte-mask'lı), ör.:
`PythonNetworkStreamConnectGameServer_FUNCTION`, `PythonNetworkStreamSendShootPacket_FUNCTION`,
`PythonPlayerGetName_FUNCTION`, `InstanceBaseGetLevel_FUNCTION`, `NetworkStreamRecv_FUNCTION`,
`PythonNetworkStreamSendItemPickUpPacket_FUNCTION`, `RVA_SetCameraMaxDistance`...
Hook motoru: `imagehlp.dll` + `SymInitialize` + `SymGetSymFromName` + `.detour` (Microsoft Detours) + `[ HOOKS ]`.
DLL oyuna Python enjekte eder: `import serverInfo ... with open("C:\mobware_mt2\dumped_ip.ini","w")` (sunucu IP'lerini döker).
DLL'de yol bulma motoru: `[PATH-FIDING] ...`, `C:\mobware_mt2\mapsinfo`, `\attr.atr`, `Map %s loaded X_Piece:%d`.
DLL'de tray ikonu (`Shell_NotifyIconA`) ve `GetAsyncKeyState` (oyun içi hotkey).

## HABERLEŞME: PIPE DEĞİL

İkisinde de `CreateNamedPipe/WaitNamedPipe/WM_COPYDATA` YOK. İkisinde de WS2_32 + DLL'de
`already connected / connection aborted / not a socket` stringleri → **socket (WSA) haberleşmesi**.
(Form2 hipotezi de çöker: her ikisi de native C++, .NET/BSJB izi yok.)

## NEDEN MENÜYÜ HİÇ GÖREMEDİK (geçmiş turların açıklaması)

1. **DLL'i host'a yükleyip INSERT'e basmak anlamsızdı** — menü DLL'de değil; `VK_INSERT` loader'a ait.
2. DLL host'ta "test 1 / test crash" diyalogu gösterip uykuya daldı — DLL gerçek metin2client Python akışını
   bulamayınca (44 imza hiçbiri eşleşmedi) hook kurmadan beklemeye geçiyor. Beklenen davranış.
3. VM499 yamalı loader "Initialization error 2" ile öldü (55/66 yama LZMA akışına düştü) → menü hiç açılamadı.
   ORİJİNAL loader ise V498'de UI'sini açmıştı — sorun sadece combo tıklamasıydı (artık `input.click` var).

## MENÜYÜ GÖRMEK İÇİN TEK GERÇEK YOL

Loader kendi `D3D11CreateDeviceAndSwapChain`'ini yaratıyor → **menüyü çizmek için metin2client/oyun GEREKMEZ**.
PC'de hazır bekleyen zincir: `v502_kosu.ps1` (iki fazlı bellek-içi yama, dosyaya dokunmaz) → loader açılır →
ImGui menüsü ekranda → ekran görüntüsü → VLM. Combo'da metin2client seçimi + inject sonrası ana menüye geçer.

## KANIT DOSYALARI

| Dosya | İçerik |
|---|---|
| `v503_kanit/v503_pe_analiz_tam.txt` | tam PE + import + string analizi (loader/DLL/orijinal) |
| `v503_kanit/v503_baglam_dokumu.txt` | yazar stringlerinin bağlam dökümleri |
| `v503_kanit/yazar_beni_oku.txt` | GitHub arşivindeki yazar ReadMe'si (SHA doğrulandı) |
| `v503_kanit/points_teleport_noktalari.txt` | teleport nokta veritabanı (313 satır) |
| GitHub `0xByteDeveloper/MVPALGORITHM` → `Mobware.rar` | bizim upload ile birebir aynı (SHA 425d8b1c), loader SHA 9177cf61 = bizim ORİJİNAL |

## SONRAKİ ADIM

Kullanıcı "devam" deyince: ajan (PC) → `v502_kosu.ps1` başlat → `v502_kosu.log` izle → loader pencere ekran
görüntüleri VLM ile doğrula → menü kanıtı tamam.
