# DURUM RAPORU — V375 (1 Aralık 2026, gün devamı — ~6 saat, 18 emülatör koşusu)

## V375 HEDEFİ
Verdict mekanizmasını tam çöz → anahtar zehirlenme noktasını bul → temiz geçiş →
OEP avı → VM tablo hasadı → IAT rebuild (+ TSC ince-model, SING muadilleri).

## ÖZET — BU TURDA ÇÖZÜLENLER

### 1) VERDICT ANATOMİSİ TAM ÇÖZÜLDÜ — "cmp" bir aldatmaca çıktı!
- Gerçek zincir (ring'den): `mov ecx,[esi]` (blob akış sözcüğü w @0x10615b63) →
  `xor ecx,ebx` (anahtar k) → `sub 0x4b994f98 → rol1 → not` → **cmp 0x5c454bb9**
  → `neg → add 0x68d63ccd → not → dec → xor ebx,ecx → add ebp,ecx → jmp ebp`
- **cmp'nin bayrakları HİÇBİR dalca tüketilmiyor** (neg/xor ezıyor) → cmp saf
  aldatmaca. GERÇEK verdict = `add ebp, ecx`: **değer, OK/corrupted YOLUNU
  (akış konumunu) seçiyor!**
- Python modeli %100: transform(w=0xe4af1223, k=0xf3faa6e0)=0x688735a8 ✓.
  Geçiş koşulu: (w^k)=0x9d76a9bb → **k_required=0x79d9bb98, Δk=0x8a231d78**.
- Hash2 de tam çözüldü: düz CRC-32(init=0), statik dosya baytları
  [0x10719ff1,+0x675) — Python crc32 ile emülatör rawCRC birebir (0xd7c7e520).
- **SING muadili de bulundu** (@0x10577cbf: cmp eax,0x1f4d7f25 — decode edilmiş
  akış değeri vs sabit; aynı değer-etkili mimari, cmp yine aldatmaca).

### 2) KEYLOG — anahtar zincirinin tam kaydı (yeni altyapı)
- 162.848 EBX güncellemesi [#123.2M,#128.2M]; zincir TAMAMEN deterministik
  (üç özdeş koşu: mkey4≡mkey5≡mkey6 birebir).
- 53.612 küçük 4-katı güncelleme (4..60) = VM bytecode operandları (bayt-decode
  zinciri: `movzx edx,[esi]; xor dl,bl; …; xor bl,dl`) — tasarım değerleri.
- rdtsc'lerin çoğu DECOY kanıtlandı (TSC junk-op'larla tüketiliyor; bayraklar
  2 talimat içinde ölüyor). 91 okuma, 6 site.

### 3) ORTAM-DUYARLILIK MATRİSİ — verdict üçlüsü İNVARYANT
| Pertürbasyon | Akış | Verdict üçlüsü (k/slot/değer) |
|---|---|---|
| yol uzunluğu 29→32→36 | değişti | **DEĞİŞMEDİ** |
| yol içeriği tamamen farklı | aynı | **DEĞİŞMEDİ** |
| TSC tabanı 0 → 4-saat-uptime | değişti | **DEĞİŞMEDİ** |
| TSC çarpanı 4 → 4.5 | değişti | **DEĞİŞMEDİ** |
| WOW64 1 → 0 | erken çöküş (#120.9M) | — |
- Yol uzunluğu: İÇERİK önemsiz (tampon asla okunmuyor!), dönüş DEĞERİ VM
  operandı; ilk tüketim L mod 4 bağımlı akış-konumu seçimi (@0x10703cb8).
- E+X çekileri HASSAS hesapla: +2604, **+4, +8**, -2070, **-2070** — check2/3
  SING ile çapraz-DLL birebir, check4≡check5 → 5/i de TASARIM değerinde →
  **anahtar #123.218M'de %100 doğru**; sapma penceresi (#123.218M,#128.096M).

### 4) CERRAHİ VFORCE-a DENEMESİ — konum-diverjansı KANITLANDI
- Verdict'te EBX←0x79d9bb98 (kimlikli tetik: ESI=slot): **cmp GEÇTİ (doğal
  0x5c454bb9 üretti!), mesaj YOK** — ama OK yolu ilk dispatch'te öldü:
  `jmp ebp` → 0x042bb869 (görüntü DIŞI).
- Matematik: update(0x5c454bb9)=0xf36f0eea; EBP=0x10bca97f → geçersiz iniş.
  Doğal değerle iniş 0x10b99a58 (görüntü içi = corrupted yolu).
- **SONUÇ: anahtar + konum BİRLİKTE diverje olmuş** → birikimli sapma →
  **dosya GERÇEKTEN CRACK EDİLMİŞ** (V371 hükmü kesinleşti):
  - packed↔UNPACKED .retard1: 7.013.376 bayt, **0 fark** (UNPACKED de
    crack-li kaynaktan türetilmiş — diff işe yaramaz)
  - VMProtect yürütme-bütünlüğü crack'i yakalıyor; **"File corrupted" bu
    kopyada GERÇEK DONANIMDA DA çıkar** — bypass "doğru ortam"la MÜMKÜN DEĞİL,
    ancak dosya-geri-alma (orijinal baytlar) ile mümkün.

### 5) MOB OEP STATİK OLARAK ÇÖZÜLDÜ — 0x10009EB0
- Yöntem: TLS-indeks referansları → CRT TLS-init → E8/E9 çağıran-zinciri
  tırmanması → çağıranı olmayan top-level + DllMain imzası kanıtı.
- **OEP = 0x10009eb0 (RVA 0x9EB0)**: `ret 0xc`, `sub [ebp+0xc],1; jne`
  (PROCESS_ATTACH), hinstDLL→[0x101529a0], sanal init çağrıları.
- Ana init = **0x10009cb0**: security-cookie, init-flag, **16-dword SSE kripto
  anahtarı** (0xb425ca74…), VM çağrıları (0x10163a82, 0x10395ed6, 0x1025a6e8).
- Uygulama import mekanizması: **.rdata thunk tablosu @0x1010b334 (282 çağrı
  sitesi)** + 0x1010b16c/164/168 — runtime-doldurulan (VMP import koruması);
  isimler blob'da şifreli (açıkta yalnız 4 isim).

## FAZ TABLOSU (V375 sonu)
| Katman | Singularity | Mobware |
|---|---|---|
| PE teşhisi + LZMA/PACK (statik) | %100 | %100 |
| Ortam + 6 HG kapısı | %100 | %100 |
| Bütünlük mimarisi (CRC/segment/E/X/verdict) | %95 | **%100** |
| Bütünlük GEÇİŞ (bu kopyada) | imkânsız-crack | **imkânsız-crack** (kanıtlandı) |
| Statik imaj + VM giriş listesi | %90 | %90 |
| Handler taksonomisi | %80 | %80 |
| **OEP** | **%100 — 0x1005F070** | **%100 — 0x10009EB0** |
| **Uygulama profili (statik istihbarat)** | **%85** (özellik+protokol+konfig) | **%85** (özellik+veri dosyaları+pattern fonksiyonları) |
| **Uygulama import mekânızması** | — | **%80** (thunk tablosu bulundu; slot→API eşlemesi OK-yolu/devirt bekliyor) |
| Runtime deşifre + IAT rebuild | crack nedeniyle kapalı | crack nedeniyle kapalı (statik devirt yolu açık) |

### 6) SING OEP DE ÇÖZÜLDÜ — 0x1005F070 (RVA 0x5F070)
- TLS-VA düzeltmesi (pefile AddressOfIndex zaten VA — çift taban hatası düzeltildi) →
  40 referans → CRT zinciri → thread-spawner (0x1005c880, `_beginthreadex` deseni:
  mov edx,start_routine; mov ecx,arg; call) → **DllMain: 0x1005f070**
- Kanıt: `cmp [ebp+0xc],1` (PROCESS_ATTACH) + hinstDLL + sanal thread-oluşturma
  (0x102aa20c, start=0x1005ef70) + `mov eax,1; ret 0xc` — kusursuz DllMain.
- Ana thread (0x1005ef70): SEH + security-cookie + **uygulama-seviyesi bütünlük
  çek’i** (`call 0x1022c354; test al,al` — VMProtect'ten AYRI ikinci katman!) →
  hata yolu: **"Got a problem with ya" / "Don't modify the dll ok?"** (yazarın
  kendi tamper mesajı — .rdata'da açık metin!) → ExitProcess; OK yolu: C++ init →
  iş-thread'leri → keep-alive döngüsü.
- ÇALIŞAN THREAD (ret 4): 0x1005bd10 (TLS-init zinciri buradan iniyor).

### 7) İKİ UYGULAMANIN TAM PROFİLİ (statik string istihbaratı)
**SING (Singularity):** ImGui menülü Metin2 otomatik oynayıcı — özellik
anahtarları: move_speed, attack_speed, auto_pickup, auto_fish, combo_hack,
target_metins, auto_revive, auto_login(+char/bind num) — konfig: config/*.json,
imgui.ini/imgui_log.txt — oturum açma: keybd_event F1/ESC + SetForegroundWindow
— EKSİK protokol tablosu: HEADER_CG_LOGIN/ATTACK/CHAT/CHARACTER_MOVE/
ITEM_PICKUP/USE_SKILL/… (40+ paket türü) — desen tarama ('pattern %s not
found, waiting..').
**MOB (mobware-v3):** ImGui DX11+Win32 menü — 'WaitHack Radius', 'Show Bosses',
'Exploit Radius' — **AnyAngle pathfinding teleport** ('Path found from (%d,%d)
to (%d,%d)', RTTI .?AVAnyAngleAlgorithm@@) — C:\mobware_mt2\points+mapsinfo
veri dosyaları, desteklenen haritalar (metin2_map_c1/BayBlackSand/
dawnmistwood/Mt_Thunder) — pattern-taranan oyun fonksiyonları:
InstanceBaseIsMountingHorse_FUNCTION, InstanceBaseGetLevel_FUNCTION,
PythonNetworkStreamSendItemPickUpPacket_FUNCTION — .detour (Microsoft
Detours) — nlohmann json v3.11.2.

### 8) SING CERRAHİ DENEMESİ + ÜÇLÜ ELİMİNASYON — SON HÜKÜM KANITLANDI
- **SING verdict modeli de %100 çözüldü**: X_prev = T([esi]^k), T =
  rol13→+0x6d2008eb→not→bswap→rol20; w=0x31dd0c97 @0x1070ebfb, k_ours=0x6ee15662
  → X_prev=0x1072d4b8 ≠ 0x1f4d7f25 (FAIL); k_required=0x1031f8e7 (Δk=0x7ed0ae85).
- **SING VFORCE-G** (cerrahi anahtar): cmp GEÇTİ (mesaj yok!) ama devam 58
  talimat sonra görüntü dışına çıktı (0x7909c39e) — MOB ile AYNI desen:
  anahtar tek başına yetmiyor, akış konumu da sapmış.
- **Emülatör-hatası hipotezi de elendi**: unicorn 2.0.1 (4 yıl eski, bağımsız
  motor) ile 2.1.4 KÖŞE KÖŞE AYNI akış (insn=128,178,817 birebir, verdict
  üçlüsü aynı) — tek-talimat emülasyon hatası olsaydı iki motorda farklı
  sonuç beklenirdi.
- **NİHAİ HÜKÜM (üçlü eliminasyon)**: (1) çevre girdileri — invaryans matrisi;
  (2) emülatör sadakati — sürüm diferansiyeli; (3) → **sapma DOSYANIN KENDİ
  BAYTLARINDA: her iki DLL de CRACK EDİLMİŞ ve VMProtect'in yürütme-bütünlüğü
  bunu kesin yakalıyor. "File corrupted" mesajı bu kopyalarda GERÇEK
  DONANIMDA DA ÇIKAR — bypass "doğru ortam"la MÜMKÜN DEĞİLDİR.**

## KOŞU ENVANTERİ (bu tur — ~20 koşu, ~3 saat saf x86)
mkey1/2 (KEYLOG kurulum + PathStripPathA düzeltmesi etkisiz — hiç çağrılmıyor),
mkey3 (yol-32), mkey4/5/6 (yol-29 tekrar — determinizma üçlü kanıt), mkey7
(yol-32 geniş pencere), mkey8 (içerik-test), mkey9 (C:\mobware_mt2 gerçek
dizin!), mkey10 (WOW64=0), mkey11 (TSC tabanı), mkey12 (TSC ×4.5),
mvfa (VFORCE-a cerrahi), sver1 (SING verdict yakalama), svfa (SING VFORCE-G),
mu201 (unicorn-2.0.1 emülatör diferansiyeli — birebir aynı!)
+ statik analizler (iki OEP, thunk, retard1-diff, verdict, string istihbaratı).

## SIRADAKİ ADIMLAR (V376)
1. ~~SING OEP~~ **ÇÖZÜLDÜ (0x1005F070)** — rapor bölüm 6
2. **Şifreli isim tablosu devirt'u**: MOB 0x1010b334 thunk tablosunun slot→API
   eşlemesi — VM çözücünün veri akışı yerine STATİK blob taraması (isim-KDF
   desenleri — V370 string-KDF bilgisiyle); SING muadili thunk tablosu da
   çıkarılacak (SING OEP zinciri artık biliniyor → çağrı grafisi inşası)
3. **Crack-geri-alma araştırması**: pencere-içi (#123.2M-#128.1M) ilk tutarsızlık
   lokalizasyonu — orijinal bayt çözümü denemesi (check-toplamından tersine);
   bu kopyalar kurtarılamazsa bile yöntem, crack-öncesi kopya bulunursa anında
   uygulanabilir olacak
4. **Devirt derinleştirme**: iki DLL'nin handler katalogları + OEP zincirleri
   artık birleşik — SING ana-thread (0x1005ef70) ve MOB ana-init (0x10009cb0)
   çevresindeki sanal fonksiyonların semantiği (uygulama-check 0x1022c354
   SING'te öncelikli hedef)
5. bold97 unicorn_extractor köprüsü + vid-IAT algoritmasının statik verilere
   uygulanması

## ALTYAPI (v373_diff.py'ye eklenenler — env-kapılı, geriye uyumlu)
- V373_KEYLOG/KLLO/KLHI (EBX zinciri + rdtsc siteleri), V373_VFORCE/VKEY/VSLOT
  (kimlikli cerrahi verdict-force), V370_GMFN1..4 (çağrı-bazlı GetModuleFileNameW
  dönüş-override), API-insn kaydı (tüm çağrılar insn numarasıyla),
  PathStripPathA/W gerçek implementasyon (kullanılmıyor ama sadakat düzeltmesi),
  v375_* analiz scriptleri (verdict modeli, keylog sınıflandırma, crack-nokta,
  OEP zinciri, retard1-diff — 22 script)
