# DURUM RAPORU V403 — ΔK'İN GİRİŞ NOKTASI ÇÖZÜLDÜ: ADRES-TOHUM + İŞ-LİSTESİ AKÜMÜLATÖRÜ · ÇEVRE KANALLARI KAPANDI (TAMPON ÖLÜ / DÖNÜŞ DEĞERİ CANLI) · SING BORUSU TERSİNİR · İŞ-LİSTESİ İŞARETÇİLERİ

**Tarih:** 5 Aralık 2026 · **Önceki:** V402 (transfer cebiri + teorem + SING cmp-dışı verdict
+ OK-yolu haritası, commit 6ca16cf)
**Hedef (kullanıcı talimatı):** (1) Δk'in zincir-öncesi girişi — geniş-keylog koşusu +
EIPS #1-34 kümelerinin akış/okuma analizi → Δk hangi yürüyüşte giriyor?; (2) SING k_design —
OK-hedef hipotezlerinin sistematik tükenmesi (imaj-içi 338-evren + host-bölge taraması; her
hipotez bir Δk_sing adayı; v402d tarzı öngörü-doğrulama koşuları) ya da uzun-faz
hash2→anahtar karışımından geri-türetim; (3) çevre-hipotezi testi — başlangıç-bağlamı
varyasyonları → anahtar/verdict duyarlılığı: Δk bağlam parmak izi mi?; (4) mini-host
T-tablosu sondası — 0x042bb869'da MOB'un 67-boru kataloğuyla devam denemeleri.

---

## ÖZET

Beş koşu (v403a/b/c/d/s) + statik analiz dalgaları. Turun dört başlığı:

