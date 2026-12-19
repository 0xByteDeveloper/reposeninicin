# DURUM RAPORU — V427 (2026-12-07)

## Turun Kanıtlanmış Başlıkları

### 1. b117 ÇİFT EKSEN KESİN — YASA 117/117, DENKLEM 37/37 (V427-1)
v427u1 koşusu (bütçe 100,4M, iz #99,5M'den — 900.000 satır Δ≠1=0, 4 çapa
birebir): commit @#100.248.576 — Y362 denklemi (baş + 16×boyut + 5) farkı
**+0 TAM** · crc 0xc47251fc — Y355 yasası **sıfır fark**. İlk kez öngörü
İKİ eksende de kesin formülle yapıldı ve ikisi de tuttu. b118 keşfi:
@#100.288.070 · taban 0x107763e3 · 13.626 bayt · crc 0x66daaff7 · commit
@#100.506.091 (denklem) — V428 öngörüsü iki-eksen-kesin hazır.

### 2. BÖLGE PROGRAMININ KAYNAĞI ÇÖZÜLDÜ — ÇALIŞTIRILIR, SAKLANMAZ (V427-2 / Y369)
Y365'in açık sorusu kapandı: (taban,boyut) tanımlayıcıları yığına nasıl
geliyor? Değer-temelli geriye-leke (b115/b116/b117):
- TAŞIMA ZİNCİRİ: [0x2f7b58]←0x105da89a → EDX 0x1074b147 → kazıma
  [0x2f7aa0] 0x1074b1a1 → 0x1055f44d → [0x2f7b54] 0x1055f45f → EAX →
  yürüyüş — yükleyici PAYLAŞILAN kod (b114/b116/b117 aynı eip'ler).
- EVRENSEL KÖKEN: taban = **RVA-parça | 0x10000000** @0x105da89a — 128
  yazım; b114/b116/b117/b118 dördü bu talimattan. RVA = ECX ^
  XOR_anahtarı (anahtar VM zinciri ürünü).
- NEGATİF KANIT: statik arama (ham + ^K + ^önceki-crc × 2 imaj) **0** ·
  öz-referans (b116 verisinde b117 bileşenleri, 5 desen) **0** · boyut
  yazmaçta düzeltilli (0xacdf+0x10=0xacef).
- HÜKÜM: bölge programı imajda tablo DEĞİL — SING VM bytecode her bölge
  sonrası sonraki tanımlayıcıyı ÜRETİYOR.

### 3. SING DIŞ-GÖVDE PROLOG SEMANTİĞİ (V427-4 / Y370)
Statik + ampirik (v427u2: SING koşusu 143,1M bütçe, iz #139,66M'den
1.647.785 satır — v421s5'e 4 çapa birebir üredi: kapı @#141.307.785 aynı,
crash aynı, keylog 7.657 aynı, olay_yazma son-ek 60K aynı):
- poz0/1/3/4 = **fetch + EBP++ + xor dl,bl deşifre** · poz2 = deşifresiz
  istisna (jmp çıkışlı) · poz5 = [esi]+ESI+=4 veri akışı okuyucu.
- Her prolog açıklığı **TAM 5 bytecode baytı** (EBPΔ=5, 278/278 %100) —
  Y366'nın '+2 bayt/tur'ı iç-çevrim ölçüsüydü (katman ayrımı).
- Deşifre anahtarı BL: küme {70,181,57,18,76}, 18 değişim — segment-başı
  anahtarlama.
- poz5 [esi] akışı: **.UzA2 içine işaretçi tablosu** — 0x105d7709 ↔
  0x10ac227c dönüşümlü (~45K talimat) — dış gövde SEGMENT SEÇİCİSİ.
- Katmanlı VM programı: poz5(segment seç) → 5-handler prolog(5 bayt
  deşifre) → iç çevrim 21×12 → uzunluk-sınıfı gövdesi.

### 4. MOTOR-SOYU KURTARMA #2 (Y368)
Sandbox geri-dönüşümü: 102 modül + v417_2a dinamik-import zinciri + 2
UNPACKED ikili + token. Kurtarma: özyinelemeli bağımlılık çözücü
(v427_0b) + blob-sha ikili kurtarma. Motor sondası 4/4; SING soyu
kampanya pozitif kontrolü (819 adım TAM) + v427u2'ün 4 çapasıyla doğrulandı.

### 5. b118 YÜRÜYÜŞ GÖVDESİ DOĞRULAMASI
16 talimat/bayt: DONGU_A kümesi + 0x105813c2-d2 CRC alt-çevrimi
(shr ecx,8 = Y361 semantiği) + 0x106141d9 · EAX imaj-imleç · EDX
bayt-sayacı (0x19e7 = 6.631 kalan) · ECX CRC — denklem öngörüsüyle
birebir (#100.506.091).

## Tamamlanma
MOB 90,6→**92,0** · SING 78,0→**79,0** · GENEL 85,6→**%86,8**
(92,0×0,6 + 79,0×0,4) · çatlak yok.

## Canlı
Kampanya shard-0: ~186/1303 birim, hit 0, beklenti ~3 · indirme 13. tur
sürüyor (429 sürüyor).

## V428 Önerisi
1. b118 testi — bütçe ≥100,6M; commit @#100.506.091 (denklem KESİN) ·
   crc 0x66daaff7 (yasa KESİN)
2. Tanımlayıcı ÜRETİCİ programın tam türetimi — 0x105da89a köken
   zincirinin VM bytecode karşılığı (Y369'un derinleştirilmesi)
3. Kampanya sürdürme (ilk hit beklentisi ~3)
4. SING iç-çevrim faz handler semantiği (6-handler dairesel kuyruk)
5. Orijinal dosya — 14. tur (429 sürerse)

Aynı disiplin: her iddia kanıtla, her tur arşivle, her ders kataloğa
(Y368-Y371; geri çekme yok — tüm öngörüler tuttu).
