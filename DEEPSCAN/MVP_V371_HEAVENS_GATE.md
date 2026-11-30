# V371 — HEAVEN'S GATE KÖPRÜSÜ: WIN7 YOLU AÇILDI, MOBWARE=KIRIK KANITLANDI, SINGULARITY CHECKSUMU GEÇTİ

**Tarih:** 30 Kasım 2026 · **Talimat:** "dev çalış, her önemli durumda GitHub'a push et, kendine her adımda hatırlat."

---

## 1) ÖZET — BU TURUN ÜÇ DEV SONUCU

1. **HEAVEN'S GATE KÖPRÜSÜ ÇALIŞIYOR:** Win7 yolundaki `ljmp 0x33:...` (64-bit mod geçişi) ikinci bir Unicorn (64-bit) instance'ıyla emüle ediliyor: bellek kopyası → 64-bit koşu → `retf` yakala → bellek+yazmaç geri → 32-bit koşu sürer. **6 geçiş × 2 DLL = kusursuz.** ESP düzeltmesi: `retf_rsp - 8` (32-bit kare 8 bayt, 64-bit retf 16 söker).
2. **metin2-mobware-v3.dll GERÇEKTEN KIRILMIŞ/YAMALANMIŞ:** Win7 yolunda 6 kapı geçildi ve VMP'in kendi mesajı geldi: **"File corrupted! This program has been manipulated and maybe it's infected by a virus or cracked"** — VMP'in dosya-bütünlük hükmü. Kapılar deterministik (imaj+yığın+sabitler; ortam verisi YOK), imajımız gerçek loader ile birebir (bölüm-bazlı eşleme, boşluklar sıfır, IAT tek okuma) → hüküm DOĞRU: dosya derleme sonrası değiştirilmiş.
3. **Singularity_final.dll TEMİZ — CHECKSUM GEÇİLDİ:** Aynı köprüyle 6 kapı (dönüş değerleri mobware ile BİREBİR: 0x30, 0x47, 0x25, 0x27, 0x0c, 0x0c — aynı VMP runtime dizisi), **"File corrupted" YOK** — yeni faza geçti (ntdll'den NtRaiseException/NtContinue çözüyor = istisna-tabanlı kontrol akışı) ve sessiz FALSE döndü (emülatörde istisna sevkiyatı eksik).

## 2) KAPI ANATOMİSİ (V369'dan devralınan ve kapanan sorular)

| Soru | Cevap |
|---|---|
| 0x1078bc56 flip'i neydi? | Ceza döngüsü: 16384-talimatlık VM döngüsü (histogram aliasing tek-EIP sanıyordu); flip VM-içi dal bozuyordu |
| "CRC fazı" neydi? | VM bytecode çözücü döngüsü (xor/rol/neg zinciri = dword şifre çözme) |
| Error 3 nedir? | Win10+ yolunda sürüm/kurulum hatası; Win7 yolunda GEÇİLİR |
| Kapı nerede? | Karar VM bytecode'unda, dallsız (aritmetik seçim) — native flip imkânsız |
| String çözümü neden yavaş? | Kasıtlı: her karakter TAM 41.471 talimat (anti-analiz KDF öğütmesi) |
| 120M "A fazı" neydi? | ~2.904 tur × 41.471 talimat KDF zinciri (ortamdan bağımsız — string'ler doğru çözülüyor) |

## 3) HEAVEN'S GATE KÖPRÜSÜ TEKNİK DETAYI (v371c_kopru.py)

```
32-bit koşu → 0x10bb7f64: ljmp 0x33:0x105617b0 (EA b0 17 56 10 33 00)
  ↓ (kod kancası yakalar)
64-bit Uc instance: tüm bölgeler kopyalanır (imaj+yığın+heap+modüller)
  başlangıç: RAX..RDI = EAX..EDI, RSP=ESP, EFLAGS aynı; r8-r15=0
  sentetik TSC (32-bit tarafla tutarlı, V370_TSC duyarlı)
  ↓ koşu (490k-740k talimat/geçiş, mutasyonlu 64-bit VM kodu)
retf yakalanır (0xCB/0xCA taraması) → rip=çerçeveden, ESP=retf_rsp-8
  ↓ (bellek + yazmaçlar geri kopyalanır, EIP=retf hedefi, dış koşu sürer)
```
- **Segment yazımları atlanır:** `66 8E /r` (mov ss, cx — Heaven's Gate dönüş protokolü; flat modelde no-op). Önek (0x66) yakalanmazsa kaçıyordu!
- **ljmp hedefi çözümü:** `EA + off32 + sel16` → `struct.unpack('<IH', b[1:7])[0]`

## 4) SANAL DOSYA SİSTEMİ (V371 — kzincir'e entegre)

NtOpenFile/NtCreateFile/NtReadFile/NtQueryInformationFile/NtSetInformationFile/NtClose + kernel32 CreateFileW/A, ReadFile, GetFileSize, SetFilePointer, CloseHandle — OBJECT_ATTRIBUTES→UNICODE_STRING yol çözümü, DLL'nin kendi dosyası kayıtlı (self-CRC için). (Henüz çağrılmadı — faz daha erken.)

## 5) KANIT ZİNCİRİ (mobware=cracked hükmü)

1. Kapıların okuduğu 294-323 bağlam slotunda **SIFIR sahte-modül adresi** (img+işaretçi+sayı only) → kapılar deterministik
2. IAT sayfası tüm koşuda **TEK okuma** (slot 0x105cd068=LocalAlloc @insn 58.888) → checksum IAT'yi okumuyor bile
3. Bölüm eşleme difftesti: bellek = dosya (bölüm-bazlı, boşluklar sıfır, başlık birebir) — RSZ=0 bölümleri (.text/.rdata/.data/.retard0) gerçek loader gibi sıfır-map
4. Import tablosu GERÇEK (data dir[1]=0xbba0d0, 15 DLL; IAT dir[12]=0x5cd000/0xa8) → gerçek makinede loader doldurur; bizim dolgu doğru emülasyon
5. Tüm ortam perturbasyonları (modül sırası, IsWow64, OSBuild 22631, ntdll/kernel32 ordinalleri, yol, TSC) → sonuç DEĞİŞMEDİ
6. **Singularity aynı emülasyonda checksum'u GEÇTİ** → emülasyon sadık; fark DOSYADA

## 6) SINGULARITY — YENİ ANA HEDEF

- 6 kapı geçildi (2.45M 64-bit talimat), checksum OK, error yok
- Son faz: `GetModuleHandleA('ntdll.dll')` → export yürüyüşü: **NtRaiseException** (+NtContinue beklenir) çözülüyor
- Ardından DllMain sessiz FALSE — **istisna sevkiyatı eksik**: VMP istisna-tabanlı kontrol akışı (int3/NtRaiseException + kendi SEH/VEH'si) emülatörümüzde yakalanıp doğru şekilde loader'a iletilmiyor
- **Sıradaki adım: Unicorn UC_HOOK_INTR + istisna sevkiyatı (int3/int2E/bölme-sıfır → loader'ın SEH zincirine aktar)** → Singularity'nin bir sonraki fazı (bölüm deşifresi = LZMA unpack + OEP!)

## 7) DOSYALAR

- `scripts/v371_heavens.py` — gözlemsel köprü (ilk keşif)
- `scripts/v371b_kopru.py` — ilk tam köprü (ESP hatası belgeli)
- `scripts/v371c_kopru.py` — ÜRETİM KÖPRÜSÜ: çoklu geçiş + segment-atlama + TSC tutarlılığı + VFS + bağlam/karar/ntdll enstrümantasyonu + imaj-farkı analizi (V371_DLL ile her DLL koşulabilir)
- `work/v371/` — tüm izler: heavens_iz.json, hg*_baglam.json (kapı bağlamları), kapi_sonrasi_okuma.json, sing_win7*.log
- `scripts/v367_kzincir.py` — VFS + dll_path_disk + IAT-dosya düğmesi (V370_IAT_FILE)

## 8) VARLIK MUVAZENESİ (GÜNCEL)

| Katman | Durum |
|---|---|
| PACK/LZMA statik | ✅ %100 (V365) |
| VM protokolü (giriş+EXIT+dispatch) | ✅ üç uç kanıtlı |
| Heaven's Gate (WoW64 64-bit) emülasyonu | ✅ KÖPRÜ ÇALIŞIYOR (6 geçiş × 2 DLL) |
| Anti-debug cephesi | ✅ + UOI_FLAGS/MessageBox/sıralı-export düzeltmeleri |
| Error-3 merdiveni | ✅ aşıldı (Win7 yolu) |
| VMP dosya-bütünlüğü | ✅ mobware=KIRIK (hüküm), Singularity=GEÇTİ |
| **Singularity: istisna fazı** | ⏳ SIRADA — UC_HOOK_INTR sevkiyatı |
| Bölüm deşifresi (runtime LZMA) + OEP | ⏳ istisna fazından sonra |
| VM tabloları / IAT rebuild | ⏳ unpack sonrası hasat |