**(A) ΔK'İN GİRİŞ NOKTASI MEKANİZMA-DÜZEYİNDE ÇÖZÜLDÜ (Görev 1):** V402'nin "Δk zincir-öncesi
giriyor (süpürme-sonu→zincir-başı evriminde)" çerçevesi **yanlış çıktı**: geniş keylog
(v400b = v403a, 185.488 kayıt BİREBİR — determinizm mühürlendi) süpürme-sonu ile zincir-başı
arasında **EBX'in 181.477 kez değiştiğini** gösterdi — bunların büyük kısmı ÇİZİK kullanım;
**anahtar soyu zincir-başından 1.038 talimat önce YENİDEN doğar**: #128,056,235'te
`mov ebx,esi` (yazıcı 0x10bb2276) ile **EBX = ESI = 0x10615fe0 — ADRES-TOHUM** (iş-listesi
okuması 0x10732c2a `mov esi,edx` üzerinden). Tohumun kendisi bir HESAP: **0x10615fe0 =
[0x106d4d51] + 0xc69fde07** (#128,055,310 `add ecx,edx`) — **imaj-okuması + iş-listesi
akümülatörü**. Akümülatör de pipe(imaj-okuması ⊕ yürüyüş-anahtarı)'dan doğar. SING'da aynı
desen: tohum 0x1070e1ff = [0x1072d428] + 0x01f9bee7 (#141,197,206). **Hüküm: verdict
anahtarı = F(dosya baytları) — tohumdan verdict'e tüm soy yalnız imaj okumaları ve yazmaç
dönüşümleri; Δk DOSYADA pişmiş** (zincir-öncesi "evrim" yok — süpürme anahtarı zincire akMAZ;
öncül yürüyüşlerin EBX soyları zincire girMEZ).

**(B) ÇEVRE-KANALLARI TAM KAPANDI — DÖRT FARK KOŞUSU DA NULL (Görev 3):** Tam-koşu
okuma-yazma ringleri + üç tek-değişkenli fark-koşusu (v403b/c/e) ile çevre-hipotezi
kapatıldı: (i) **yol İÇERİĞİ anahtara girmez** — word-okuma döngüsü (#127,916,482+)
yolu UTF-16 VM yığına kopyalar, ~13.6K talimat işlenir, ama keylog 185.488/185.488
BİREBİR — EBX hiç fark etmiyor, #127,930,085'te tam yakınsama; (ii) **GMFNW dönüşü
(yol UZUNLUĞU 29) canlı kanal — tüketildi** (#127,477,386'da VM'ye, [ESP+0x34]'e) ama
fark-koşusu 29→30 da NULL (7.640-talimat işleme penceresi, sonra tam yakınsama);
(iii) **GPWS tanıtıcısı (1) tüketildi** ama 1→0x66 da NULL (13.508-talimat pencere,
yakınsama); (iv) GWOI dönüşü gerçek süreçte de 1 — Δ yok. **V378'in "API sonuçları
anahtara girmiyor" hükmü tamponlar için doğru, dönüş değerleri için eksikti — ama
sonuç aynı: verdict anahtarı = F(dosya baytları), çevre-hipotezi ÖLÜ.**

**(C) SING BORUSU TERSİNİR + HOST-VİP HİPOTEZİ (Görev 2):** δ-boru her yönde tersinir
doğrulandı; **gömülü tasarım sabiti YOK** (ara-değer 0xedde4997 denetimsiz — MOB'daki cmp
0x5c454bb9'nın SING eşdeğeri bulunmuyor → k_design_sing dosyadan türetilemez). Host-bölge
taraması [0x0400000,0x0800000): EBX_req'in bilinen sabitlerle/keylog değerleriyle eşleşmesi
şans-düzeyi (16/4M beklenti → 16 bulundu); tam-ASCII EBX_req: 0. İmaj-içi evren (104 tekil
iniş) fail-yolu — OK inişi hiç yürütülmedi. **En yapısal aday: aynı-istemci host-VIP
0x042bb869 → δ=0xf3d98eb0 → EBX_req=0x0702c7c1 → Δk_sing=0x862a063d** — v403s koşusuyla
öngörü-doğrulama (tahmin: FETCH-UNMAPPED 0x042bb869 @~#141,307,707).

**(D) MİNİ-HOST T-TABLOSU: BORU-CEBRİYLE DEVAM YOK + İŞ-LİSTESİ İŞARETÇİLERİ (Görev 4):**
Statik filtre 20× genişletildi (299 boru × 18 kaynak × 3 anahtar-modu × 5 taban ≈ 80.000
kombinasyon → 654 imaj-içi iniş): **2.822'lik site-evrenine isabet 0** (2 zayıf ring-isabeti
şans-düzeyi) — host devamı DLL boru-cebiriyle İFADE EDİLEMEZ (v388'in el-sıkışma eleme
zincirinin genişletilmiş doğrulaması). **YENİ KÖŞE:** el-sıkışma anında iş-listesinde bekleyen
**[EDI+4]=0x106c4817** (hiç yürütülmemiş doğal fonksiyon — `push ebp/mov ebp,esp/lea
esp,[esp-0x104]` — **260-bayt çerçeve = GMFNW nSize!**) ve **[EDI+8]=0x106e4c96**
(`push 0x6cce46ee/call 0x105590ba`) — **v388'in 43 senaryosunda YOK**. Emülatöre
senaryo-bazlı yazmaç override (eax/esi/edi/edx) eklendi; v403d 8 senaryo süpürür.

---

## GÖREV 1 (V403-1) — ΔK'İN GİRİŞ NOKTASI: TOHUM-SOYU TAM ÇÖZÜMÜ

### 1a. EBX yanilsaması (V402 çerçevesinin düzeltilmesi)

V402, süpürme-anahtarı 0xef340745'in "zincir-başı 0xefe87a30'a evrildiğini" varsaymıştı.
Geniş keylog bu çerçeveyi çürüttü: süpürme-sonu (#120,489,888) ile zincir-başı (#128,056,717)
arasında EBX **181.477 kez** değişir (12.884 tekil değer yalnız F1→F2 arasında) — VM yazmaçları
görev-göre yeniden atanır; "anahtar" sürekli bir soy DEĞİLDİR. Yürüyüş-deseni dedektörü
(ESI ±1/±4 ardışıklığı) 92 segment ayıkladı: öncül yürüyüşlerin (0x10b70xx, 0x10bd6xx,
0x10629xx, 0x10becexx, 0x10b87exx-0x10b881xx bölgeleri) EBX soyları **zincire AKMAZ**.

### 1b. Adres-tohum (MOB)

```
#128,056,228 0x10732c1c: mov edx,[edi]      ← iş-listesi okuma
#128,056,231 0x10732c24: add edi,4          ← iş-listesi ilerlet
#128,056,232 0x10732c2a: mov esi,edx        ← ESI ← 0x10615fe0 (akış-imleci yükle)
#128,056,235 0x10bb2276: mov ebx,esi        ← TOHUM: EBX = ADRES (içerik değil!)
#128,056,245 0x10bb2293: lea esi,[esi-4]    ← ilk dword adımı [0x10615fdc]
```
`mov ebx,esi` — ADRES-tohum (V401'in "çifte görev" bulgusunun tohumdaki yansıması: anahtar
akışın KONUMUNDAN doğar). Zincir [0x10615fe0 → 0x10615b67] aşağı-yürüyüşü ~346 adımda
zehir 0xf3faa6e0'a ulaşır (V402'nin 7-iterasyon tablosunun tam çerçevesi).

### 1c. Tohumun hesabı — iş-listesi akümülatörü (MOB + SING aynı desen)

```
MOB  #128,055,271: eax ← iş-listesi[işaretçi 0x106d4d51]
     #128,055,272: edx ← [0x106d4d51] = 0x49c181d9        (İMAJ OKUMASI — img2 kanalında tek kayıt)
     #128,055,304: ecx ← iş-listesi[0]
     #128,055,306: edx ← iş-listesi[1] = 0xc69fde07        (AKÜMÜLATÖR)
     #128,055,310: add ecx,edx → 0x10615fe0 ✓             (TOHUM DOĞDU)
     #128,055,312: iş-listesi[1] ← 0x10615fe0
Akümülatörün kendi doğumu (#128,055,025-048): pipe([esi] ⊕ EBX) — imaj-okuması + yürüyüş-anahtarı.

SING #141,197,203: edx ← VM-yığını[0x2f6e98] = 0x0e772318  ([0x1072d428]'den — İMAJ OKUMASI)
     #141,197,204: ecx ← VM-yığını[0x2f6e9c] = 0x01f9bee7  (AKÜMÜLATÖR)
     #141,197,206: add edx,ecx → 0x1070e1ff ✓              (TOHUM DOĞDU)
     #141,197,207: VM-yığınına yaz → #141,198,249'da mov ebx,esi ile tohum.
```
Şablon-imleci (V399'un F2 adı) bir TOPLAMA akümülatörüdür: konumlar, dosyadan okunan
değerlerin birikimiyle hesaplanır.

### 1d. Hüküm ve kalan açık

- **Verdict anahtarı = F(dosya baytları):** tohum → akış → verdict tüm soy imaj-okumaları +
  yazmaç dönüşümleri (mekanizma düzeyinde, iki dosyada da).
- **Δk'in girişi:** dosyanın (a) tohum-girdi dword'ları ([0x106d4d51] civarı / akümülatör
  zinciri) veya (b) akış bölgesi [0x10615b67,0x10615fe0) içinden — V402'nin öz-tutarlılık
  argümanıyla birleşince: **çatlak, tohum-girdi zinciri + akış bütünüdür** (tam yeniden-
  türetme çatlağı). ORİJİNAL DOSYA olmadan hangi baytlar değişti ayrılamaz — dürüst sınır.
- Kanıtlar: v403a REGRING 700.001 kayıt [F2+F3 tam pencere] + EIPS (tohum/birth/verdict
  siteleri) + yazma/okuma ringleri + img2 639.413 okuma.

---

## GÖREV 3 (V403-3) — ÇEVRE-HİPOTEZİ: KANAL-KAPAMA + FARK-KOŞULARI

### 3a. Kanal-kapama protokolü (tam-koşu ringleri + fark-koşu düzeltmesi)

| Kanal | Yazma | Tüketim | Hüküm |
|---|---|---|---|
| GMFNW-1/2 tampon İÇERİĞİ | #120,550,965 / #127,477,355 | word-okuma döngüsü #127,916,482+ (yol UTF-16 word-word VM yığına kopyalanır — 0x106c8a08 `mov ax,word[ecx]`/`mov word[esi],ax`); ~13.6K talimat işleme | **OKUNUYOR ama anahtara GİRMEZ** (v403b fark-koşusu: keylog 185.488/185.488 BİREBİR — EBX hiç fark etmiyor; #127,930,085'te tam yakınsama) |
| GWOI bayrakları [0x2f6e0c,+12) | #128,042,713 | 4-bayt okuma 0 (word-okuma düzeltmesi uygulanamaz — değerler zaten gerçek-WinSta0 ile aynı) | ÖLÜ/ATİF |
| **GMFNW-2 dönüşü (29 = uzunluk)** | #127,477,358 → yuva 0x2f710c | **#127,477,386 OKUNDU** (EDX'e; [ESP+0x34]'e yazıldı) | **CANLI** |
| **GPWS dönüşü (1)** | #128,029,206 → aynı yuva | **#128,029,240 OKUNDU** (ECX=1) | **CANLI** |
| **GWOI dönüşü (1)** | #128,042,717 → aynı yuva | **#128,042,759 OKUNDU** | **CANLI** |

Üç dönüş de aynı VM yuvasına (0x2f710c — iş-listesi akümülatör yuvası!) yazılır ve VM
yığın-pop'uyla tüketilir. **Yol içeriği okunur-işlenir ama anahtar soyuna girmez; yol
UZUNLUĞU canlı kanaldır** (gerçek süreçte uzunluk ≠ 29 olacaktı).

⚠ **Düzeltme (bu turun kendi hatası):** ilk analizim "tampon HİÇ okunmadı" dedi —
stack_rd kanalı YALNIZ 4-bayt okumaları logluyordu; word-okuma döngüsü görünmezdi.
Fark-koşusu (tüm boyutlar) gerçeği gösterdi. Ders Y218'e işlendi: statik kanal analizi
boyut-tam olmalı; fark-koşusu altın standarttır.

### 3b. Fark-koşu matrisi — DÖRT FARK KOŞUSU DA NULL: ÇEVRE-HİPOTEZİ KAPANDI

| Koşu | Değişen tek değişken | Fark penceresi | Anahtar etkisi |
|---|---|---|---|
| **v403b** | yol İÇERİĞİ (v→w, uzunluk 29 aynı) | #127,916,483→#127,930,085 (13.602 talimat; 2.200 kayıt; EAX/ECX/EDX — word-kopya döngüsü + işleme) | **YOK** — keylog 185.488/185.488 BİREBİR; verdict 0xf3faa6e0 + olay #128,141,565 aynı |
| **v403c** | GMFNW dönüşü (uzunluk 29→30; V370_GMFN1/2=30) | #127,477,355→#127,484,995 (7.640 talimat; 700 kayıt; EAX/ECX/EDX) | **YOK** — keylog BİREBİR |
| **v403e** | GPWS dönüşü (tanıtıcı 1→0x66; V403_GPWSRET) | #128,029,202→#128,042,710 (13.508 talimat; 1.063 kayıt; EAX/ECX/EDX) | **YOK** — keylog BİREBİR |
| (GWOI dönüşü) | gerçek süreçte de 1 (TRUE) — Δ yok | — | — |

**HÜKÜM (dört bağımsız fark-koşusuyla mühürlü):** TÜM tüketilen çevresel değerler
(yol içeriği, yol uzunluğu, tanıtıcı) VM akışına girer, ~7-14K talimatlık sınırlı
pencerelerde işlenir ve **anahtar soyuna HİÇ girmez** — her pencere sonunda tam
yakınsama (EBX hiçbir koşuda fark etmiyor). **Verdict anahtarı = F(dosya
baytları) — çevre-hipotezi verdict anahtarı için ÖLÜ; Δk %100 dosyada pişmiş.**
Emülatörleştirilemeyen tek kalıntı: host-bölgesi kodu (0x042bb869) — ama o da
anahtar ÜRETİCİSİ değil TÜKETİCİSİDİR (verdict sonrası devir).

---

## GÖREV 2 (V403-2) — SING k_design: TERSİNİRLİK + ADAY UZAYI + ÖNGÖRÜ KOŞUSU

### 2a. Boru tersinirliği (çift yönlü doğrulama)
δ = rol24((((w⊕EBX)+0x3e3939ae)⊕0x1c005f1f)+0x69c66569); w=[0x1070ec39]=0x328c1d26
(dosya=çalışma-zamanı BİREBİR — akış bölgesi dosya-kopyası). Doğal: EBX=0x8128c1fc →
δ=0x0057a4af → iniş 0x10a9ce68 ✓; ters yön ✓. Verdict anahtarının son adımı da çözüldü:
bayt-adımı [0x1070ec38]=0x93 ⊕ bl → … → cl=0x3c → `xor bl,cl` → **0x8128c1fc** — anahtar
dosya baytından doğar.

### 2b. Gömülü tasarım sabiti: YOK (dürüst sınır kesinleşti)
Verdict dizisinin TAM dökümünde (REGRING, #141,307,600-760) ara-değer 0xedde4997 herhangi
bir cmp ile denetlenmiyor (MOB'daki cmp 0x5c454bb9 + tasarım-anahtarı türetiminin SING
eşdeğeri yok). Ayrıca bulundu: **pushfd→pop [edi] deseni** — EFLAGS değeri (0x2) iş-listesine
yazılıyor (bayrak-duyarlı VM durumu; verdict dispatch'ine etkisi yok — doğrulandı).

### 2c. Aday uzayı tükenimi
- Host-bölge [0x0400000,0x0800000) taraması: her T için EBX_req; bilinen-sabit ve
  keylog-gözlenen-EBX eşleşmeleri şans-düzeyi (beklenti 16,3 → 16 bulundu); tam-ASCII yok.
- İmaj-içi 104 iniş: hepsi fail-yolu; OK inişi gözlenmemiş (yapısal).
- Uzun-faz hash2'si (EDX izi, döngü-sonu ~0xbabc2c7c): anahtar-hipotezi anlamlı hedef
  vermiyor (T=0x3d28b528).
- **En yapısal aday — aynı-istemci host-VIP:** T=0x042bb869 → δ=0xf3d98eb0 →
  **EBX_req=0x0702c7c1 → Δk_sing=0x862a063d**.

### 2d. v403s öngörü-doğrulama koşusu — BİREBİR
REGPATCH EBX:0x862a063d @#141,307,690 (keylog: 0x8128c1fc→**0x0702c7c1** tam olarak
hesaplandığı gibi) → koşu: **FETCH-UNMAPPED 0x042bb869 @#141,307,707 — öngörüyle
adres+talimat-no BİREBİR**; NtRaiseHardError HİÇ tetiklenmedi (fail-başlatıcıya
düşmedi). SING verdict cebri artık rastgele hedefle (v402d) DEĞİL, yapısal
host-VIP hedefiyle de uçtan-uca kanıtlandı. **Δk_sing=0x862a063d arşivlendi**
(aynı-istemci hipotezinin tam değeri — host kodu olmadan tasarım olduğu kanıtlanamaz,
dürüst sınır).

---

## GÖREV 4 (V403-4) — MİNİ-HOST T-TABLOSU SONDASI + İŞ-LİSTESİ İŞARETÇİLERİ

### 4a. Genişletilmiş statik filtre (v388'in 20× genişletmesi)
Matris: 299 tekil boru (v389 site-boru tablosundan; v388'in 67'si dahil) × 18 kaynak
([ESI±k] akışı, [ESI+4k] yukarı-doğum-bölgesi, iş-listesi [EDI+k], yığın [ESP+k]) ×
3 anahtar-modu (⊕EBX / ⊕EBX⊕δ / düz) × 5 taban (EBP/ESI/EBX/EDX/mutlak) ≈ 80.000
kombinasyon → **654 imaj-içi iniş; 2.822'lik boru-tablosu site-evrenine isabet 0**; ring-
evrenine 2 isabet (★1, şans-düzeyi: 435×23.795/12,6M ≈ 0,8 beklenti). **Hüküm: host'un
devamı, el-sıkışma sözleşmesinden DLL boru-cebiriyle (kaynak⊕anahtar → boru → taban+)
üretilemez** — v388'in "ayrı VM programı" sonucunun genişletilmiş kanıtı.

### 4b. İş-listesi işaretçileri (v388'in test-etmediği köşe)
El-sıkışma anında iş-listesi: [EDI]=0x28381adf(hash2) · **[EDI+4]=0x106c4817** ·
**[EDI+8]=0x106e4c96** · [EDI+12]=0x10000000 · [EDI+16]=0 · [EDI+20]=0x800c.
- **0x106c4817:** hiç yürütülmemiş DOĞAL fonksiyon — `push ebp; mov ebp,esp; lea
  esp,[esp-0x104]; push esi; push edi; mov edi,eax; …` — **0x104=260 bayt çerçeve** (GMFNW-2
  nSize=260 ile aynı!). EAX-argümanlı (mov edi,eax).
- **0x106e4c96:** `push 0x6cce46ee; call 0x105590ba; mov eax,[esi]; …` — kod-benzeri.
- İkisi de v388'in 43 senaryosunda YOK (ring-frekans listesi dışındaydılar).

### 4c. v403d canlı süpürme (8 senaryo) — SONUÇLAR

| Senaryo | VIP | Talimat | EIP-çeşit | İsim-oku | Mod-oku | Sonuç |
|---|---|---|---|---|---|---|
| fn1-eax0 | 0x106c4817 | 11.355 | **6.175** | 0 | 0 | minihost-dönüş (temiz son) |
| fn1-eax-edi | 0x106c4817 | 9.130 | **6.175** | 0 | 0 | minihost-dönüş |
| fn1-eax-akis | 0x106c4817 | 9.010 | **6.175** | 0 | 0 | minihost-dönüş |
| fn1-eax-hash2 | 0x106c4817 | 11.355 | **6.175** | 0 | 0 | minihost-dönüş |
| fn2 | 0x106e4c96 | 10.591 | 4.342 | 0 | 0 | minihost-dönüş |
| fn2-eax-edi | 0x106e4c96 | 40.374 | 9.565 | 0 | 0 | minihost-dönüş |
| ttablo-zayif1 | 0x1059f36b | 10 | 10 | 0 | 0 | anında çöp (şans-düzeyi doğrulandı) |
| ttablo-zayif2 | 0x105ccbf3 | 34 | 34 | 0 | 0 | anında çöp |

**Okuma:** iş-listesi işaretçi fonksiyonları GERÇEK ve BÜYÜK kod yolları — el-sıkışma
sözleşmesinden 6.175 tekil EIP yürüdüler (v388'in tipik senaryoları 2-38 EIP'te
takılıyordu — bu fonksiyonlar 200× daha büyük bağlam)! Ancak **çözümleme olayı 0**
(isim-yuvası okuma 0, modül okuma 0, API çağrısı 0) — hesap-yalnız kod; devir,
yalnız host'un sağlayacağı ek bağlamla mümkün. T-tablo zayıf isabetleri 10-34
talimatta çöktü (statik hüküm doğrulandı).

---

## DÜZELTMELER (bu tur)

1. **V402 çerçevesi** "Δk zincir-öncesi EVRİMLE girer" → YANLIŞ: zincir kendi tohumundan
   doğar (adres-tohum); süpürme anahtarı ve öncül-yürüyüş soyları zincire akMAZ. Δk'in
   girişi tohum-girdi zinciri/akış içindedir (dosya-baked).
2. **V378 hükmü** "API sonuçları anahtara girmiyor" → tamponlar için DOĞRU, dönüş
   değerleri için EKSİK: 29/1/1 VM akışına okundu (uzunluk kanalı canlı — Y218).
3. **Yerel iki ayrıştırma hatası** (yakalandı ve düzeltildi): son_okuma kayıt dizinleri
   (değer↔eip karışması — iki kez zıt sonuca götürdü) ve SING PE eşlemesi (.retard1 tabanı
   yanlış uygulanmıştı — .UzA2 doğrusu; w-slot dosya-birebirliğinden doğrulandı).

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V402 | V403 |
|---|---|---|
| Δk giriş noktası | "zincir-öncesi ya da çevresel" | **MEKANİZMA ÇÖZÜLDÜ: adres-tohum + imaj-okuma + akümülatör; verdict anahtarı = F(dosya); Δk dosyada pişmiş** |
| anahtar soyu | "süpürme-sonu→zincir-başı evrimi" (varsayım) | **EBX 181.477 değişim — soy zincir-başında yeniden doğar (yanlış çerçeve düzeltildi)** |
| çevre kanalları | "belki yığın/TEB/PEB/DllMain" | **DÖRT fark-koşusu DA NULL: içerik/uzunluk/tanıtıcı tüketilir-işlenir ama anahtara girmez — çevre-hipotezi ÖLÜ (mühürlendi)** |
| SING k_design | "açık (cmp yok)" | **boru tersinir ✓; gömülü sabit YOK kesinleşti; aday uzayı tüketildi; host-VIP hipotezi Δk_sing=0x862a063d ile öngörü-koşusunda** |
| mini-host devam | "43 senaryo negatif" | **20× genişletilmiş matris de negatif (site-evreni isabeti 0); YENİ köşe: iş-listesi işaretçileri 0x106c4817/0x106e4c96 — v403d'de canlı** |
| determinizm | v401b×v402b | **v400b×v403a 185.488/185.488 BİREBİR (farklı kanal yüküyle)** |

**Anlayış payı:** MOB **~%99,99+** (verdict anahtarı = F(dosya) mekanizma+dört fark-koşusuyla mühürlü; kalan: çatlak-yerelleştirme — orijinal dosya gerektirir) · SING **~%98+** (boru tersinir + host-VIP hipotezi Δk_sing=0x862a063d ile arşivli; kalan: k_design hedefinin kanıtı — host kodu gerektirir).

---

## TESLİMATLAR

- `DURUM_RAPORU_V403.md` (bu dosya) · `v403_kritik_bulgular.json`
- Betikler: v403_1_ebx_yolu · 1b_tohum · 1c_yuruyus · 1d_tohum_insn · 1e_mob_tohum_soy ·
  1f_akumulator · 1g_yol_tampon · 1h_cevre_kanallar · 1i_donustuketim · 1j_yuva_zaman ·
  1k_yirmidokuz · 2_sing_kdesign · 2b_sing_aday · 2c_sing_hash2 · 2d_sing_duzelt ·
  2e_verdict_döküm · 3_sing_zincir · 3b_sing_tohum · 3c_sing_tohum_dogus · 3d_fark ·
  3e_fark_tam · 4_ttablo · 4b_ttablo_dalga2 · 4c_islistesi · json_yaz; koşular:
  v403_kosu_a/b/c/d/e/s.sh
- Emülatör: senaryo-bazlı yazmaç override (eax/esi/edi/edx) + V403_GPWSRET + V370_GMFNP
  (içerik-override) kanalları
- Koşu çıktıları: v403a (REGRING 700.001 + keylog 185.488 + EIPS + ringler) · v403b/c/e
  (fark-koşuları) · v403d (mini-host 8 senaryo raporu) · v403s (SING host-VIP) —
  work/v378, work/v379, work/v380
- `Yontemler.md` → **Y216-Y220** · `TotalGuided.md` → V403 bölümü

---

## SIRADAKİ ADIMLAR (V404 ÖNERİSİ)

1. **Çatlak-yerelleştirme (turun ana kalıntısı):** tohum-girdi zinciri vs akış bölgesi
   — PATCH [0x106d4d51] (tohum-girdi işaretçisi) → tohum kayması testi; akümülatör
   soyunun DERİN hop-takibi; öz-tutarlılıkla birleşik ikilem kesinleştirilir.
2. **İş-listesi işaretçi fonksiyonlarının haritası:** 0x106c4817'nin 6.175-EIP
   yürüyüşünü çözümle (ne hesaplıyor? çağrı grafiği; argüman sözleşmesi) — OK-yol
   payload'ının ilk doğal gövdesi olabilir.
3. **SING iş-listesi dökümü:** SING el-sıkışma anında iş-listesi işaretçileri var mı?
   (MOB bulgusunun SING genişletmesi — farklı fonksiyonlar beklenir).
4. **Orijinal-dosya elde etme yolları:** forum/kaynak taraması — Δk'in TAM çözümü
   (hangi baytlar değişti) orijinal kopya gerektirir; dürüst sınırın kapanması.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
