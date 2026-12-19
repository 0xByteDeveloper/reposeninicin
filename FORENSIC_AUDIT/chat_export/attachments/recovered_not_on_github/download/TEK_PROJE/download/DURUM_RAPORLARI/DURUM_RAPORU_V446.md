# DURUM RAPORU — V446 (2026-12-09) — HESAPLANMIŞ DİSPATCH + VERDİKT FORMÜLÜ TURU

## Turun Kanıtlanmış Başlıkları

### ÜÇÜNCÜ SANDBOX GERİ-DÖNÜŞÜMÜ AŞILDI (V446-0)
work/binaries + dört koşu izi yine silinmişti. GitHub arşivinden (3f78f07)
118 dosya + **4 iz split-birleşim × açılım-sha BİREBİR**: v442u1
(63406cfc…, 18.780.000 satır) · v443u1 (6e0ed5c5…, 21.700.000) · v444u1 ≡
v445u1 (9db0edf9…, 25.026.050 — verdikt determinizmi geri doğrulandı).
v414s3 deterministik üretim sha c7b759c8 birebir · smoke EP 0x1078777d ·
SING kampanyası ckpt 363'ten, indirme 27. tur devam.

### HESAPLANMIŞ DİSPATCH KANITLANDI (V446-1b) — turun ana bulgusu
Stack-VM handler zinciri **GÖRELİ**: L1 22.316/22.316 · L2 11.248/11.248
ardışık handler farkı küçük işaretli ofset — **0 MUTLAK atlama**. İz
örneği birebir: gövde sonu `add esi,ecx` → 0x1074e87f + 0x48553b =
0x10bd3dba = sonraki dispatch hedefi. **ŞİFRELİ AKIŞ KENDİ KENDİNİ
ÇÖZEN BYTECODE** — sonraki opcode adresi çözülen veriden hesaplanıyor.

### HANDLER GÖVDE SEMANTİĞİ (V446-1/1c)
33.564 dispatch → 563 benzersiz yol · **88/218 handler VERİYE BAĞLI
DALLANIR** · 257 dönem geçişi (V444-2 teyidi). Tekbiçim şablon:
**FETCH** [ebp]+1 (L1) / [edi]+1..4 (L2) → **çöz** `cl^=bl` / `eax^=ebx`
(kayan anahtar) → sabit mangling → **KEY** `xor bl,cl` / `xor ebx,eax`
(CFB-geri-besleme) → **[esp+ecx]** veri-bağımlı yığın-çalışma-alanı
okuma (1.035 gözlem — **STATİK SBOX DEĞİL**: 135/342 hücre değişiyor =
yığın VM'nin belleğidir) → **STORE** esi−=4 (L1) / ebp−=4 (L2) →
**ZİNCİRLE**. Yığından-yığına mimari: giriş imleci yukarı, çıkış aşağı —
buluşma = bölge sonu.

### VERDİKT FORMÜLÜ TAM ÇÖZÜLDÜ (V446-2)
`xor ebx,eax + add esi,eax` @0x10b4213b (son anahtar güncellemesi + son
hesaplanmış dispatch) → **özet 0xbe46cd07** → `xor bl,al`(=4) →
**0xbe46cd03 (BU KOPYANIN BÜTÜNLÜK ÖZETİ)** → `mov ebx,eax`(=4 =
MessageBoxW argüman sayısı) → `sub ebx,1` döngüsü 4→3→2→1→0 → çağrı →
`pop ebx` (özet geri — verdikt sonrası da kullanılıyor). EBX 4→0'ın
kimliği: ARGÜMAN SAYACI.
Anahtar soyu: 184.266 değişim · XOR-delta Hamming h=1-3 baskın (artımlı)
· **1096 durumlu döngü × 127 tur** (konum farkı sabit 1096; insn
123,2M-127,45M) · sınıflar: %85,4 diğer / %7,8 0xef-ailesi / %6,7
imaj-adres (faz işaretleri).

### İKİNCİ BÖLGE KOŞULU YOK (V446-3/3b) — V445'in açık sorusu kapandı
Değer-izleme testi: b133-b197 A/X/Y 65/65 blok × 3 hane YALNIZ yürüyüş
penceresinde (kontrol TAM, yeni fazda 0) · b198-b520 değerleri tüm
pencerelerde **şans-düzeyi** (~21 gözlem < ~43 rastgele beklenti).
**Çizelgenin ~320 girişi ölü kapasite — yürüyüş b197'de tasarımsal
sınırda bitti; bu kopyanın yolunda ikinci bölge yok.**

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING 95,0→**95,5** (hesaplanmış dispatch +
gövde semantiği + verdikt formülü + ikinci-bölge eleme) · GENEL
98,0→**%98,2** · çatlak yok.

## Canlı
Kampanya SING shard-0: 371+/1303 birim · hit 0 · 1,1e9 şerit/sn.
İndirme 27. tur (disk kurtarıldıktan sonra; 429 deseni sürüyor).

## Arşiv
3f78f07 → (V446: 8a + 8b ham [v446 analiz çıktıları] + 8c doğrulama +
8d kapanış).

## V447 Önerisi
- **handler sabit-sözlüğü**: 218 gövdenin tüm xor/add/sub/lea sabitleri +
  rol/ror miktarları — kod çözücü parametre uzayı (delta tablosu);
- **1096×127 döngü-blok eşlemesi**: döngü tur sayısı 127 = blok sayısı mı?
  (b71-b197 arası blok sayısıyla eşleşme testi);
- **0x44c220fe sabit-kontrol kimliği** (cmp ebp,sabit · 3.846×): beklenen
  özet mi, faz sentineli mi?
- L1/L2 dönem haritası: 257 geçiş ↔ imleç buluşma noktaları.
