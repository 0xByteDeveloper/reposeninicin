# DURUM RAPORU — V475 (H4 adım-1: x86 emülatör + yöntem kataloğu kapanışı + içine bakma)

**Tarih:** 2026-12-10 · **Araç:** vmp394 v0.5.0 · **Zincir:** 5c3bdad → bu sürüm
**Kapsam:** (1) yönetim denetimi — "tüm V-raporları + yöntemler ekli mi?"
yanıtının makine-denetlenebilir kapanışı · (2) **Aşama H adım-1 (H4 ilk
dilim): x86-32 alt-küme emülatörü + belirsizlik-izli çoklu-yol gerçek-iz
izleme** (Ö61-Ö64) · (3) **içine bakma kampanyası** — lisans penceresi,
ImGui menüsü, paket gönderimi, pattern-scan envanteri (üç hedef) ·
(4) %100 metrik tanımı + mevcut değerler · (5) NSA-seviyesi değerlendirme.
**Test: 134/134** (98 → 134).

---

## 0) YÖNETİM DENETİMİ — "EKSIKLER VAR, HEPSİ EKLEDİN Mİ?"

**Dürüst yanıt: haklıydınız — katalog düzeyinde boşluk VARDI, bu tur kapandı.**

**Denetim ölçümü (scripts/v475_0):** 445 tanımlı Y-yöntemin **yalnız 31'i**
(14 araçta + 27 belgede) bütünleşik depoda adıyla anılıyordu — rehberdeki
"İlke 1 — Kayıp yok" iddiası **katalog düzeyinde ihlaldi**. V-raporları:
40 dosyadan 16'sı rehber/BL/KB'de işlenmişti.

**Kapanış (V475-6):** `knowledge/yontem_endeksi.yaml` — **445/445 Y-yöntemin
tam kataloğu** (başlık + kanıt V-raporu + kategori + durum):

| Durum | Adet | Anlamı |
|---|---|---|
| `aracta` | 14 | kod/testte gözlenir (Y16-Y18, Y22, Y34-35, Y60, Y63, Y73, Y158, Y161, Y167…) |
| `belge` | 13 | doc/KB'de yöntem dosyası yaşar |
| `arşiv` | 418 | gövde download/Yontemler.md'de (depoda) + indeks makine-okur; araç-dışı bilinçli |

`tests/test_yontem.py` (7 test) kataloğu bağlar: **kayıp yok** (445=445),
durum iddiaları kod-gözlemiyle doğrulanır, çekirdek-14 aracta kanıtlanır.
V-raporu karnesi: V436-V465 dönemi 24 rapor (İzleme kampanyası notları)
Yontemler.md damıtımı üzerinden endekse bağlandı; V466+ zaten rehberde.

**"Akıllı katmanlı algılama/çözme" nerede:** tek-komut boru hattı
`python3 -m vmp394 unpack <dosya>` — tespit (S1-S5 + skor + parmak izi)
→ LZMA → profil (asama_surum: MOB/SING/SING2/IMGUIM otomatik ayrım) →
bölüm → import → OEP → tohum → devirt; bağımlılık genişletmesi otomatik;
her aşama kanıt alanlı (K8). Bu tur `emulator` halkası eklendi (aşağıda).

## 1) AŞAMA H ADIM-1 — x86 EMÜLATÖR + ÇOKLU-YOL İZLEME (Ö61-Ö64)

**Ö61 — emülatör (vmp394/emulatu.py, ~1000 satır, 24 birim testi):** x86-32
alt-küme yürütücü — tam bayrak semantiği (inc/dec CF korur · imul taşması ·
shift sayısı &31 · 16-bit üst-yarı korunumu · 8-bit yazmaç eşlemesi),
SIB/disp32 çözümleme, pushfd/popfd, xadd/bt*/movsx/movzx/bswap/cmovcc,
aam/aad/xlat, seyrek sayfalı bellek + yumuşak mod + yazma günlüğü (geri
sarma). **Canlı kanıt:** `xchg esi,[esp+ebx+0x8e756a5e]` — ebx+disp
mod-2³² iptali [esp+0x10]'a düşer (V474-1'in "hatalı erişim" sandığı
yığın-içi gerçek erişim); `mov ebx,[esp+ecx+0x9dd9b30c]` aynı iptal →
[esp+0xC]. Doğrusal çözümlemenin göremediği zincir yürütmede açılır.

