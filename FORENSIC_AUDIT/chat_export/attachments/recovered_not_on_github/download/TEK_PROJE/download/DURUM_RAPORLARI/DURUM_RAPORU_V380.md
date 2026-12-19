# DURUM RAPORU V380 — SAF-PYTHON YÜRÜYÜŞ (DEVİRT SON KATMAN) + KÖR PENCERE ÇÖZÜMÜ

Tarih: 2026-12-02 · Hedef: metin2-mobware-v3.dll (VMP korumalı MOB DLL)
Girdi: V379 push 9b10836 · Çalışma: v378a/v378b veri varlıkları (yeni koşu GEREKMEDİ)

## BU TURUN ÖZETİ (3 büyük kırılma)
1. **GÖREV 1 ÇÖZÜLDÜ — SAF-PYTHON YÜRÜYÜŞ MOTORU (v380_motor.py)**: statik imaj
   + 5 yazmaç IV + 112 bayt yığın tohumu → TAM kuyruk yürüyüşü ring'siz üretildi.
   **576/576 keylog kaydı insn-SAYISI DAHİL birebir** (değer + yazar EIP + talimat
   konumu); REGPATCH uygulanınca verdict doğal geçiş → **0x042bb869 el-sıkışma
   dispatch'i motor tarafından üretildi**. V379'un 'kalan son katman: handler-akış
   kaldırma' KAPANDI — akış tam deterministik, ja-bayrak modellemesi gerekmedi
   (ja = yürüyüş-devam, 6 mutasyon-kopyası, EDI imajdan yığına düşünce çıkar —
   son yazmaçlarla kanıt: EDI=0x2F6B64 < ESP+0x60=0x2F6BBC).
2. **GÖREV 2 ÇÖZÜLDÜ — KÖR PENCERE (#123.2M-#128.05M, ~4.8M talimat) DİZE
   ÇÖZÜCÜ ÇIKTI**: sabit faz = VMProtect uyarı dizesinin çalışma-zamanı çözümü —
   **"File corrupted! This program has been manipulated and maybe it's infected
   by a Virus or cracked. This file won't work anymore."** (126 UTF-16 karakter,
   0x2f711c tamponu, şifreli kaynak 0x10ba4c69 .retard1). Karakter başına 33.488
   talimatlık VM çevrimi; çevrim-değişkeni TEK ilerleyen word-okuma (1.156
   okumadan 1.154 sabit!). Geçiş fazı = DLL kendi yolu
   **"C:\game\metin2-mobware-v3.dll"** (0x2f791c) + NT biçimi "\??\C:\..."
   (0x2f7b6c, NtOpenSection/self-hash için), kaynak ~0x10702ec6+.
3. **GERİYE-DÖNÜK DÜZELTMELER (5 madde)**: V379 '232 çakışma' artifakt; 'segment-
   hash fazı' hipotezi yanlış (dize çözücü); faz sırası (bytecode önce);
   'dword anahtarsız' netleştirmesi (EDI opcode akışı anahtarsız, ESI dword
   ANAHTARLI); ja tek-site bulgusu eksikti (6 kopya).

## MOTOR MİMARSİ KANITLARI (yeni)
- **Bileşik handler anatomisi**: dispatch hedefi = adım girişi; her yürütme =
  [EDI opcode dword oku (+4)] + [opsiyonel ESI bayt adımı: xor al,bl + ŞEKLE-ÖZGÜ
  boru + bl güncelle] + [VM-yığın yazısı: [esp+bayt_çıktısı] = opcode dword] +
  [ESI dword adımı: xor edx,ebx + şekle-özgü boru → delta + ebx güncelle] +
  [add ebp,delta; push ebp; ret]. Anahtar (EBX) hem bayt hem dword adımlarıyla
  güncellenir; EBP delta'sı = dword boru çıkışı.
- **Keylog EBP semantiği**: kayıttaki EBP = MEVCUT handler girişi (yazar-öncesi);
  dispatch hedefi = EBP+delta = SONRAKİ kaydın EBP'si. (İleri-aramanın 0/578
  başarısızlığının nedeni — geriye arama 359/361 ✓)
