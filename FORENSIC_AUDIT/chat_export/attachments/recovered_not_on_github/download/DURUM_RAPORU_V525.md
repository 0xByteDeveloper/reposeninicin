# DURUM RAPORU V525 — "Üç repo (KozVM/KozCRC/KozDbg) kendi araçlarıma" TURU

Tarih: 16.12.2026 · ZBX köprüsü session=589fc72a5ab7 · ajan canlı (tüm tur boyunca)

---

## 0. TALİMAT
Kullanıcı: "cheat menü hangisindeyse görelim" + iki hata mesajı (VM + debugger) +
"https://github.com/ivanpotatoes/KozVM (antivm), KozCRC (crc32 bp), KozDbg (antidbg) —
bu repoları kendi kullanacağın şekle sokarak engellerden kurtulabilirsin."

## 1. ÜÇ REPO ÇEKİLDİ VE PORTLANDI (eklenti değil, kendi araçlarım)

### A) KozCRC → scripts/koz_crc_kesif.py (TAM STATİK PORT)
- CrcLayout.h algoritmasının birebir Python çevirisi: ROL7 sarmal-anahtarlı XOR
  kayıtları, PE-header çapası, geri-yürüyüş, tablo haritalama.
- **YIĞIN BULGU**: loader'ın disk-CRC tablosu TEK kopya, dosya 0x4236ed, seed=0x66d152a1:
  kayıt#0 [0x120, +0x390fd4) crc=0x00946bfb — **V523/V524'ün yamalı baytları (0x17a4a,
  0x36073d) bu aralığın İÇİNDE** → disk-CRC kapısı VMP kontrolleri geçilince devreye
  girecekti.
- **V525 üretildi** (scripts/koz_v525_uret.py): kayıt#0'ın beklenen-CRC'si yamalı içerikle
  yeniden hesaplandı (0x2f089a8a) + tablonun tamamı yeni sarmal zincirle yeniden
  kodlandı (kayıt#1-3 değerleri aynı) → ileri-yürüyüş doğrulaması 4/4 EŞLEŞİYOR.
  Bu, KozCRC'in canlı "sonuç düzeltmesi"nin statik karşılığıdır.
- Fark: V524→V525 = 40 bayt @0x4236f5 (PC'ye fs.write ile .ps1 fark-yaması gönderildi,
  SHA doğrulandı: 9a301b1d9c9ca730...).

### B) KozVM → zaten portluydu (V523): kozcpuid TCG plugin + keşif.
### C) KozDbg → C# debug döngüsüne gömüldü (v526→v528 evrimi, §3).

## 2. PC CEPHESİ — KANIT ZİNCİRİ (VLM DOĞRULAMALI)
1. **V524 (çift-site CPUID kesik, disk-CRC bozuk) — kontrol koşusu**:
   süreç 75 sn canlı, pencere YOK, VM diyaloğu SÜRÜYOR (vlm_v524_t20.json):
   "Sorry, this application cannot run under a Virtual Machine."
   → CPUID kesme tek başına yetmiyor: 3.9.4'ün firmware-tarayıcı bacağı (KozVM 394:
   GetSystemFirmwareTable→returnZero) PC'de (VMware) yakalıyor; tezgahta (wine stub)
   yakalanmıyordu — tezgah "geçti" kanıtı bu yüzden yanıltıcıydı.
2. **V525 (disk-CRC düzeltilmiş) — debugger'sız**: aynı VM diyaloğu (beklenen: VM kapısı
   CRC kapısından önce).
3. **V525 — KozFull-32 debug döngüsü altında**: 302 sn pasif bekleme (.text=0, gözcülere
   tek isabet yok) → temiz ayrılma → **"A debugger has been found running in your system.
   Please, unload it from memory and restart your program."** diyaloğu (vlm_v527.json).
   → kullanıcının alıntıladığı İKİNCİ mesaj da artık kanıtlı.

## 3. KOZDBG-32 PORTU SIRASINDA ÇÖZÜLEN 5 DERS (WOW64 debug döngüsü)
1. DEBUG_EVENT kod haritası: 1=EXCEPTION, 3=CREATE_PROCESS, 6=LOAD_DLL (v523 eşlemesi
   tersmiş); ExceptionCode @ev+16 (64-bit çağırandan hizalama).
2. WOW64 çift başlangıç-BP'si: ilki 64-bit ntdll (Ldr=0), **asıl kurulum anı ikincisi —
   STATUS_WX86_BREAKPOINT 0x4000001F** (DBG_NOT cevabı süreci öldürüyor!).
3. DR isabetleri WOW64'da **0x4000001E (WX86_SINGLE_STEP)** olarak gelir (0x80000004 değil).
4. 32-bit LDR girişi: BaseDllName.Length @0x2C, Buffer @0x30 (v523'ün taraması hep sessiz
   başarısızmış — fw gözcüsü hiç kurulmamış).