**Ö62 — dönüş adresi tiyatrosu:** stub, trampoline dönüş adresini `pop`
alıp **argüman yuvasına DEPOLAR** (SIB-iptalli xchg), zincir boyunca
taşır, sonra argümanı geri koyar — kimlik kanalının **sabitlerde**
olduğunu gizleyen sahne (Ö59 sabit-benzersizliğiyle tutarlı). Leke izi
bellek-yuvalarını da izler (yazmaç→yuva→yazmaç taşınır); sabit tohumlu
leke (mov reg,imm32) eklendi.

**Ö63 — belirsizlik-izli ÇATAL arama (coklu_yol_izle):** çağıran
yazmaçları/argüman/çalışma-zamanı sıfır-yükleri *belirsiz* işaretlenir;
belirsiz bayraklı koşullu dalda **iki yön de aranır** (geri-sarmalı DFS,
bellek yazma günlüğüyle); kod-içi dolaylı call/jmp **zincir halkası
olarak izlenir** (çözümleyici takibi), yalnız dışsal hedef (çalışma-
zamanı tablo yuvası) terminaldir. **Deterministik terminal** (belirsizlik
= 0 dolaylı duruş) = kimlik adayı. IMGUIM canlı: 40-80 stub 0,5-2 sn;
durum dağılımı ret 45/bütçe 17/dolaylı-jmp 17/dolaylı-call 1;
**deterministik 14/80 — küme ayrışması 14/14 (tekil)**; kimlik değerleri
koçan-başına benzersiz (fseek→0x70fad40e ≠ fseek→0x42026600).

**Ö64 — dürüst kabul raporu:** H4'in ≥%90 koçan↔API **ad** bağlaması bu
tur KARŞILANAMADI: deterministik kimlik değerleri koçan-başına tekil
çıktı (ayrışma %100 ama ad yok). Ad bağlama = çalışma-zamanı tablosunun
(decode .idata 16-bayt şifreli kümeler, Ö57) statik çözümü + Y73 VIP
tablo-yürüyüşü → **H4 adım-2**. Küme-oylama ve terminal-değer saflığı
denemeleri dürüstçe REDDEDİLDİ (tekil-küme yanılsaması: 257 koçan → 257
küme "%100" üretir — kanıt değeri yok).

**Araç yüzeyi (v0.5.0):** `unpack --stage devirt` (referanssız) artık
`emulator` bloğu taşır: koşulan stub sayısı + durum dağılımı +
deterministik terminal oranı + örnekler (kanıt alanlı).

## 2) İÇİNE BAKMA KAMPANYASI (V475-5 — üç hedefin decode+ham içeriği)

**Lisans penceresi — EVET, üçünde de var (farklı biçimlerde):**
- **SING2:** `[Singularity (Beta)]` ImGui formu — `##button · Enter your
  token: · Authenticate · ##token · F12 To Open/Close Menu. Enjoy!` —
  token girişli lisans formu (ImGui içinde, ayrı pencere değil).
- **SING:** `New HWID: %s · Old HWID: %s · login thread: · get_hwid_hook`
  — HWID bazlı oturum + login iş parçacığı.
- **MOB:** `.?AVActivationRequest@@ / .?AVDeactivationRequest@@`
  (C++ sınıfları) + `ConnectLoginServer_FUNCTION` + `HandShake` —
  aktivasyon sunucusuna bağlanan lisans katmanı.

**ImGui menüsü — EVET, tam envanter okunuyor:**
- **SING/SING2:** Dear ImGui **1.90.6 (19060)** + imgui_impl_dx9 +
  imgui_impl_win32 + xinput1_3/1_4 (klavye/gamepad). MOB: **imgui_impl_dx11**.
- Menü ağacı (SING2): `Combo Hack · Extrapolate · Set Rotation · Clone ·
  Attack Hack · No Safe Zone · Every Player Attackable · Teleport (Move
  type/Min-Max Level) · TeleportPopup · farmbot_child (What to farm:
  Monsters/Metins) · Auto Pickup · Auto Fish · Vacuum · Visuals ·
  Players · Mobs · Develop · [GM]Hacker (skip_collision/no_safe_zone)`.
  SING ek: `Boost (Arrows) · Move Speed · Attack Speed · Attackable`.
  MOB ek: `WaitHack · Radius · Detector · Show Npc · Show Ores`.
- Ayrıca SING2: `Logging in... · Selecting character...` (otomatik giriş
  akışı) ve libcurl statik (AUTHENTICATE/HTTP3 dizileri).