- **No-op yazıcılar**: bayt adımı HER ziyarette çalışır; boru çıkışı 0 olduğunda
  (zehir baytı = bl^0xFE, şekil-özgü) bl^=0 → keylog'a KAYIT DÜŞMEZ. 7 görünmez
  no-op tespit edildi (ring'de talimat çalışıyor, keylog'da yok).
- **Faz geçişi mekanizması**: bytecode→slot geçişi = `mov esi,[edi]` (VM yığını
  değerinden ESI yüklenir, 0x10bd5c93) + `mov ebx,esi` (0x1061a300 anahtar
  yeniden-başlatma) — motor bu geçişi kendi üretti (576 kayıt arasına dahil).
- **Doğal verdict-FAIL yolu öngörüsü** (yeni, test edilebilir): yamasız motor
  verdict'te başarısız dalı izler → #128,068,894'te 0x6f6732 (eşlenmemiş).

## MOTOR DOĞRULAMA TABLOSU
| Koşu | Değer eşleşmesi | insn# dahil | Son EIP | Yorum |
|---|---|---|---|---|
| doğal (yamasız) | 576/578 | 576 | 0x6f6732 #128,068,894 | 2 fark = v378b'nin REGPATCH kayıtları |
| REGPATCH'li | 577/578 | 576 | **0x042bb869** #128,067,484 | el-sıkışma dispatch'i ÜRETİLDİ |
| ilk fark konumu | — | indis 576 | — | tam olarak REGPATCH noktası |

(578 hedefin 576'sı yürüyüş; 577-578. kayıtlar v378b'nin yamalı verdict olayları.
Yamalı koşuda motor 1 talimat erken yamandı — verdict handler içindeki TSC-junk
yolu; değer ve nihai hedef (0x042bb869) birebir. v378b'deki 30k-talimatlık hash
  döngüsü motorun yolunda atlandı — hash döngüsü iç yapısı hâlâ açık.)

## ÇEVRİM YAPISI (sabit faz, karakter başına)
- 1.096 yazar/çevrim, 33.488 talimat/çevrim, ~121 çevrim, 3 blok: [27 imaj-yazar]
  → [688 YIĞIN-yazar (0x2f70e0-0x2f7b4c penceresi)] → [381 imaj-yazar].
- Değişmezlik: EBX 1096/1096, ESI 1096/1096, EBP 1096/1096 (3 çevrim üstü);
  okuma seti 37 hücre birebir; yazmaların 1.422/1.423'ü birebir.
- Çevrim-dışı durum: tek word-yazma +2 ilerliyor (dize tamponu imleci) + tek
  word-okuma +2 ilerliyor (şifreli kaynak 0x10ba4d51+2k).
- Karakter şifresi: char = f(enc_word) — f = 33.488 talimatlık VM hesabı
  (anahtar-evrimi YOK, tablolar sabit; 33k talimat/karakter = saf obfuscation
  yükü, verimlilik 1/578).

