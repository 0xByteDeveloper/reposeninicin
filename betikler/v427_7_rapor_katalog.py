#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-7: RAPOR + KATALOG GÜNCELLEMELERİ (Yontemler.md Y368-Y371 ·
TotalGuided.md V427 bölümü · DURUM_RAPORU_V427.md)."""
import json

W = '/home/z/my-project/work/v393'
DL = '/home/z/my-project/download'

b117 = json.load(open(f'{W}/v427_1_b117_test.json'))
kaynak = json.load(open(f'{W}/v427_2c_bolge_kaynak_nihai.json'))
prolog = json.load(open(f'{W}/v427_4_sing_disgovde_nihai.json'))

# ---- 1) Yontemler.md ekleri ----
YON = """
## YÖNTEM Y368 — SANDBOX GERİ-DÖNÜŞÜMÜ #2: KAPSAMLI KURTARMA PROTOKOLÜ (V427)
- Geri-dönüşüm bu kez YALNIZ emulator/ klasörünü değil: 102 modül +
  v417_2a_sing_tekbayt zincir bağımlılığı (importlib ile dinamik
  yükleniyor — AST taraması GÖRMÜYOR) + 2 UNPACKED ikilisi +
  .gh_token silindi. Kurtarma üç araçla: (1) v426_0b (emulator/);
  (2) v427_0a (AST statik import tarayıcı); (3) v427_0b ÖZYİNELEMELİ
  bağımlılık çözücü — statik import + spec_from_file_location regex,
  eksik dosya indirilir ve KENDİ bağımlılıkları kuyruğa girer.
- İkili kurtarma: GitHub contents API blob sha doğrulamalı (git blob
  sha1 = 'blob {boyut}\\0{içerik}') — 12,5 MB dosyalar birebir.