**SendAttackPacket — dizge olarak YOK; protokol düzeyinde EVET:**
- SING: **72 adet `HEADER_CG_*`** (Metin2 istemci→sunucu protokol başlığı:
  `HEADER_CG_ATTACK, HEADER_CG_CHARACTER_MOVE, HEADER_CG_FISHING,
  HEADER_CG_CHAT, HEADER_CG_LOGIN…`) + **17 hook adı**:
  `unknown_send_hook, IsAttacking_hook, get_hwid_hook, speed_hook,
  movement_hook, instance_hook, update_hook, process_hook…` — oyunun
  paket-gönderim yolunu kancalayıp CG başlıklarıyla paket üretiyorlar
  (adı geçen `SendAttackPacket` ihracatını çağırmak yerine protokolü
  kendileri kuruyor). MOB: CG dizisi görünmüyor (farklı kod tabanı —
  vtable/doğrudan çağrı; dizge düzeyinde kanıt yok, dürüst not).
- SING2: hook/CG dizgeleri görünmüyor (yeni bina — ya ayıklandı ya
  gizli; pattern imzaları yaşamaya devam ediyor, aşağıda).

**Pointer / pattern-scan — EVET:**
- SING: **18 joker-desen imzası** (`E8 ? ? ? ? 8B 4D EC 89 48 30`,
  `56 8B F1 E8 ? ? ? ? 85 C0 75 ? 8B CE…`, `83 B9 ? ? ? ? ? 75 ?…`) —
  çalışma-zamanı imza taraması (ASLR dayanıklı işlev bulma).
- SING2: **13 imza** (`A1 ? ? ? ? 68 ? ? ? ? 50 8B 08 FF 51 ? A3`,
  `8B 0D ? ? ? ? E8 ? ? ? ? E9 ? ? ? ?…`).
- MOB: ASCII desen dizgisi 0 — imzalar derlenmiş/binary biçimde ya da
  vtable yoluyla (dizge düzeyinde kanıt yok).
- **Anti-analiz:** SING `cheat engine · scylla · Please Close` (araç
  tespiti!). SING2/MOB'da görünmüyor.

**Gizli JSON çıktısı:** out/v475/icine_bakma.json + derin_bakis.txt.

## 3) %100 METRİK TANIMI + MEVCUT DEĞERLER (yönetim sorusu 2-3)

| # | Metrik (%100 koşulu) | Şimdiki değer | Kaynak |
|---|---|---|---|
| M1 | Yöntem kataloğu: 445/445 Y indeksli + testli | **445/445 = %100** ✅ (bu tur) | test_yontem 7/7 |
| M2 | L0 tespit paketi: 2 TP + 2 AÇILMIŞ + 3 negatif | 7/7 = %100 ✅ | test_tespit |
| M3 | L0.5 profil matrisi: 5 gerçek örnek 0 uyumsuz | 5/5 = %100 ✅ (MOB·SING·SING2·IMGUIM×2) | test_surum 25 |
| M4 | L2 statik unpack: altın sha256 + aile-dışı | 2/2 altın bayt-özdeş + IMGUIM + SING2 = %100 ✅ | test_altin/test_fikstür |
| M5 | L2.5 çift-doğrulama (özgün çift varsa) | IMGUIM TAM ✅ · SING2 iç-tutarlılık (çift yok) | V471/V473 |
| M6 | L3 tohum: 4 profil ölçekli envanter | MOB 2.970 · SING 1.997 · IMGUIM 1.596 · SING2 2.719 = %100 ✅ | test_tohum 12 |
| M7 | L4-referanslı devirt: .text bayt-özdeş | IMGUIM 752128/752128 = %100 ✅ | test_devirt |
| M8 | L4-referanssız: envanter→anatomi→isim→**emülatör**→kimlik→API-ad→geri-yazım | envanter+anatomi+isim ✅ · emülatör+deterministik kimlik ✅ (bu tur) · **API-ad bağlama: H4-adım-2** ◐ · referanssız geri-yazım ⬜ → **~%50** | V474+V475 |
| M9 | L5 kapsül: ayar×halka kabul zinciri | 5×7 TAM = %100 ✅ | test_karsi_uretim 16 |
| M10 | Sürüm ekseni: universalAllver 12 örnek | 2/12 ◐ (dış girdi bekler) | asama_surum |
| M11 | Test paketi yeşil | **134/134** ✅ (98→134: +24 emülatör +5 aşama +7 katalog) | tümü |
| M12 | Üç-yüz birliği: doc↔KB↔kod çapraz-test | ✅ test_kb + test_yontem | test_kb |

