# V369 — GERÇEK DÜNYA SİMÜLATÖRÜ + KAPI SAVAŞI: 14 DAL DENENDİ, KAPININ ANATOMİSİ ÇIKTI

**Tarih:** 30 Kasım 2026 · **Talimat:** "simülatörü gerçek dünya koşullarına göre güncelle (virtualbellek aç → yaz → kapa), Yontemler.md'ye ekle, reposeninicin'e push, ne kaldı birebir nokta atışı çözümle — vid / VMProtectDumper / vmprotect-research / KozDbg / VMProtect-Unpacker kaynak."

---

## 1) KULLANICININ SORULARINA NET CEVAPLAR

**S1: "Öğrendiklerini Yontem.md'ye ekledin mi?"**
Hayır — V366-V368 öğrenmeleri WORKLOG'ta kalmıştı. **Bu turda eklendi: Y32-Y40** (Yontemler.md "V366-V369 EKİ" bölümü).

**S2: "Simülatör + unicorn koşusu yetmedi mi? VirtualAlloc gerçekten açıyor muydu?"**
Yetmedi — çünkü **VirtualAlloc shim'i gerçek bölge AÇMIYORDU**: heap'ten bump-adres veriyordu, VirtualProtect no-op'tu (TRUE dönüp hiçbir şey yapmıyordu), VirtualFree hiçbir şey kapatmıyordu, VirtualQuery boş dönüyordu. Kullanıcının "aç → oraya yaz → kapa" teşhisi doğruydu.

**S3: "Gerçek dünya koşullarına göre güncellersen çözülür mü?"**
Güncellendi (aşağıda) — model artık gerçek NT semantiğiyle çalışıyor. Tek başına kapıyı açmadı (kapı CRC-bazlı, bellek modeli değil) AMA kapı geçilirse alloc→yaz→protect döngüsü artık bölge muhasebesinde görünecek + her bölge hasatlanacak.

## 2) V369a — GERÇEK DÜNYA BELLEK MODELİ (Y39)