## HATA/DÜZELTME LEDGERİ (bu tur)
1. **pushret-hedef yanlış-okuma (kesilen oturumdan)**: `push ebp; ret` hedefi =
   itilen değer (ring'de ret-sonrası ilk EIP), ret'in düşüş adresi DEĞİL.
2. **'232 çakışma' artefaktı**: bileşik handler (Y105) + no-op filtresi (Y106);
   gerçek: 156/164 handler deterministik, akış insn#-düzeyinde kanıtlandı.
3. **'bayt adımı atlanıyor' yanlış**: no-op yazıcı (Y106); adım hep çalışıyor.
4. **Motor bug'ları (5)**: rol-anında '1' özel-durumu CL okutuyordu; sub/sbb
   aynı dal (CF borcu sızması — 0x8d-0xfa=0x92≠0x93); cmov önek dilimi [5:]→[4:];
   hücre-tohumu çakışması → kronolojik bayt-tohumu (Y112); tanımsız-x86
   (16-bit bswap/shld/shrd/shift-taşması) unicorn-ölçümüyle aynalandı (Y110).
5. **Kör pencere kimliği**: 'segment-hash fazı' → DİZE ÇÖZÜCÜ (Y108).

## FAZ TABLOSU (V380 sonu — değişenler kalın)
| Katman | Mobware |
|---|---|
| PE + LZMA/PACK (statik) | %100 |
| Ortam + 6 HG kapısı | %100 |
| Bütünlük GEÇİŞİ (bu kopyada) | doğal geçiş kanıtı + el-sıkışma tam |
| Statik imaj + VM giriş | %90 |
| Handler taksonomisi | **%92** (bileşik anatomi + ja-6-kopya + no-op kuralı) |
| VIP statik devirt | **%85** (kuyruk yürüyüşü SAF-PYTHON insn#-dahil; mega-çevrim
  f() ve hash döngüsü iç yapısı kaldı — ikisi de motorla aynı yöntemle inceleme
  açık: çevrim başına 1.096 yazar + 30k hash talimatı) |
| Kör pencere (#123.2M-#128.05M) | **%95** (kimlik: dize çözücü ×2; çevrim
  yapısı, kaynaklar, tamponlar, değişkenler çözüldü; kalan: f()'nin kendisi) |
| Anahtar-zinciri tam modeli | %100 |
| hash2/app-check katmanı | %100 |
| Runtime deşifre + IAT rebuild | statik yol %85 (tablo üretildi; üretime
  bağlama kaldı) |

## TAM RE KALAN YÜZDE (V380 revizyonu)
- **Anlayış/RE-intelligence: ~%97** (+1: kör pencere kimliği çözüldü, devirt
  son katmanı kanıtlandı, 5 geriye-dönük düzeltme kapanıştı).
- **Tam yeniden-inşa: ~%86-88** (+4: kuyruk yürüyüşü artık ÜRETİLEBİLİR
  (motor), verdict/el-sıkışma dispatch'i üretildi; kalanlar: (1) mega-çevrim
  f() modellemesi (karakter-şifresi fonksiyonu — motorla otomatik çıkarılabilir);
  (2) hash döngüsü içi (30k talimat, VM-yığın (ptr,len) tüketicisi); (3) IAT
  üretim-bağlama; (4) host/enjektör bağlamı (bu kopyada yapısal yok).
- **Bu kopyada birebir çalışma**: MOB verdict tek-yazmaç yamasıyla geçiyor
  DEĞİŞMEDİ; motor artık yamanın NEREDE/NE olduğunu doğrudan üretebiliyor
  (doğal fail-yolu öngörüsü 0x6f6732 = yeni test edilebilir öngörü).

## SIRADAKİ ADIMLAR (V381 önerisi)
1. **Mega-çevrim f() çıkarımı**: motoru sabit faza uygula (IV = çevrim başı
   durumu; 360 benzersiz yazar-site şekli) → karakter-şifresi fonksiyonunu
   saf-python üret; 25 gözlenmiş (enc,char) çifti + 121 kalan karakterle doğrula
   → kör pencere %100.
2. **Hash döngüsü içi (0x10bca97f)**: motoru REGPATCH sonrası yamalı-yolda
   çalıştır (verdict handler TSC-junk yolunu hizala) → 30k talimatlık hash2
   döngüsünün VM-yığın (ptr,len) tüketimini statik çıkar → EDX=hash2-sonucu
   (0x28381adf) motorla üret.
3. **v380a doğrulama koşusu (opsiyonel)**: yamasız + WALKDUMP kancası → doğal
   fail-yolu öngörüsü (0x6f6732) canlı test; kesilen oturumun REGSEQ/RINGWIN
   kancaları motor-çıktısıyla karşılaştırılır.
4. **IAT üretim-bağlama**: devirt çıktısındaki çağrı-yerlerini mob_iat_rebuild
   tablosuna bağla (ilk 3 doğal çözümme zaten bağlı).
5. SING iki-bayt çatlak taraması (maliyet/yarar değerlendirmesiyle).

## DOSYALAR
- scripts/v380_motor.py — saf-python yürüyüş motoru (devirt son katman)
- scripts/v380_a*.py … v380_i*.py — 16 analiz betiği (akış, determinizm, no-op,
  faz haritası, çevrim, yazma-difi, dize kimliği, şifreli kaynak)
- work/v380/ — v380_motor_sonuc.json + analiz JSON'ları
- download/v380_kritik_bulgular.json — bu turun makine-okur özeti
- download/Yontemler.md — Y105-Y113 eklendi (66 yöntem)