5. x64 CONTEXT tamponu 16-bayt hizalı olmalı (Marshal.AllocHGlobal) — byte[] marshallingsi
   SetThreadContext'i sessizce düşürüyor.
- **Cookie fırtınası deşifre**: VMP stub'ı NtQueryInformationProcess(ProcessCookie=0x1A,
  h=0xFFFFFFFF) sorgusunu sıkı döngüde çağırıyor; TF-atlatma dansı WOW64 geçişini bozup
  sorguyu hep başarısız yapıyor → sonsuz tekrar. Çözüm: 0x1A doğrudan sahtelenir (başarı +
  cookie değeri), TF-dansi KALDIRILDI.
- **Blog (ivankozlovsky.com) 3.9.4 kontrol haritası alındı**: 13 kontrol — PEB, NtSetInfo-
  Process(0x28), TitanHide aygıtı, DebugPort(7)→0 yaz, DebugObjectHandle(0x1E)→0xC0000353,
  hizasız çıktı→0x80000002 (0/C0000005 "uyarı"), DebugObject sayaçları, ThreadHide sorgusu
  →hidden=1/2, KdDebugger(0x23)→00 01 devam, ikinci DebugPort→R8 temizle, DEADC0DE
  NtClose→yut, **saved-CONTEXT DR7 toplamı→sıfır**, DbgUiRemoteBreakin geç-kurulum engeli.
  v528: ctx-DR gizleme her istisnada + qip32 bataryası (7/1E/1F/1A/hizasız) kuruldu.

## 4. TEZGAH (RENDER CEPHESİ) — KRİTİK DURUM
- Sandbox geri-döüşünde **tezgah silinmiş** (qemu-10.0.13 derlemesi + w32root + prefix YOK;
  kozcpuid.so + kurulum reçeteleri SAĞDURUYOR: scripts/v498_tezgah_kur.sh).
- **ld_run12.log (silinmeden son kalıntı) altın değerli**: loader tezgahta unpack sonrası
  TÜM DX11 yığınını yüklüyor (d3d11, dxgi, wined3d, opengl32, D3DCOMPILER_43, MSVCP140,
  concrt140...) + firmware stub'ı geçiyor + INT3 probları SEH'de.
  Tek engel: `nodrv_CreateWindow` — wineboot/PnP boot hiç tamamlanmamış (zincir-SKIP) →
  görüntü sürücüsü kaydı yok → pencere yok. Çözüm: tezgahı kur + wineboot'u zincirle
  tamamla + Xvfb(:99)+llvmpipe zaten reçetede → **menünün Xvfb ekran görüntüsü = bitiş**.

## 5. TURUN NET KARNESİ
- KozCRC: TAM STATİK PORT + V525 (4/4 kayıt eşleşen tablo) ✓
- KozVM: V525 politikası PC'de VM mesajını YOK EDEMEDİ (firmware bacağı canlı fake gerektiriyor)
- KozDbg: 5 WOW64 derin-dersi + cookie-sahtesi + 13-kontrol haritası; debugger altı 302 sn
  pasif bekleme → ayrılma → "debugger found" — baterinin kalan bacakları (QIT-hidden=1,
  DebugObject sayaçları, zamanlama) hâlâ açık.
- İki hata mesajı da VLM'le belgelendi; menü (ImGui) henüz EKRANDA YOK.

## 6. ÖNERİLEN SONRAKİ TUR (sıra)
1. **TEZGAH YENİDEN KURULUMU** (reçete hazır; qemu 10.0.13 + 2 yama (execve-zincir,
   ET_DYN 0x70000000) + 209-deb wine32) → wineboot tam boot → **V525 tezgahta koş →
   Xvfb ekran görüntüsü** — menü orada (loader'ın DX11 yığını tezgahta zaten tam yüklüyor;
   debugger savaşı yok, VM kapısı stub'la geçiyor, CRC V525'le düzeltilmiş).
2. PC alternatifi: v528'e QIT(0x11→hidden=1) + NtCreateDebugObject bacağı + zamanlama
   dayanıklılığı eklemek.

## 7. TESLİMATLAR
- download/v525_kanit/: V524 kontrol + V525 koşuları (ekranlar + vlm_v524_t20.json).
- download/v527_kanit/: KozFull-32 koşu logu + ekranlar + vlm_v527.json (debugger diyaloğu)
  + v527_win_list.json.
- scripts/: koz_crc_kesif.py, koz_v525_uret.py, koz_v525_pc.py, v526/v527(koz_v526/527_pc
  sürücüleri), v526_kosu.ps1, v527_kosu.ps1 (v528 içerikli), v524_upload_resume.log.
- PC'de: V524/V525 exe'leri + v525_yama.ps1 + v526/v527 koşu betikleri + loglar.