**Ağırlıklı genel: ~%91** (M8 ve M10 kalan ana kütle). Rehber §1b güncellendi.

## 4) NSA-SEVİYESİ DEĞERLENDİRME — "%100" NE OLURDU, NEREDEYİZ?

**"Çözdük" iddiasının NSA-seviyesi tanımı (hedef başına):** (a) her
paketlenmiş bölüm bayt-özdeş geri gelir [L2], (b) her korunan fonksiyonun
korunmamış kaynak mantığı geri yazılır [L4 — IMGUIM'de koçan sınıfı
bitti; MOB/SING'de VM handler çözümü], (c) her koruma sabiti/formülü
kanıtlanır ve karşı-üretilir [L5 + Y17/Y22 sınıfları], (d) özgün dosyadan
artık hiçbir bilgi gizli kalmaz (çalışma-zamanı tabloları dahil).

| Hedef | Statik unpack (L2) | Devirt (L4) | İçerik okuma | Genel |
|---|---|---|---|---|
| metin2-mobware-v3.dll | **%100** (altın sha bayt-özdeş) | tohum %100 · handler-referanssız ◐ | menü/lisans/aktivasyon ✅ (bu tur) | ~%80 |
| Singularity_final.dll | **%100** (altın sha) | tohum %100 · handler ◐ | menü/token/HWID/CG-72/hook-17/pattern-18 ✅ | ~%80 |
| Singularity.vmp.dll | **%100** (V474 çıktı; iç-tutarlılık) | tohum 2.719 ✅ · kimlik→API ◐ | ImGui 1.90.6 + token formu + 13 pattern ✅ | ~%75 |
| ImguimDemo.vmp.exe | **%100** + referansla .text 752128/752128 | referanslı ✅ · referanssız ◐ (M8) | — (demo) | **%99+ (ref)** / ~%50 (ref'siz) |

**Ne yapabilirdik (NSA kapağı):** MOB/SING'in 2.970+1.997 handler-girişli
VM kümesini Y73 serimiyle tek-tek çözüp orijinal C++ mantığını (menü
davranışı, farmbot karar ağacı, paket üretimi) tam kaynak düzeyine
indirmek; SING2'nin 16-bayt şifreli çalışma-zamanı tablosunu çözüp
koçan→API haritasını referanssız kapatmak; bunlar H4-adım-2+ planında.

## 5) KOD VE BELGE DEĞİŞİKLİKLERİ

| Dosya | Değişiklik |
|---|---|
| vmp394/emulatu.py | **YENİ** (~1000 satır): Bellek + Emulator + DalBelirsiz + bellek_gorseli + stub_izle + coklu_yol_izle |
| vmp394/asama_devirt.py | emulator_asamasi + referanssız_devirt'e bağlama |
| vmp394/__init__.py | v0.5.0 |
| knowledge/yontem_endeksi.yaml | **YENİ**: 445 Y tam kataloğu (durumlu) |
| tests/test_emulatu.py | **YENİ**: 24 birim testi (bayrak/SIB/decoy/leke/duruş) |
| tests/test_yontem.py | **YENİ**: 7 katalog bütünlük testi |
| tests/test_devirt.py | +5 (18→23): emulator aşaması |
| doc/BL_07_Mutasyon.md | §4d — emülatör yöntemi (Ö61-Ö64) |
| DEV_PROJECT_GUIDE.md | v1.5 — Ö61-Ö64 + H4-adım-1 satırı + §1b metrik tablosu (M1-M12) |
| CHANGELOG.md | v0.5.0 |
| scripts/v475_0..6 | denetim · stub inceleme · izleme · saflık ölçümü · yakınsama bağlama · içine bakma · yöntem endeksi |
| out/v475/*.json | kanıt çıktıları (7 dosya) |

## 6) SONRAKİ HALKALAR

1. **H4 adım-2:** decode .idata 16-bayt şifreli kümelerinin statik çözümü
   (çalışma-zamanı tablosu) + deterministik kimlik değerlerinin tabloyla
   eşlenmesi → koçan↔API **ad** bağlaması (kabul ≥%90 yeniden ölçülür).
2. **H4 adım-3:** referanssız .text geri-yazımı (bağlama kapanınca).
3. **universalAllver:** 10 dış örnek (kullanıcı girdisi).
4. **İ6:** eski turun süreçleri öldürüldü (v418 kalıntısı, 144% CPU);
   kampanya bir sonraki restart'ta sürer.

**Yönetim kararı bekleyen:** yok — planlı akış sürüyor.
