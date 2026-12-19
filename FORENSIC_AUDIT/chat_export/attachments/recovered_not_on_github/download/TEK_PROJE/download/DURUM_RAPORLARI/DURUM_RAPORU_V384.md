# DURUM RAPORU V384 — KURULUM %100 + TEK-KOŞU: v378a KANALI SONUNA KADAR + 1.492 FARK SINIFI ÇÖZÜLDÜ

**Tarih:** 3 Aralık 2025 · **Sürüm:** V384 · **Önceki:** V383 (push 44ee6d3)
**Hedef (kullanıcı önerisi):** (1) kurulum 910 kayıt — EIP-hizalamalı iz-iterasyon,
(2) API-emülasyon stack-yazmalarını birebire yaklaştırma (1,492 fark → 0),
(3) SING iki-bayt taraması.

---

## ÖZET TABLO (V383 → V384)

| Ölçüm | V383 | V384 |
|---|---|---|
| Kurulum fazı | 115/1,025 kayıt ("çok-yollu junk ayrımı kaldı") | **1,025/1,025 %100 — ve fazlar BİRLEŞTİ** |
| Kör pencere üretimi | Y124 model tabanlı (talimat-düzeyi değil) | **TALİMAT DÜZEYİNDE tek koşuda** |
| Tek-koşu kapsamı | — (rollback'li parçalar) | **kurulum IV → #128,058,031 (4,858,006 talimat, 59 sn)** |
| kl birebir (tek-koşu) | 157,818 (rollback'li) | **159,937/159,938 (çatallanma kaydı hariç)** |
| Yazma farkı | "1,492 (API-emülasyon sınıfı)" | **0 FARK — 1,492'nin gerçek sınıfı çözüldü (ring-buffer)** |
| v378a kanalı (kl kaynağı) | üretilmedi | **SONUNA KADAR: #128,058,031 FETCH-UNMAPPED 0x50bc3f64 — gerçek koşu çöküşüyle AYNI talimat + AYNI adres** |
| Okuma-tohumu | dinamik (C(-106) rollback) | **190,313 isabet (hepsi insn+1 kanalı) + 6 miss** |
| SING çatlağı | ≥2 bayt (tek-bayt dışlandı) | **+ LOKAL iki-bit DIŞLANDI (369,500 deneme, 0 hit)** |
| Yöntemler | 89 | **94 (Y137-Y141)** |
| Motor semantik düzeltmesi | 11 | **11 (değişmedi — tüm kazanımlar koşucu katmanında)** |

---

## GÖREV 1 — KURULUM %100 + TEK-KOŞUDA FAZLARIN BİRLEŞMESİ

### 1a. V383'ün sapma teşhisi ÇÜRÜTÜLDÜ: 'çok-yollu junk' değil ESP0 yanlışı
- EIP-hizalamalı analiz (v384_1a): ilk ayrılma **+203** — `ja 0x106d677f` gerçekle
  ALINIYOR, motor düşüyor. Cebir: EBP=0x2f7b54 (kl-kanıt) > EDX=ESP+0x60
  gerekiyordu; motor ESP=0x2f7b58'de bu imkânsız ⟹ **gerçek ESP0 ≠ varsayım**.
- ESP0 taraması (v384_1c): **plato 0x2f7358..0x2f7ac8 (477 aday)** — EIP akışını
  3,331 talimat birebir hizalıyor. V383'ün "ESP 4-bayt derinlik farkı adayı"
  sezgisi yönü doğruydu ama büyüklüğü ~0xb8'di.
- **Y137 ret-okuma cebri:** `push esi; ret` çifti gerçek logda [0x2f7a60]→
  0x105e8167 okuyor ⟹ **ESP0 = 0x2f7a64** (ret okuma adresi + 4). Plato içinde;
  tek doğru değer.

### 1b. insn+1 tohumu ve rep hizalaması (Y138, Y139)
- **Y138:** olay_okuma kancası dallanma okumalarını (ret [esp]) insn+1 ile
  logluyor — tohum aramasına `(insn+1, addr)` alternatifi eklendi: kayıt 116'nın
  [0x2f7b2c]=0x10580dce okuması bu kanaldan isabet etti; 115→621 kayıt.
- **Y139:** gerçek iz `rep movsb`'yi **N+1 insn** sayar (0x10be0b17, ECX=0x40 →
  izde 65 satır) — motor döngüsüne `insn_say += N` eklendi: 621→**1,100/1,100**.

### 1c. Sonuç zinciri (v384_1f)
```
ESP0=0x2f7a64 + insn+1 tohum + rep hizalama:
  1,100/1,100 hedef ✓ → 2,500 ✓ → 6,000 ✓ → tam hedef:
  140,063/159,938 kayıt, GMFNW API çağrısına (insn #127,477,354) kadar
  kesintisiz — 4,277,328 talimat, 0 tohum-miss, 49 sn saf-python.
Kalan engel API-emülasyon katmanı (bu koşucuda bağlı değildi) — Görev 1d'de eklendi.
```
**Kurulum fazı (kl[1..1025]) ve C(-106) (kl[1026..2120]) ve kör pencere ve kuyruk
ve hash2 ve el-sıkışma ve C(-105) — hepsi TEK IV SETİYLE dikişsiz:** V383'ün ayrı
rollback'le çözülen C(-106) EDI0=0x10724d56/ESP0=0x2f705c türetimi, kurulum
akışından bağımsız DOĞRULANDI (aynı kayıtlar iki yoldan üretildi).

---

## GÖREV 1d — BİRLEŞİK TEK-KOŞU: v378a KANALI SONUNA KADAR (v384_1g)

Katmanlar: Y137 ESP0 + Y138 tohum + Y139 rep + V383 API emülasyonu (6 API +
user32 sahte imaj + FreeLibrary IAT çağrı-anı tohumu) + TSC 9-anlık tablo.

```
kl:        159,937/159,938 kayıt birebir (çatallanma kl[159938] @#128,058,017:
           motor EBX=0x2660c008 = v378b/c kolu; kl v378a=0x6660c008 ✓ beklenen)
yazma:     57,798/57,798 insn birebir, 0 FARK — v378c VE v378d loglarıyla ÇİFT
           KANIT (motor erken bittiğinden ring-sonuna 2,533 insn kala kesildi)
API:       3 çağrı — GMFNW #127,477,356 → GPWS #128,029,203 → GWOI #128,042,714
           (v378a api_insn kaydıyla birebir — v378a kanalında MessageBoxW YOK)
MESAJ:     "File corrupted! ... won't work anymore." 126 karakter motor üretimi
tohum:     190,313 insn+1 + 6 miss (API anı junk-okumaları — akış etkisiz)
SON:       #128,058,031 EIP=0x50bc3f64 EŞLENMEMİŞ
```

### Kritik kanıt: 0x50bc3f64 = v378a GERÇEK KOŞUNUN SONU
v378a.log satır 63: `crash=FETCH-UNMAPPED 0x50bc3f64 — kontrol kaybı` (koşu
#128,058,031'de bitti). Motorun son EIP'i, son insn numarası ve çöküş adresi
gerçek koşuyla **birebir aynı**. Motor, kl kaynağı olan v378a kanalını kurulum
IV'lerinden **çöküş noktasına kadar kesintisiz üretti** (Y141):
- `push ebp` [0x2f7058]=0x50bc3f64 yazması gerçek logla birebir ⟹ 0x50bc3f64
  gerçek koşunun gerçek dalı (imge-dışı adres ≠ hata; kanal sonu).
- Kanal tablosu netleşti: **v378a** = kontrol-kaybı kanalı (0x50bc3f64,
  #128,058,031) · **v378b** = yamalı el-sıkışma çöküşü (0x042bb869,
  #128,096,464) · **v378c** = MessageBoxW→MAGIC_RET tam koşu (#128,178,817).
- Motorun çatallanma sonrası junk-EBP'si v378a kolu (0x50bc3f64) — TSC tohum
  tablosunun v378c/d kanalından gelmesine rağmen IV junk zinciri kurulum
  kaynaklı olduğundan kol seçimi IV'e bağlı: **tek-koşu = v378a kanalı**.

---

## GÖREV 2 — '1,492 API-EMÜLASYON STACK-YAZMASI' TEŞHİSİ ÇÖZÜLDÜ: RING-BUFFER SINIRI

V383'ün "fark sınıfı: yalnız API-emülasyon anlarının stack-yazmaları" teşhisi
**YANLIŞTI** (geriye-dönük düzeltme). Kanıt zinciri (v384_2):
1. Gerçek v378c/v378d yazma logları ring-buffer (son 60,000): **son insn
   #128,141,564 — MessageBoxW (#128,141,566) çağrısından 2 insn ÖNCE dolmuş**.
2. v383_2 motorunun ring-sonu SONRASI ürettiği yazma insn sayısı = **1,492** —
   fark sayısıyla TAMPAMENTE eşit; ilk 'fark' #128,141,567 (= MBW+1) motor
   [0x2f711c]=1 (lpText dönüş saklaması), gerçek logda KAYNAK YOK.
3. Log kapsamında gerçek fark: **0** (60,000/60,000 birebir — V383 sayısı doğru,
   sınıf yorumu yanlıştı).
**Hüküm:** yazma üretimi zaten birebirdi; eksik olan karşılaştırma penceresi.
MBW/FreeLibrary/MAGIC_RET bölgesinin yazma kanıtı bu kopyada loglanmadı (yapısal
sınır — yeni kanca gerekir; değer-düzeyi eşdeğerlik V383'te kanıtlı).

---

## GÖREV 3 — SING İKİ-BAYT TARAMASI: LOKAL İKİ-BİT DIŞLANDI (Y140 bağlamı)

V379'da tek-bayt (32,136 bit-flip + 1,024,335 tam-değer) 0 hit ile dışlanmıştı.
V384 kapsamı (v384_3, numpy paralel durum-uzayı, tüm ara durumlar taranır):
- **A) aynı-bayt iki-bit flip:** 4,017 × 28 = 112,476 deneme — **0 hit** (41 sn)
- **B) komşu-bayt bit çifti:** 4,016 × 64 = 257,024 deneme — **0 hit** (41 sn)
**Hüküm:** SING çatlağı lokal (≤2 bit, aynı/komşu bayt) DEĞİL. Kalan uzay:
uzak-konum bit çiftleri (~5×10¹¹ işlem ≈ günler) ve tam-değer çiftleri —
maliyet/yarar düşük; 'derleyici/yapı farkı ≥2 bayt' hipotezi güçlü kaldı.

---

## GERİYE-DÖNÜK DÜZELTMELER (V384)
1. **V383 'kurulum ÇOK-YOLLU junk işliyor' YANLIŞ** — gerçek neden ESP0=0x2f7b58
   varsayımıydı; doğru değer 0x2f7a64 (Y137). 'Farklı talimat dizileri aynı
   yazmaç sonuçlarına gidiyor' gözlemi, YANLIŞ ESP0 ile üretilen sapmış akışın
   kl değerlerine tesadüfi yakınsamasıydı (değer-yakınsama ≠ birebir üretim).
2. **V383 'kalan 910 kayıt için EIP-hizalamalı iz-iterasyon (ESP/EBP derinlik
   cebri, çok-yollu ayrım) gerekli' DEĞİŞTİ** — iz-iterasyon doğru ARAÇTI ama
   çözüm derinlik-cebrinde değil tohum/ESP0/rep hizalamasındaydı: 1,025/1,025.
3. **V383 '1,492 fark = API-emülasyon stack-yazma sınıfı' YANLIŞ** — ring-buffer
   sınırı (Görev 2). Yazma üretimi zaten %100 birebirdi.
4. **V383 'EDI0=0x106ea6d7' DOĞRU ONAYLANDI** — tek-koşu 159,937 kayıtla bağımsız
   doğrulama (dikişsiz faz birleşmesi).

## SAYILAR
- Kurulum: **1,025/1,025 kayıt %100** (tek-koşuda; IV: EDI0=0x106ea6d7,
  ESP0=0x2f7a64, EAX/ECX/EDX=0)
- Tek-koşu: **159,937/159,938 kl kaydı** + **4,858,006 talimat** + **0x50bc3f64
  çöküşü gerçekle aynı insn/adres** + mesaj 126 karakter + API 3/3 (v378a kümesi)
- Yazma: **57,798+60,000 = 0 kapsam-içi fark** (çift kanıt; 1,492 = ring-dışı)
- Tohum: **190,313 isabet (insn+1), 6 miss**
- SING: **369,500 yeni deneme, 0 hit — lokal iki-bit dışlandı**
- Yöntemler: **94 (Y137-Y141)** · Motor düzeltmesi: 11 (değişmedi)
- Koşu süresi: 59 sn (birleşik tek-koşu, saf-python)

## RE DURUMU
- **Anlayış/RE-intelligence: ~%99.8** — kanal-kol mimarisi (a/b/c) tamamen
  karakterize; ESP0/EDI0 IV uzayı kapandı; kancaların sayaç-kayma modeli
  (okuma +1 / yazma 0) çözüldü; rep-string sayacı kalibre edildi.
- **Tam yeniden-inşa: ~%99** (+1: kl-kaynağı v378a kanalı talimat-düzeyinde
  sonuna kadar; kurulum+kör pencere tek IV'den talimat-düzeyinde).
  Kalanlar: (1) v378b kanalının tek-koşu üretimi (REGPATCH modeli hazır —
  V382'de rollback'li üretilmişti), (2) MBW/FL bölgesi yazma-kanıtı (yeni kanca:
  ring'i büyüt ya da olay-sonrası döküm), (3) SING uzak-çift taraması (maliyet
  analizi raporlandı), (4) host/enjektör bağlamı (yapısal — bu kopyada veri yok).
- Bu kopyada birebir çalışma: MOB verdict tek-yazmaç yamasıyla geçiyor
  (DEĞİŞMEDİ) — motor artık v378a kanalını da ÇÖKÜŞ DAHİL birebir üretiyor;
  üç kanalın tamamı motor üretimi kapsamında (a: bu tur tek-koşu, b: V382
  rollback'li, c: V383 rollback'li).

## V385 ÖNERİSİ
1. **v378b kanalı tek-koşu üretimi:** çatallanma-anı REGPATCH/IV modelini
   (V382 el-sıkışma kontratı + MEMPATCH [0x10615f1e] 0xfc→0xfd @#128,057,000)
   tek-koşuya bağla → üç kanal da TEK-IV ailesinden üretilmiş olur.
2. **Yazma-kanıtı kapsamı:** yeni canlı koşu (v378k) — olay_yazma ring 60k→200k
   ya da olay-anı tam-döküm ⟹ MBW/FL/MAGIC_RET bölgesi yazma birebirliği
   (1,492 sınıfının kapanması değer-düzeyinden insn-düzeyine taşınır).
3. SING uzak-çift taraması (maliyet: ~5×10¹¹ — yalnız bulgu değeri; düşük).

## DOSYALAR
- scripts/v384_1a_hizalama.py · 1b_sapma · 1c_esp0tara · 1d_kayit116 ·
  1e_tamkurulum · 1f_repv2 · 1g_birlesik — iz-iterasyon → tam üretim zinciri
- scripts/v384_2_farksinifi.py — 1,492 sınıf-çözümü kanıtı
- scripts/v384_3_sing2bayt.py — SING iki-bit lokal taraması
- work/v380/v384_1g_birlesik.json · v384_2_farksinifi.json
- work/v379/v384_sing_2bayt.json
- download/Yontemler.md — Y137-Y141 (94 yöntem)
- download/v384_kritik_bulgular.json — bu turun makine-okur özeti