- Ders: dinamik import (importlib) bağımlılıkları için regex taraması
  şart (scripts/*.py desenleri); kurtarma prosedürü sürüm-lenkli
  kalmalı (her yeni silinme şekli protokole eklenir).
- Ders: motor sondası (v426_0a) her kurulum sonrası KOŞULMALI — bu kez
  de 4/4 birebir; SING soyu için ek kanıt: kampanya pozitif kontrolü
  (calistir_v 819 adım TAM) + v427u2'nin v421s5'e 4 çapası (kapı
  konumu, crash, keylog 7.657, olay_yazma son-ek 60K birebir).

## YÖNTEM Y369 — BÖLGE PROGRAMININ KAYNAĞI: ÇALIŞTIRILIR, SAKLANMAZ (V427-2)
- Soru (Y365'ten açık): yükleyici (taban,boyut)'u VM yığınından okuyor
  — tanımlayıcılar yığına NASIL geldi? Yöntem: iz-üzeri değer-temelli
  geriye-leke (son_yazma/son_okuma günlüklerinde değerin TÜM yazma/
  okuma geçmişi + izde yazmaç kökeni) — b115/b116/b117 üç örneği.
- TAŞIMA ZİNCİRİ (b117, 6 adım): [0x2f7b58]←0x105da89a (#99.540.221
  TABAN GİRİŞİ) → [0x2f7b58]→EDX 0x1074b147 → kazıma [0x2f7aa0]
  0x1074b1a1 → EDX 0x1055f44d ([esp+0x3c]) → [0x2f7b54] 0x1055f45f
  → EAX 0x1070008f → yürüyüş. Yükleyici PAYLAŞILAN kod: b114/b116/
  b117'de aynı eip'ler.
- EVRENSEL KÖKEN: taban = RVA-parça | 0x10000000 @ 0x105da89a —
  b114/b116/b117/b118 DÖRDÜ de bu talimattan (128 yazım/v427u1).
  RVA çözümü: RVA = ECX_girdi ^ XOR_anahtarı (anahtar VM zinciri
  ürünü — bellekte yalnız VM yığını bandında 0x2f7a60-0x2f7c00).
- NEGATİF KANITLAR: statik arama (ham + ^0x23824eda + ^önceki-commit
  -crc × UNPACKED/paketli) 0 eşleşme · öz-referans (b116 verisinde
  b117 bileşenleri: RVA/boyut/anahtar/girdi/tam-taban 5 desen) 0 ·
  statik tek rastlantı (0x879b5c75) çalışma zamanında HİÇ okunmadı.
- BOYUT da hesaplanmış: 0xacdf → +0x10 → 0xacef (yazmaç düzeltmesi,
  bellekte hiç 4-bayt yazılmadan).
- Hüküm: bölge programı imajda tablo DEĞİL — SING VM her bölge sonrası
  sonraki tanımlayıcıyı bytecode obfuscasyon zinciriyle ÜRETİYOR.
  'Tanımlayıcı listesi' kavramı yanlış; doğru kavram: tanımlayıcı
  ÜRETİCİ program (VM bytecode'un kendisi).

## YÖNTEM Y370 — SING DIŞ-GÖVDE PROLOG SEMANTİĞİ: 5×(FETCH+İLERLE+DEŞİFRE) (V427-4)
- Statik (derin çözümleme, Y366'nın 4-talimat pencerelerinin ötesi):
  poz0/1/3/4 = movzx edx,[ebp] + EBP++ + xor dl,bl (fetch + ilerle +
  deşifre) · poz2 = fetch + ilerle (DEŞİFRESİZ — jmp çıkışlı istisna) ·
  poz5 = mov eax,[esi] + ESI+=4 (32-bit veri akışı okuyucu). Ölü
  gürültü sınıflaması kaydırma-maskelemeyle (x86 &0x1f: sar 0xd9→25,
  sal 0x96→22, rcr 0x85→5) — decoy etkileri kanonikleştirilir.
- Ampirik (v427u2: 1.647.785 satır yazmaçlı iz, VM penceresi):
  her prolog handler açıklığı TAM 5 bytecode baytı (EBPΔ=5, 278/278
  açıklık, %100) · sıralı 5'li (poz0→4) dispatch dizisinde 31 tam
  geçiş · deşifre anahtarı BL kümesi {70,181,57,18,76}, 18 değişim —
  segment-başı anahtarlama · poz5 [esi] akışı .UzA2 İÇİNE İŞARETÇİ
  TABLOSU: 0x105cfa01 ilk, sonra 0x105d7709 ↔ 0x10ac227c dönüşümlü
  (7/6, ~45K talimat) — DIŞ GÖVDE SEGMENT SEÇİCİSİ.
- Katmanlı VM programı (güncellenmiş): poz5 (segment işaretçisi yükle)
  → 5-handler prolog (5 bayt deşifre) → iç çevrim 21×12 (Y366) →
  uzunluk-sınıfı gövdesi. Y366 düzeltmesi: '+2 bayt/tur' iç-çevrim
  ölçüsüydü; dış-gövde prolog açıklığı 5 bayt.

## YÖNTEM Y371 — b117 ÇİFT EKSEN KESİN + ARDIŞIK KOŞU DETERMİNİZMİ (V427-1)
- b117: denklem konum farkı +0 (commit = yürüyüş-başı + 16×boyut + 5
  @#100.248.576) VE crc 0xc47251fc sıfır fark — İLK KEZ öngörü iki
  eksende de KESİN formüllerle (Y362 denklem + Y355 yasa). Yasa
  117/117 · denklem 37/37 (b84-b117).
- v427u1: iz 900.000 satır Δ≠1=0 · 4 çapa birebir (yazma 222.183 ·
  okuma 213.476 · rdtsc 30 · keylog 179.051 — v426u2 önekleri).
- b118 keşfi iki-eksen-kesin: @#100.288.070 · taban 0x107763e3 ·
  13.626 bayt · crc 0x66daaff7 · commit @#100.506.091 (denklem).
  b118 yürüyüş gövdesi de doğrulandı: 16 talimat/bayt (DONGU_A kümesi
  + 0x105813c2-d2 CRC alt-çevrimi [shr ecx,8 = Y361] + 0x106141d9) ·
  EDX bayt-sayacı, EAX imaj-imleç, ECX CRC — üç yazmaç rolü net.
- Ders: öngörü hiyerarşisi artık: crc (yasa, kesin) > konum (denklem,
  kesin) > her şey önceden bilinebilir — yalnız koşu yeterli.
"""
with open(f'{DL}/Yontemler.md', 'a') as f:
    f.write(YON)
print('Yontemler.md: Y368-Y371 eklendi')

# ---- 2) TotalGuided.md V427 bölümü ----
TG = """
## V427 (2026-12-07) — b117 ÇİFT EKSEN KESİN, BÖLGE PROGRAMI KAYNAĞI ÇÖZÜLDÜ

- b117: denklem +0 · crc sıfır fark — YASA 117/117 · DENKLEM 37/37.
  İlk kez iki eksen de kesin formülle öngörüldü ve tuttu. b118 keşfi
  (@#100.288.070 · 0x107763e3 · 13.626 · crc 0x66daaff7 · commit
  @#100.506.091) — V428 iki-eksen-kesin öngörü hazır.
- Y369 BÖLGE PROGRAMI KAYNAĞI: tanımlayıcılar SAKLANMIYOR — SING VM
  bytecode çalıştırılıyor. Taban = RVA | 0x10000000 @0x105da89a
  (evrensel köken; b114/b116/b117/b118 dördü de). Yükleyici paylaşılan
  kod. Statik arama 0 (ham+3 maske × 2 imaj) · öz-referans 0 (5 desen)
  · anahtar yalnız VM yığın bandında. Boyut bile yazmaçta düzeltilli
  (0xacdf+0x10=0xacef).
- Y370 SING DIŞ-GÖVDE: prolog = 5×(fetch+EBP+++xor dl,bl), poz2
  deşifresiz istisna; açıklık 5 bayt (278/278 %100); BL anahtar kümesi
  {70,181,57,18,76} segment-başı; poz5 [esi] = .UzA2 işaretçi akışı
  (0x105d7709 ↔ 0x10ac227c dönüşümlü) — segment seçici.
- Y368 kurtarma #2: 102 modül + dinamik-import zinciri + 2 UNPACKED
  ikili (blob sha) + token; özyinelemeli çözücü v427_0b. Motor 4/4;
  SING soyu v427u2 ile v421s5'e 4 çapa birebir üredi (kapı/crash/
  keylog/olay-son-ek).
- MOB 90,6→**92,0** · SING 78,0→**79,0** · GENEL 85,6→**86,8** (MOB
  %60 + SING %40) · çatlak yok.
- Kalan: b118 testi (@#100.506.091) · tanımlayıcı ÜRETİCİ programın
  tam türetimi (0x105da89a zincirinin bytecode karşılığı) · kampanya
  (shard-0 ~%14, hit 0, beklenti ~3) · SING iç-çevrim faz handler
  semantiği · orijinal dosya (13. tur sürüyor).
"""
with open(f'{DL}/TotalGuided.md', 'a') as f:
    f.write(TG)
print('TotalGuided.md: V427 bölümü eklendi')

# ---- 3) DURUM_RAPORU_V427.md ----
RAPOR = """# DURUM RAPORU — V427 (2026-12-07)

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
"""
with open(f'{DL}/DURUM_RAPORU_V427.md', 'w') as f:
    f.write(RAPOR)
print('DURUM_RAPORU_V427.md yazıldı')