`scripts/v369_gercek_dunya.py` — KHarnessReal:
- **VirtualAlloc/Ex + Nt/ZwAllocateVirtualMemory** → gerçek `mem_map` + bölge kaydı (base/size/protect/state/type/alloc_insn)
- **VirtualProtect/Ex + Nt karşılıkları** → eski protect out-param'a yazılır, bölge güncellenir (sayfa RWX kalır: loader'ın RW→RX geçişinde yazması gerekir; protect API-düzeyinde raporlanır)
- **VirtualFree(MEM_RELEASE)** → içerik HASAT listesine + **gerçek unmap**; MEM_DECOMMIT → hasat + sıfırlama (silinen VM tablolarını kurtarma şansı)
- **VirtualQuery** → MEMORY_BASIC_INFORMATION bölge tablosundan; imaj bölümlerine gerçek PAGE_* değerleri (.text=RX, .rdata=R, .data=RW, .retard*=RWX) + MEM_IMAGE tipi
- Koşu sonu **TÜM bölgeler + freed bölgeler diske hasat** (VMProtectDumper'ın "harvest dynamically allocated regions" adımı)

**Kanıt (mobware baz koşu, kapı kapalıyken):** DllMain CRC-kapısı aşamasında VirtualAlloc HENÜZ çağrılmıyor (sadece LocalAlloc 0xB0) — VM tablo fazı kapının arkasında. Kullanıcı tezi doğrulandı: kapı geçilirse loader'ın alloc→yaz→protect döngüsü muhasebede görünecek.

## 3) V369b — DETERMİNİZM TUZAĞI VE ÇÖZÜMÜ (Y38)

Disk-snapshot'ı YENİ Unicorn instance'ına yüklemek koşuyu SAPTIRIYOR: GP yazmaçlar + EFLAGS taşinsa da **FPU/SSE/MMX/MXCSR/gizli-segment durumu taşınmıyor** → CRC döngüsü ~2300 talimat sonra 0x2f53 (null-TEB) gibi adreslere zıplatıyor (0x41d7, 0x2f8f çökmeleri).
**Çözüm:** restore YOK — her deneme **kesintisiz tam koşu** (122.87M talimat, 146 sn, determinizm %100, WTS her seferinde aynı insn# 122813241'de geliyor).

## 4) V369c — KAPI SAVAŞI: 14 DAL, KAPININ ANATOMİSİ (Y37)

Katalog koşusu: 119.9M → WTS penceresinde **61 benzersiz jcc** (V368'in sabit 34'lük penceresi dal kaçırıyordu). WTS ret=0x10b74d58, çağrı zinciri: 0x10b74d58 → 0x105c88f5 → 0x106e4214 → 0x10bf987a.

| Dal | ΔWTS | Sonuç | Yorum |
|---|---|---|---|
| 0x10b74d4c (jne) | 58 | WTS yine çağrıldı | mesaj-gösterme yolu içi |
| 0x10572d65 (je) | 64 | WTS erken çağrıldı (122813181) | mesaj-yolu içi, akış değişti |
| 0x105c417a (jne) | 304k | **WTS YOK → sessiz crash** (FETCH 0x0afb1f4c) | VM-içi CRC dalı — bozuk VM exit |
| 0x106a8848 (je) | 304k | **WTS YOK → sessiz crash** | aynı (çift kardeş dal) |
| 0x1073a1d6 (jb) | 322k | WTS normal | etkisiz |
| 0x10bc1426/0x105a855b | 379k | **WTS YOK → sessiz crash** ×2 | VM-içi CRC |
| 0x10b8b808/0x10b8b7ef | 404k | **WTS YOK → sessiz crash** ×2 | VM-içi CRC |
| 0x10be9676 (ja) | 410k | WTS erken (122805437) | **CRC döngü-sonu dalı** (iz'de görüldü: `cmp edi,edx; ja → VM exit`) |
| **0x1078bc56 (je)** | 418k | **WTS YOK + crash YOK + 28M talimat sorunsuz koştu!** | WTS'i atlatıyor → loader uzun iç hesap döngüsüne giriyor (bogus/tamper path?) |
| **0x1076501f (jne)** | 970k | **kernel32 stub'ına YAZMA denedi** (0x77e02b40, API hook izi!) → model kenar-durumu crash | loader API'lere inline patch kuruyor olabilir |
| 0x10572d65+0x10b74d4c çift | — | WTS yine çağrıldı | paralel kopya değil, seçimlenebilir yollar |

### VM EXIT PROTOKOLÜ İLK KEZ TAM GÖRÜNTÜLENDİ (0x105c417a iz koşusu):
```
10613cd9: push ebp          ← VM exit başlangıcı
10613cda: ret               ← handler zincirinden çık
1058d32d: mov esp, edi      ← sanal yığından GERÇEK yığına dönüş
1058d32f: rdtsc             ← anti-debug zaman damgası
1058d33x: pop edi/ebx/esi/ecx/eax/edx + popfd   ← VM girişinde saklananların geri yüklenmesi
10606c67: ret               ← çağırana dönüş (flip bozuk adres bıraktı: 0x0afb1f4c)
```
Bu, VM giriş protokolünün (Y35: 9 push + mov ebp,[esp+0x28]) TAM TERSİ — sanallaştırma döngüsünün iki ucu artık kanıtlı.

### WTS-SONRASI 61K TALİMATIN İÇERİĞİ (baz koşu):
FreeLibrary(wtsapi32) → temizlik → **DllMain FALSE (EAX=0)**. Deşifre fazı WTS'ten SONRA değil — **kapı doğru dal alırsa WTS'NİN YERİNE geçen kodda** (CRC-sonrası karşılaştırmanın doğru tarafı).

## 5) KAPININ ANATOMİSİ (bu turun ana bulgusu)

1. CRC döngüsü ~Δ410k'da bitiyor (0x10be9676 döngü-sonu ja'sı)
2. **Δ418k (0x1078bc56) = CRC-sonrası İLK kritik dal:** çevrilince WTS atlanıyor → loader 28M talimat iç hesapta (kapı açılıyor ama değerler tutarsız → bogus path)
3. **Δ970k (0x1076501f):** çevrilince loader kernel32 stub'ına yazıyor (API hook/prolog-patch fazına giriyor)
4. CRC VM-içi dalları (Δ304k-404k): bozulursa sessiz tamper-crash (kontrollü çöp zıplama)
5. Sonuç: **kapı tek bir jne değil — CRC değerinin TÜRETİLDİĞİ bir değer-zinciri** (muhtemelen CRC sonucu sonraki fazın anahtarı; V367p statik anahtar 0x48f25d8f / 0xc4cde59b)

## 6) KALAN NOKTA ATIŞ LİSTESİ (sıradaki tur)

1. **Kalan adaylar:** Δ970k ikinci dal (0x105dd7d8) + Δ~2M bölgesi (0x10bad3fe, 0x1072bd06, 0x106c34b5, 0x107765d8, 0x1056ed7f, 0x10be70a5, 0x10583f19...) + V368 CRC kenarları (0x106141d9, 0x10721d60) — ~40 dal × 146 sn
2. **0x1078bc56 yolunun izi:** 28M talimatlık iç döngü ne yapıyor? (CRC'nin 2. turu mu, bogus mu?) — iz koşusu ile sınıflandır
3. **CRC-değer-zinciri analizi:** CRC döngü çıkışında EAX izleme → değerin kullanıldığı yer (tablo anahtarı hipotezi) → bold97 yöntemiyle (mem-write hook + yazmaç-XOR-yakalama) kuyruk tablosu çözümü
4. **0x1076501f yolunun izi:** kernel32 yazma fazı — API hook kurulumu ise sahte modüllere yazma izni verip devamettir → loader'ın hook'ladığı API listesi = ek anti-debug cephesi
5. Singularity erken-FALSE kapısına aynı şablon

## 7) VARLIK MUVAZENESİ (güncel)

| Katman | Durum |
|---|---|
| PACK/LZMA | ✅ %100 (V365) |
| İmport iskeleti + loader API cephesi | ✅ (30+27 isim, KozDbg eşleşmeli) |
| Loader davranış haritası | ✅ tam (CRC bitiş noktası dahil netleşti) |
| VM protokolü (giriş+EXIT) | ✅ İKİ UÇ DA KANITLI |
| Gerçek-dünya bellek modeli | ✅ kuruldu (Y39); kapı sonrası hasat hazır |
| Kapı anatomisi | ✅ çıkarıldı (CRC-değer-zinciri, 4 bölge sınıflandırması) |
| **Kapıyı geçme** | ⏳ 14/55 dal tarandı; 2 yol keşfedildi (bogus-path, API-hook-path) |
| VM tabloları / IAT rebuild / OEP | ⏳ kapı sonrası (altyapı hazır) |

## 8) DOSYALAR

- `scripts/v369_gercek_dunya.py` — gerçek NT bellek modeli (KHarnessReal)
- `scripts/v369_snap.py` — disk snapshot (determinizm tuzağı belgeli)
- `scripts/v369_kapi.py` — faz0/faz1/faz2 (restore'lü — Y38 tuzağı nedeniyle v369b tercih edilir)
- `scripts/v369b_kapi.py` — kesintisiz koşu: katalog/flip/çift/iz modları
- `work/v369/` — faz0.json, katalog.json, 14 flip json'u, iz_5c417a.txt, hasat_faz0/
- `download/Yontemler.md` — Y32-Y40 eki
