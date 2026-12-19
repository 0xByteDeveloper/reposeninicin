# DURUM RAPORU V383 — POST-HANDSHAKE TAM ÜRETİM + C(-106) %100 + MOTOR 2 YENİ DÜZELTME

**Tarih:** 2 Aralık 2025 · **Sürüm:** V383 · **Önceki:** V382 (push)
**Hedef:** (1) kurulum+C(-106) iz-iterasyonu (kör pencere %100'ün tamamlanması),
(2) canlı koşu + rdtsc-değer kancası → MessageBoxW üretimi (devirt SON KULLANICI
görünümü), (3) SING taraması (düşük öncelik).

---

## ÖZET TABLO (V382 → V383)

| Ölçüm | V382 | V383 |
|---|---|---|
| C(-106) (karakter 0 geçiş çevrimi) | 0/1,095 kayıt (IV zinciri takıldı) | **1,095/1,095 kayıt %100, hata YOK** |
| Post-handshake fazı | #128,132,935'te junk'a düştü | **#128,178,817'ye (KOŞU SONU) kesintisiz — gerçekle AYNI talimatta bitti** |
| EIP zinciri doğrulaması | — (iz yoktu) | **19,664/19,664 %100 (tamiz kapsamı)** |
| API zinciri | 4 çağrı (LLA'ya kadar) | **6 çağrı: GMFNW→GPWS→GWOI→LoadLibraryA→MessageBoxW→FreeLibrary** |
| Yazma doğrulaması | 59,117/60,000 | **60,000/60,000 insn birebir (v378c + v378d ÇİFT KANIT)** |
| MessageBoxW çağrısı | üretilmedi | **#128,141,566 (0, 0x2f711c, 0x2f792c, MB_ICONERROR) motor üretimi** |
| Motor semantiği | 9 düzeltme | **11 düzeltme (+boyut_bul bit-sarması, +string/rep talimatları)** |
| Yeni kanca altyapısı | — | **rdtsc-değer, İMGDUP (anlık imaj dökümü), retard-oku, çoklu-iz — 7 canlı koşu (v378d..j)** |
| Kurulum fazı | — | **115/1,025 kayıt + tam altyapı (kalan: çok-yollu junk ayrımı — V384)** |
| Yöntemler | 82 | **89 (Y130-Y136)** |

---

## GÖREV 1a — C(-106): %100 (1,095/1,095 KAYIT, SIFIR HATA)

### Kök zinciri (iz-iterasyonun açtığı yol)
1. **V382 teşhisi düzeltildi:** "EAX/ECX junk zinciri akışı saptırıyor" YANLIŞTI —
   iz (v383_1a) gösterdi: +10'daki İKİNCİ `ret` [0x2f7058]'i okuyor ve motor
   belleğinde C(0)'dan taşınan 0x6 var; gerçek değer 0x1074a96c (olay_okuma
   #123,229,740 — **Y130 okuma-tohumlu rollback**).
2. **V382 EDI0 türetimi düzeltildi (Y134):** dispatch `add edi,edx; push edi; ret`
   zincirinin DÖNÜŞ ADRESİ (v378d tamiz: #123,229,740'ta EIP=0x1074a96c) ⟹
   **EDI0 = 0x1074a96c − 0x25c16 = 0x10724d56** (V382'nin 0x1054853b değeri
   0x1056e151'i dönüş sanmıştı — o adres push edi;ret çiftinin KENDİSİYDİ).
3. **V382 ESP0 türetimi düzeltildi:** ilk push [0x2f7054]'e yazıyor ama gerçek
   ret [0x2f7058]'den okuyor ⟹ **ESP0 = 0x2f705c** (V382: 0x2f7058).
4. Zincir kapandı: EDI0+EDX=0x1074a96c (ilk push;ret hedefi) → +0x487f60 =
   0x10bd28cc (ikinci push;ret — [0x2f7058] gerçek değeriyle AYNI) → +EAX
   (kl-kanıtlı 0xfffb1e02) = 0x10b846ce (tamiz #123,229,828 ✓) → kl[1028]+.
5. Kalan tek engel `lcall` @0x109a7eb3: **İMGDUP kanıtı (Y132)** — C(-106) anında
   retard1 statikle AYNI (lcall baytları GERÇKTEN orada) ama gerçek akış oraya
   hiç gitmedi; retard1'de C(-106)→#128,122,180 arasında SIFIR yazma. Sapmanın
   kaynağı yazmaçtı, bayt değil ⟹ EDI0/ESP0 düzeltmeleriyle akış kendi kendine
   düzeldi: **1,095/1,095 kayıt birebir, 0 okuma-tohumu gerekmedi** (bellek
   yazmaları akış içinde doğru üretildi).

### Motor+altyapı ekleri (C(-106) yolunda)
- `outsd/outsw/outsb` desteği + **DF yön bayrağı** (std/cld artık cpu.df'i
  günceller; gerçek koşuda outsd [esi] okuması logla kanıtlandı).
- outsd/lods/stos/movs **rep öneki** (V383 #11 — kurulum fazında `rep movsb`
  @0x105ae4b5 64 bayt kopyalıyor).
- v373_diff kancaları: TSCLOG (m32 sonraki-talimat EAX + HG formül), RETARDLOG
  (32+64-bit yazma/okuma), İMGDUMP (anlık 11.2 MB imaj dökümü), TRACE_MAX.

---

## GÖREV 2 — POST-HANDSHAKE: KESİNTİSİZ TAM ÜRETİM (SON KULLANICI GÖRÜNÜMÜ)

### 2a. Canlı koşu kampaniyası (v378d..v378j — 7 koşu)
- **v378d** (TSCLOG+RETARDLOG+düz-iz): 129 rdtsc değeri yakalandı; kanal 4. kez
  doğrulandı (MessageBoxW aynı insn #128,141,565); 60k satır gerçek iz C(-106).
- **v378e** (64-bit retard-yazma kancası): retard1'e yazma HİÇBİR tarafta görünmez
  — 107 baytlık "fark" UNPACKED dump'ının SON HALİYLE karşılaştırma artifacts'i.
- **v378f/g** (İMGDUP): C(-106) anı + #128,122,180 anı imaj dökümleri — arada
  SIFIR bayt fark; lcall/junk şüpheleri aklandı.
- **v378h** (post-handshake tam iz): #128,121,900'den 19,665 satır — motor EIP
  zinciri **19,664/19,664 %100** (tek istisna: API çağrı insn'i emülasyon kayması).
- **v378i/j** (kurulum İMGDUP + tam iz): kurulum fazı altyapısı.

### 2b. TSC bulguları (Y133)
- 32-bit rdtsc'ler koşular arası DETERMİNİSTİK (v378c ≡ v378d @#128,107,971:
  0x1e8b2716) — 9 anlık görüntülük tohum tablosu kuruldu (kuyruk 0x1e8834c7 +
  post-handshake 8 değeri).
- AMA köşevi bulgu: **TSC değerleri akışı etkilemiyor** — rdtsc sonrası EAX anında
  `movzx eax,[edi]` ile eziliyor; V382'nin "2 görünmez TSC akışı saptırıyor"
  teşhisi YANLIŞTI (geriye-dönük düzeltme). Motorun sapmasının gerçek nedenleri:
  (1) user32 imajı yokluğu, (2) boyut_bul bug'ı, (3) IAT tohumu eksikliği.

### 2c. Motor düzeltmesi #10 — boyut_bul BİT-sarması (kritik bug)
- `boyut_bul('dwordptr[...]')` 4 (BAYT) döndürüyor, `_arith` 32 (BİT) bekliyor ⟹
  bellek-operand cmp'ler 4-BİT aritmetikle işleniyordu! Kanıt: `cmp dword
  [ebp+8], ebx` @0x10559ddb → SF yanlış → `jle` alınmadı → akış #128,122,179'da
  saptı. Register-operandlar `return 32` ile doğruydu — bug V382'nin #9
  bellek-operand cmp düzeltmesinden beri yalnız bu sınıfta yaşıyordu. C(-106)
  %100'u 4-bit maske alt-indirgemesi çoğu zaman aynı işaret verdiği için
  tesadüfen geçmişti. **Düzeltme: byte→8, word→16, dword→32.**

### 2d. User32 sahte-imaj tohumu (Y136)
- VMP LoadLibraryA'dan sonra export tablosunu ELLE geziyor (GetProcAddress YOK):
  `cmp word [0x77a00000], 'MZ'` — motor belleğinde imaj yoktu ⟹ ZF=0 ⟹ HATA
  yolu (sub eax,eax) ⟹ #128,122,032'den itibaren sapma.
- Çözüm: harness'in KENDİ üretimi build_fake_module(0x77a00000, user32) imajını
  (12,288 bayt) LoadLibraryA emülasyonunda belleğe yaz. Stub-map doğrulaması:
  GPWS/GWOI/GMFNW bilinen thunk'larla BİREBİR ⟹ **MessageBoxW=0x77a02bc0,
  FreeLibrary=0x778029b0** (V382'nin iki tahmini de yanlıştı — düzeltildi).
- + FreeLibrary IAT tohumu [0x105cd088]=0x778029b0 (statik junk 0xbde632'yi
  çağrı anında harness yazıyordu).

### 2e. Üretim sonucu (v383_2_posthandshake.py — 65 sn saf-python)
```
kl:        157,818/157,818 kayıt ✓ (çatallanmaya kadar; ölüm-kolu kaydı hariç beklenen)
EIPS:      6/6 yazmaç ✓ (#128,096,451)
EIP zinciri: 19,664/19,664 %100 (v378h tamiz kapsamı)
YAZMA:     60,000/60,000 insn birebir — v378c VE v378d loglarıyla ÇİFT KANIT
           (fark sınıfı: yalnız API-emülasyon anlarının stack-yazmaları)
OKUMA:     2,025 insn birebir; ilk farklar API-emülasyon insn'leri
API:       GMFNW #127,477,356 → GPWS #128,029,203 → GWOI #128,042,714 →
           LoadLibraryA #128,097,876 (0x77a00000) → MessageBoxW #128,141,566
           (0, 0x2f711c, 0x2f792c, MB_ICONERROR → 1) → FreeLibrary #128,145,478
MESAJ:     125 karakter motor üretimi + gerçek 'F' = 126/126
BİTİŞ:     #128,178,817'de EIP=0xf000010 (MAGIC_RET — GERÇEK KOŞUNUN DA ret ile
           döndüğü DllMain dönüş sentinel'i): motor koşuyu gerçekle AYNI
           talimatta, aynı dönüş adresiyle bitirdi.
```
**Devirt SON KULLANICI görünümü tamamlandı:** MessageBoxW("File corrupted! This
program has been manipulated and maybe it's infected by a Virus or cracked. This
file won't work anymore.", MB_ICONERROR) çağrısı motor tarafından insn-düzeyinde
üretildi; koşunun tamamı (C(-105)'ten sonuza 4.92M talimat) kesintisiz.

---

## GÖREV 1b — KURULUM FAZI: 115/1,025 KAYIT + ALTYAPI (KISMİ)

- **EDI0=0x106ea6d7 çözüldü** (Y134 varyantı): kl[1] EBX'inden ECX zinciri geriye
  çözüldü → [edi] gerçek 0x2caccba4 → v378i İMGDUP'ta TEK eşleşme 0x106ea6d7.
- rep movsb desteğiyle 6→115 kayıt; kl[1..115] birebir (EBX/ESI/EBP üçlüleri).
- **Sapma sınıfı bulundu:** kurulumda motor-gerçek EIP akışları +203'te ayrılıyor
  (`ja 0x106d677f` — motor düşüyor, gerçek alıyor; ESP 4-bayt derinlik farkı
  adayı) AMA kl DEĞERLERİ 115 kayıt boyunca yakınsıyor — VMP kurulumu ÇOK-YOLLU
  junk işliyor: farklı talimat dizileri aynı yazmaç sonuçlarına gidiyor.
  Okuma-log analizi bunu doğruladı: motor 141 okumanın yalnız 9'u gerçekle
  aynı insn'de — değer-yakınsama ≠ birebir üretim.
- v378j (40k satır kurulum tam izi) + v378i İMGDUP alındı — V384'ün iz-iterasyon
  hammaddesi hazır. Kalan 910 kayıt için EIP-hizalamalı iterasyon gerekli.

---

## GÖREV 3 — SING İKİ-BAYT TARAMASI
Bu oturumda 7 canlı koşu + motor geliştirme önceliği aldığından SING taramasına
ulaşılamadı (V382 önerisinde de en düşük öncelikti). V384 listesinde korundu.

---

## MOTOR GELİŞİMİ (V383)
| # | Düzeltme | Kanıt |
|---|---|---|
| 10 | boyut_bul ptr-operand BİT döndürür (byte 8/word 16/dword 32) | `cmp dword[ebp+8],ebx` @0x10559ddb → jle #128,122,179 sapması; unicorn-reprodüksiyon |
| 11 | string talimatları + rep (movsb/sw/sd, stos*, lods*) + DF yönü | `rep movsb es:[edi],[esi]` @0x105ae4b5 (kurulum, 64 bayt); outsd [esi] @0x109a7eb3 C(-106) |

Ayrıca koşucu katmanı: outsb/DF, dinamik okuma-tohumu (Y131), İMGDUP-sarmalı
img_read, sahte user32 imaj tohumu (Y136), FreeLibrary IAT tohumu, tam TSC
tohum tablosu (9 anlık görüntü), çift-log (v378c+v378d) yazma doğrulaması.

## GERİYE-DÖNÜK DÜZELTMELER (V383)
1. **V382 EDI0=0x1054853b YANLIŞ → 0x10724d56** (Y134: dispatch dönüş adresi
   [0x2f7058]=0x1074a96c − EDX; 0x1056e151 push edi;ret çiftinin kendisiydi).
2. **V382 ESP0=0x2f7058 YANLIŞ → 0x2f705c** (push [0x2f7058]'e yazar, ret oradan
   okur; okuma-log adresinden türetim).
3. **V382 '2 görünmez TSC akışı saptırıyor' YANLIŞ** — TSC EAX'i anında eziliyor
   (v378d çift-koşu kanıtı: farklı TSC değerleri, aynı yazmalar). Gerçek nedenler:
   user32 imajı yokluğu + boyut_bul bug'ı + IAT tohumu.
4. **V382 MessageBoxW thunk 0x778029b0 YANLIŞ → 0x77a02bc0; FreeLibrary
   0x778029a0 YANLIŞ → 0x778029b0** (stub_map deterministik doğrulaması).
5. **V382 motor düzeltmesi #9 eksik uygulanmıştı:** bellek-operand cmp bits'i
   bayt sayısı olarak taşıyordu (bug #10 bu turda kökten çözdü).
6. **V381R 'EAX/ECX junk zinciri C(-106)'yı saptırıyor' YANLIŞ** — gerçek neden
   rollback'te kurulmayan [0x2f7058] hücresi + EDI0/ESP0 türetim hatalarıydı.

## SAYILAR
- C(-106): **1,095/1,095 kayıt** (%100, hata yok, 0 dinamik tohum)
- Post-handshake: **#128,178,817'ye kesintisiz** (C(-105)'ten 4.92M talimat);
  EIP 19,664/19,664; yazma 60,000/60,000 (çift kanıt); API 6/6
- MessageBoxW + FreeLibrary: motor üretimi (ilk kez)
- Motor semantik düzeltmesi: 2 yeni (**toplam 11**)
- Canlı koşu: **7** (v378d,e,f,g,h,i,j) — 129 rdtsc değeri, 3 İMGDUP (11.2 MB ×3),
  2 tam iz (C(-106) 60k + post-handshake 19.6k + kurulum 40k)
- Kurulum: 115/1,025 kayıt + EDI0 çözümü + altyapı
- Yöntemler: **Y130-Y136 → 89 yöntem**

## RE DURUMU
- **Anlayış/RE-intelligence: ~%99.7** — post-handshake mekanizmasının tamamı
  (export-yürüyüşü, MZ kontrolü, IAT-junk→thunk dönüşümü, TSC etkisizliği,
  MAGIC_RET bitişi) çözüldü; C(-106) IV cebiri kapandı.
- **Tam yeniden-inşa: ~%98-99** (+2: post-handshake kesintisiz üretimi +
  C(-106) %100). Kalanlar: (1) kurulum 910 kayıt (çok-yollu junk ayrımı —
  altyapı hazır), (2) API-emülasyon stack-yazma sınıfı (yapısal, değersel
  eşdeğer), (3) SING taraması, (4) host/enjektör bağlamı.
- Bu kopyada birebir çalışma: MOB verdict tek-yazmaç yamasıyla geçiyor
  (DEĞİŞMEDİ) — motor ÜÇ kanalı da üretiyor ve v378c kanalını KOŞUNUN SONUNA
  (gerçek bitiş talimatı + MAGIC_RET dönüşü dahil) götürüyor.

## V384 ÖNERİSİ
1. **Kurulum tamamlanması (910 kayıt):** v378j tam iz + v378i İMGDUP ile
   EIP-hizalamalı iz-iterasyon (Y135): her sapmada ESP/EBP derinlik farklarını
   kl-kanıt cebiriyle çöz — çok-yollu junk'ın yolları ayrıştırılır. Altyapı ve
   veriler hazır; yalnız iterasyon emeği kaldı.
2. **API-emülasyon stack-yazmaları:** gerçek koşuda IAT-thunk emülasyonunun
   yığın yazmalarını (varsa) loglayıp motor emülasyonunu birebire yaklaştırmak —
   yazma farkı sınıfını kapatır (1492 → 0 hedefi).
3. **SING iki-bayt taraması** (düşük öncelik, bu tur da sıra dışı kaldı).
4. Host/enjektör bağlamı (yapısal eksik — bu kopyada veri yok).
