# DURUM RAPORU V385 — ÜÇ KANAL TEK-KOŞUDA + YAZMA KANITI TAM KAPANIŞ + MOTOR 14 DÜZELTME

**Tarih:** 3 Aralık 2025 · **Sürüm:** V385 · **Önceki:** V384
**Hedef (kullanıcı önerisi):** (1) v378b kanalını tek-koşuya bağla (MEMPATCH/REGPATCH
modeli hazır), (2) yeni canlı koşu v378k ile yazma ring'ini büyüt ⟹ MBW/FL bölgesi
yazma birebirliği (1,492 sınıfının insn-düzeyine taşınması), (3) SING uzak-çift
taraması (maliyet ~5×10¹¹ — yalnız bulgu değeri, düşük).

---

## ÖZET TABLO (V384 → V385)

| Ölçüm | V384 | V385 |
|---|---|---|
| Tek-koşu kapsamı | v378a kanalı (EIP-düzeyi çöküş; fork kl kaydı hariç) | **a + b + c — ÜÇ KANAL, aynı kurulum IV'sinden** |
| kl birebir (tek-koşu) | 159,937/159,938 (fork kaydı beklenen-fark) | **a: 159,938/159,938 · b: 160,236/160,236 · c: 161,566/161,566 — FORK KAYDI DAHİL %100** |
| Çöküş/yazmaç durumu | son EIP + insn (EIP-düzeyi) | **TAM DURUM 9/9 (a-ring ve b-ring başlıklarıyla; EBP=EIP, 8 yazmaç)** |
| Kanal-sonu yazma kanıtı | 60,000/60,000 (ring içi; 1,492 = ring-dışı sınıf) | **176,272/176,272 — 0 FARK (v378k 200k koşu-sonu dökümüyle; MBW/FL/MAGIC_RET bölgesi 1,492/1,492)** |
| v378c post-handshake | V383-2 rollback'li (C(-105)'ten) | **TEK KOŞUDA: kurulum IV → MAGIC_RET #128,178,817 (d-keylog 1,909 kayıtla — tarihte ilk kez)** |
| Motor semantik düzeltmesi | 11 | **14 (+bsr #12; SHLD/SHRD bayrak modeli #13/#14 — QEMU kaynak-türetimli, 840/840 diferansiyel)** |
| SING çatlağı | ≥2-bayt (lokal iki-bit dışlandı; uzak-çift ~5×10¹¹ pahalı) | **anahtar İPTAL (düz CRC-32 çıktı) + uzak-çift CEBİRSEL MITM (10 sn): iki-bit final 0 hit; İKİ-BAYT TAM-DEĞER final 120 tekil aday sayıldı** |
| Yöntemler | 94 | **100 (Y142-Y147)** |

---

## GÖREV 1 — v378b KANALI TEK-KOŞUDA (VE İKİ KARDEŞİ): ÜÇ KANAL, TEK IV AİLESİ

### 1a. Kanal-seçici mekanizması çözüldü (Y142) — V384'ün yorumu düzeltildi
a/b okuma loglarının (insn,addr) kesişimi **199,618 ortak girdi ve TAM OLARAK BİR
fark**: #128,058,031 [0x2f7058] — a: 0x50bc3f64 (ölüm) / b,c: 0x10bc3f64 (devam).
Bu tek okuma `ret` dönüşüdür; kanal seçicinin kaynağı **kuyruk-delta hücresi
[0x10615f1e] bit 0**'dır (statik 0xfc):

```
hücre 0xfc → EDX=0x00614e3a → fork EBX=0x2660c008, EBP=0x105af12a+0x00614e3a=0x10bc3f64 (devam)
hücre 0xfd → EDX=0x40614e3a → fork EBX=0x6660c008, EBP=0x105af12a+0x40614e3a=0x50bc3f64 (ölüm)
```

(0x105af12a = [0x2f7058]'in fork-öncesi ortak değeri — a-logu #128,057,987'de
görülür; iki kol tam 0x40000000 bit farkı.) **V384'ün 'kol seçimi IV'e bağlı;
motorun junk-EBP'si v378a kolu' yorumu YANLIŞTI:** 1g'nin 0-fark yazma kanıtı
push ebp=[0x2f7058]**0x10bc3f64** (b/c-değeri!) yazdığını gösteriyordu — motorun
EBP'si zaten b/c kolundaydı; ölüm EIP'si **a-logunun ret-okuma tohumundan**
geliyordu. Kanal seçimi TOHUM KANALINDA, junk-EBP ise HÜCRE BİTİNDE. V381'in
'insn0 öncesi görünmez imaj yazması' teorisi de düzeltildi: hücreyi 0xfd yapan,
enjektörün MEMPATCH'ının ta kendisi (@#128,057,000, v378a.log satır 62).

### 1b. a-kanalı TAMAMLANDI: koşu-içi MEMPATCH + tam çöküş durumu (Y143)
Enjektörün MEMPATCH'ı ([0x10615f1e] 0xfc→0xfd @#128,057,000) motorda koşu içine
alındı (N. talimat ÇALIŞTIKTAN SONRA — REGPATCH kaydının post-`mov esi` ESI'sinden
türetilen zamanlama). Sonuç:
- **kl 159,938/159,938 %100 — fork kaydı kl[159938] DAHİL** (V384: 159,937; motor
  artık gerçek v378a'nın 0x6660c008 değerini ÜRETİYOR — hücre-bit cebri doğrulandı)
- Ölüm: EŞLENMEMİŞ 0x50bc3f64 @#128,058,031 (gerçek koşuyla aynı insn+adres) ve
  **TAM YAZMAÇ DURUMU 9/9** (a-ring başlığı: EAX=0xffe83ba0 EBX=0x6660c008
  ECX=0x89 EDX=0x2f70bc ESI=0x10615f1e EDI=0x2f7102 EBP=EIP=0x50bc3f64
  ESP=0x2f705c — V384'1g'de EBX b-değerindeydi; artık a-değerinde)
- **atohumsuz varyantı: fork ret-okuması TOHUMSUZ bırakıldı — ölüm
  MEKANİZMADAN kendiliğinden çıktı** (hücre→EDX→EBP→push/ret zinciri; motorun
  kendi EBP'si 0x50bc3f64'yü üretti, 60,000/60,000 yazma + 120,000/120,000 ring
  değişmedi). Kanal-seçici model nedensel olarak kanıtlandı.

### 1c. b-kanalı (V385 ana hedefi): REGPATCH tek-koşuda
REGPATCH @#128,066,700 (EBX^=0x8a231d78, 0xf3faa6e0→0x79d9bb98 — canlı logla
birebir; EIP 0x105824ee `mov esi` doğrulandı) koşu içine bağlandı; tohum fork'ta
b-loguna geçti (383 girdi):
- **kl 160,236/160,236 %100** (159,937 a-önyüzü + 299 b-arkayüzü; fork kaydı ve
  REGPATCH-anı kaydı dahil)
- **Yazma 60,000/60,000 — 0 fark** (b-logu; REGPATCH-sonrası hash2/el-sıkışma
  bölgesi yazmaları İLK KEZ insn-düzeyinde), okuma 383/383, **ring 120,000/120,000**
- EIPS 3×9/9 (#128,066,663 kontrat-öncesi EBX=0xf3faa6e0; #128,096,430;
  #128,096,451 EBX=0x79d9bb98 EDX=0x28381adf)
- Çöküş: `jmp ebp` → EŞLENMEMİŞ **0x042bb869 @#128,096,464** — gerçek v378b
  çöküşüyle aynı insn+adres + **kontrat 9/9** (EAX=0 EBX=0x8ab6b572
  ECX=0xf36f0eea EDX=0x28381adf ESI=0x10615b63 EDI=0x2f7104 EBP=EIP=0x042bb869
  ESP=0x2f705c)

### 1d. c-kanalı: V383-2'nin rollback'i TEK KOŞUDA birleşti (Y144)
Yamasız kanal, c-log tohum geçişiyle (2,025 girdi) kurulum IV'sinden kesintisiz:
- **kl 161,566/161,566 %100** — 159,937 a-önyüzü + **1,629 d-keylog arkayüzü:
  c-kanalının kl kayıtları TARİHTE İLK KEZ doğrulandı** (c-koşusunun keylog'u
  yok; d≡e c-replikası — v378k ile d-keylog 1,609/1,609 birebir, canlı determinizm)
- **LLA thunk'u GERÇEK değeriyle çözüldü**: c-log tohumu motorun LoadLibraryA
  hedefini harness-junk 0x6f6732'den **kernel32 thunk'u 0x77802e30'a** taşıdı
  (c-ring satırı #128,097,874 ile artık birebir; V383-2'de 'eşdeğer' kabul edilmişti)
- API 6/6 (GMFNW→GPWS→GWOI→LLA→**MBW #128,141,566**→FL), mesaj 126 karakter ✓,
  **MAGIC_RET #128,178,817 ✓ ULAŞILDI**, MBW-anı yazmaçları 9/9, yazma 60,000×2
  (c+d çift kanıt), ring 120,000/120,000

### 1e. Motor düzeltmeleri #12/#13/#14 (v378k farklarından kök-neden türetimi)
v378k'deki 6/176,272 yazma farkının tamamı `pushfd` EFLAGS değerleriydi (3×PF-bit
+ 1×OF-bit + 2 yayılım) — üç kök-neden bulundu ve düzeltildi:
- **#12 bsr formülü**: eski `bits-bit_length` hiçbir değerde doğruya eşit değil
  (2L=bits+1 tam sayı değil); doğru `bit_length-1`. Kanıt: c-kl kaydı #128,121,990
  `bsr bx,di` (DI=0x7218→14; motor eski 1 üretiyordu) + **v378k EIPS canlı
  girdisi: #128,121,990'da canlı EDI=0x2f7218** (beklenen değer birebir).
- **#13 SHLD/SHRD sayı=0'da bayraklar değişmez**: motor ZF/SF/PF/AF'yi eziyordu;
  kanıt shld edx,eax,cl @#124,304,115 (CL=0x20→g=0; 3 periyodik yazma farkı).
- **#14 QEMU kesin SHLD/SHRD bayrak modeli** (Y146): unicorn 2.1.4 kaynakından
  (translate.c gen_shiftd_rm_T1 + gen_shift_flags + cc_helper_template.h)
  türetildi — A:B:A kompozisyonu, cc_src=comp<>(g-1), cc_dst=comp<>g,
  cf/of/pf/zf/sf şablon formülleri. Deneysel: shrd cx,bp,6 → OF=bp4^bp5
  (1,500/1,500); motor↔Unicorn diferansiyeli **840/840** (mn×boyut×sayı×işlenen).
  V381'in 'SHRD OF=0 (ağırlıklı)' sabiti yanlıştı — undefined davranış çoğunlukla
  değil kaynakla modellenir.

---

## GÖREV 2 — v378k: KOŞU-SONU TAM YAZMA DÖKÜMÜ — 1,492 SINIFI İSN-DÜZEYİNDE KAPANDI

Harness'e (v373_diff.py) iki ek (var sayılan davranış değişmedi): (1) `V373_YAZRING`
(deque 100k→200k yapılandırılabilir), (2) **koşu-SONU tam yazma dökümü**
(`{TAG}_son_yazma.json`) — olay_yazma.json OLAY ANINDA (MBW @#128,141,565)
döküldüğünden kanal-sonu bölgesi orada yoktu.

v378k (üçüncü canlı c-koşusu, yamasız, 615 sn): MBW olayı #128,141,565, koşu sonu
#128,178,817 (MAGIC_RET), koşu-sonu dökümü 200,000 kayıt (son insn #128,178,791).

**Doğrulama (motor c-koşusu yazma izi, 176,272 kayıt ↔ v378k son_yazma):**
- **Genel pencere (#124,000,001-#128,178,791): 176,272/176,272 insn birebir — 0 FARK**
- **MBW/FL/MAGIC_RET bölgesi (#128,141,565+): 1,492/1,492 — 0 fark; motor 1,492
  yazma üretti (V384'ün ring-sınırı sayı tahminiyle TAMPAMENTE eşleşti)** —
  V383'ün '1,492 fark' gizeminin değeri V384'te, kapsamı V385'te kapandı
- keylog 1,909/1,909 (üçüncü canlı kopya) · EIP-ring 1,656/1,656 · API 6/6
- Ek kanıt: EIPS kancası 0x1073c3f4 (bsr) — canlı DI=0x7218 (düzeltme #12'nin girdisi)

**Sonuç: yazma üretimi, kanalın BAŞINDAN SONUNA (kurulum IV → MAGIC_RET) üç
bağımsız canlı koşuya (c, d, k) karşı insn-düzeyinde %100.**

---

## GÖREV 3 — SING: ANAHTAR İPTALİ + UZAK-ÇİFT CEBİRSEL MITM (Y147)

### 3a. 'Keyed-CRC' aslında DÜZ CRC-32
SBOX tablosu GF(2)-afin çıktı: **T[x] = 0x71847985 ⊕ std[x] ∀x** (T[0]=K; doğrusal
taban vektörleri standart CRC-32 tablosunun — 0xEDB88320 polinomu). Güncellemedeki
K tam T[0]'ı iptal ediyor: `s'=(s>>8)⊕T[(b⊕s)&0xFF]⊕K` ≡ `s'=(s>>8)⊕std[(b⊕s)&0xFF]`
— hesap **düz CRC-32** (init 0, xorout 0); model-final 0x1ab8c464 iki yoldan aynı.
V379'un 'keyed' modeli yapısal olarak doğruydu; anahtar gözlemdirde no-op.

### 3b. Uzak-çift taraması: 5×10¹¹ → 10 sn
CRC girdi-biti lineerliği ⟹ flip etkileri üst üste biner (60/60 rastgele çift
brute-doğrulaması; 3 örnek-isabet brute ile uçtan uca doğrulandı). MITM: her adım
k için A_k={P^d(std[1<<j]):d<k} içinde x⊕y=s_k⊕SENTINEL, d_x≠d_y.
- **İKİ-BİT uzak-çift FINAL koşulu (adım 4,017): 0 hit** — iki-bit çatlağı TAM
  dışlandı (V379 tek-bayt + V384 lokal + V385 uzak = tüm ≤2-bit sınıfı kapalı).
  Ara-durumlarda 159 şansıl isabet var (32-bit durum uzayında beklenen yoğunluk;
  anlamı: ara-durum sentinel'i karşılaştırma noktası değilse çatlak değil).
- **İKİ-BAYT TAM-DEĞER çift FINAL koşulu: 120 TEKİL çözüm** (C(4,017,2)×255² ≈
  5.25×10¹¹ brute → 2×10⁶ MITM arama, 1 sn): sentinel'i üreten 120 sayılı-
  konumlu iki-bayt yaması var (ör. bayt 3,999⊕0xd6 + bayt 3,907⊕0xf4). 'Derleyici
  farkı ≥2 bayt' hipotezi artık **sayılı aday kümesine** indi: gerçek fark
  (varsa) bu 120'den biri — anlamsal süzgeç (kod/sabit tutarlılığı) V386 işi.

---

## GERİYE-DÖNÜK DÜZELTMELER (V385)
1. **V384 'kol seçimi IV'e bağlı; motorun junk-EBP'si v378a kolu' YANLIŞ** —
   motorun EBP'si b/c kolundaydı (1g yazma-log kanıtı); ölüm EIP'si a-log tohumundan
   geliyordu. Kanal seçici: tohum kanalı + hücre biti (Y142).
2. **V384 'tek-koşu = v378a kanalı sonuna kadar' kısmi doğru** — EIP/insn eşleşmişti
   ama YAZMAÇ DURUMU eşleşmemişti (EBX 0x26 vs 0x66). V385: MEMPATCH'lı koşu tam
   durum 9/9 üretiyor.
3. **V381 'insn0 ÖNCESİ görünmez imaj yazması [0x10615f1e]=0xfd' YANLIŞ** — hücreyi
   0xfd yapan enjektör MEMPATCH'ıdır (@#128,057,000; v378a.log satır 62), insn0'ın
   çok sonrası.
4. **V381 'SHRD OF=0 (ağırlıklı)' YANLIŞ** — QEMU modeli: OF=MSB(cc_src)⊕MSB(cc_dst)
   (kompozisyon tabanlı; shrd cx,bp,6 → OF=bp4⊕bp5).
5. **V383-2'nin c-kanalı rollback'i GEREKSİZLEŞTİ** — aynı üretim tek-koşuda, daha
   fazlasıyla (kl arkayüzü + gerçek LLA thunk'u) mümkün.
6. **V384 'SING uzak-çift ~5×10¹¹ — maliyet/yarar düşük' DEĞİŞTİ** — anahtar iptali
   lineerlik getirdi; tarama 10 sn'ye indi ve TAMAMLANDI (iki-bit: 0; iki-bayt: 120 aday).

## SAYILAR
- Üç kanal tek-koşu (aynı kurulum IV: EDI0=0x106ea6d7, ESP0=0x2f7a64,
  EAX/ECX/EDX=0): **a 159,938 · b 160,236 · c 161,566 kl kaydı — tamamı %100**
- Yazma: **a 60,000 · b 60,000 · c 60,000+60,000 (çift) + v378k 176,272 — 0 fark**
- Ring EIP: **3×120,000/120,000** · EIPS: b 3×9/9, c 9/9 · çöküş durumları 9/9 (a,b)
- Koşu süreleri: ~60-62 sn/kanal (saf-python) · v378k canlı koşu 615 sn
- Motor düzeltmeleri: **14** (+#12 bsr, +#13 shld/shrd g=0, +#14 QEMU bayrak modeli)
- Diferansiyel doğrulama: SHLD/SHRD motor↔Unicorn **840/840**; SING üstüste-binme
  60/60 + isabet-doğrulama 3/3
- SING: iki-bit final **0 hit** (64.5M MITM arama, 10 sn); iki-bayt tam-değer
  final **120 tekil aday** (2M arama, 1 sn)
- Yöntemler: **100 (Y142-Y147)**

## RE DURUMU
- **Anlayış/RE-intelligence: ~%99.9** — kanal-kol mimarisi mekanizma-düzeyinde
  (hücre-bit cebri + seçici okuma + enjektör eylem zamanlaması); üç kanal tek-IV
  ailesinden tam-state üretimi; SING sağlaması düz CRC-32 olarak karakterize.
- **Tam yeniden-inşa: ~%99.7** — MOB: kurulum→MAGIC_RET talimat-düzeyi (kl+ yazma
  + okuma + EIP + yazmaç durumu; üç canlı koşuya karşı). Kalanlar: (1) SING 120
  adayın anlamsal süzgeci (farklı-yapı hipotezinin kapanışı), (2) koşu-sonu OKUMA
  dökümü (yazmanın okuma-tamamı — v378k'ye okuma-sonu kancası eklenebilir),
  (3) host/enjektör-dışı bağlam (yapısal — bu kopyada veri yok).
- Bu kopyada birebir çalışma: MOB verdict tek-yazmaç yamasıyla geçiyor; motor
  artık ÜÇ KANALI da ÇÖKÜŞ DAHİL tam durumla üretiyor (a: MEMPATCH'li, b:
  REGPATCH'li, c: yamasız — hepsi tek-koşu, hiçbiri rollback değil).

## V386 ÖNERİSİ
1. **SING 120 adayın süzgeci**: her adayı uygula → bölgeyi yeniden doğrula +
   çevredeki baytların kod/sabit tutarlılığına bak (ör. ASCII farkları, sürüm
   sabitleri) — farklı-yapı hipotezi kapanır ya da gerçek yama bulunur.
2. **v378l (okuma-sonu dökümü)**: stack_rd deque'ine de koşu-sonu dökümü —
   yazmanın okuma-tamamı (şu an ring 200k #128,096,430'da bitiyor).
3. **Kalan küçük sınıflar**: rep-string OKUMA sayaç hizalaması (okuma logunda
   rep davranışı) ve API-emülasyon içi okumaların (1436 miss) kancasız-ortam
   modeli — ikisi de akış-etkisiz ama hesapta görünüyor.

## DOSYALAR
- scripts/v385_1_abc_tekkosu.py — üç-kanal tek-koşu motoru (a/atohumsuz/b/c)
- scripts/v385_2_sing_uzakcift.py · v385_2b_sing_tamdegercift.py — SING cebirsel MITM
- scripts/v385_3_v378k_dogrula.py — v378k ↔ motor yazma/kl/EIPS/API doğrulaması
- scripts/v385_4_bayrak_ayikla.py — pushfd farklarının üretici-izolasyonu
- scripts/v378_kosu_k.sh — v378k canlı koşusu (V373_YAZRING=200k + koşu-sonu dökümü)
- scripts/v373_diff.py — V385 harness yaması (env-deque + koşu-sonu yazma dökümü)
- scripts/v380_motor.py — düzeltmeler #12/#13/#14 (bsr, SHLD/SHRD QEMU modeli)
- work/v380/v385_1_{a,atohumsuz,b,c}.json · v385_1_c_yazma_tam.json (176,272 kayıt)
- work/v380/v385_3_v378k_dogrula.json · work/v379/v385_sing_uzakcift.json ·
  v385_sing_tamdegercift.json
- work/v378/v378k_* (son_yazma 200k, keylog, eips, api, rdtsc)
- download/Yontemler.md — Y142-Y147 (100 yöntem) · download/v385_kritik_bulgular.json
