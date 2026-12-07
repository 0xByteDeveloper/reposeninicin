#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V428-7: RAPOR + KATALOG GÜNCELLEMELERİ (Yontemler.md Y372-Y375 ·
TotalGuided.md V428 bölümü · DURUM_RAPORU_V428.md · kritik bulgular +
tamamlanma analizi JSON'ları)."""
import json

W = '/home/z/my-project/work/v393'
DL = '/home/z/my-project/download'

b118 = json.load(open(f'{W}/v428_1_b118_test.json'))
uretici = json.load(open(f'{W}/v428_2b_program_kararliligi.json'))
faz = json.load(open(f'{W}/v428_4_nihai.json'))

# ---- 1) Yontemler.md ekleri ----
YON = """
## YÖNTEM Y372 — b118 ÇİFT EKSEN KESİN #2 + ZİNCİR DENKLEMİ + İKİLİ-KATMAN ÇAPA (V428-1)
- b118: denklem konum farkı +0 (commit @#100.506.091 = yürüyüş-başı +
  16×boyut + 5) VE crc 0x66daaff7 sıfır fark — ikinci kez iki eksen
  de kesin. YASA 118/118 · DENKLEM 38/38 (b84-b118).
- YENİ ZİNCİR DENKLEMİ: yürüyüş-başı[n+1] = yürüyüş-başı[n] +
  16×boyut[n] + 5 + 39.494 — ÜÇ ardışık boşluk da tam (+39.494:
  b116→b117→b118→b119). Üretici programın talimat-sayısı-özdeşliğinin
  (Y373) dışa-görünür biçimi: bölge dizisi konumları KAPALI ZİNCİR.
- İKİLİ-KATMAN DETERMİNİZM ÇAPASI (ilk kez): olay-günlüğü çapaları
  (yazma/okuma/rdtsc/keylog — 4/4 önek birebir) + HAM İZ örtüşmesi
  (v427u1.gz [100,2M-100,4M] ⊂ v428u1: 200.000/200.000 satır satır-
  satır birebir). Ardışık koşu determinizmi artık iki bağımsız
  katmanda kanıtlı.
- b118 yürüyüş gövdesi TAM: 218.016 talimat / 13.626 bayt = 16.0000
  talimat/bayt (tam bölünme — ölçüm hassasiyeti 4 basamak).
- b119 keşfi iki-eksen-kesin: @#100.545.585 · taban 0x105bf081 ·
  31.040 bayt · crc 0x1de9e7e4 · commit @#101.042.230 (denklem) —
  zincir denklemiyle de örtüşüyor (100.288.070+218.016+5+39.494).

## YÖNTEM Y373 — ÜRETİCİ PROGRAMIN TAM TÜRETİMİ: SABİT PROGRAM, TEK GİRDİ (V428-2)
- Soru (Y369'dan açık): tanımlayıcıyı üreten programın kendisi nedir?
  Yöntem: v428u1 izi iki TAM üretici boşluğu içerir (GAP-1 b117
  commit→b118 yürüyüş-başı · GAP-2 b118 commit→b119) — satır-satır
  karşılaştırma.
- SONUÇ-1 (program kararlılığı): talimat sayısı 39.494 = 39.494 ·
  EIP dizisi %100 · EDI dizisi %100 · EBX/ESI/EDI/ESP/EBP %0,00 fark
  — üretici TAMAMEN SABİT program (kontrol akışı veri-bağımsız).
- SONUÇ-2 (tek dinamik girdi): adım 0 ECX = önceki bölgenin commit
  crc'si (0xc47251fc=b17 7↔0x66daaff7=b118) — üreticinin doğrudan
  girdisi yalnız bu. Veri yolu dar: EAX %6,2 · ECX %7,1 · EDX %16,2
  fark, 126 kısa hesap penceresinde yoğunlaşır.
- SONUÇ-3 (VM-yığını makinesi): yazma [EBP]=EDX (0x1055f45f/0x105d6303)
  · [EBP+4]=ECX (0x105da89a + pushfd/pop hilesi) · okuma
  EDX=[ESP+EAX] (0x1055f44d, slot EAX-indeksli, sub ebp,4 geri-yürüme)
  · akış EAX=[EDI]+EDI+=4.
- SONUÇ-4 (akış coğrafyası): 1.418 sabit imaj konumu, bant
  0x105d13ad-0x10bcffff; alt bant 0x106f0b88-0x106f14cd = V412'nin
  'ilk 9 bölge hazırlık bayt-kodu' + ikinci bant 0x107411xx.
- SONUÇ-5 (son materializasyon, 7 olay): [EBP]=crc[n+1] → [ESP+0x1c]
  okuma → [EBP]=crc → [EBP+4]=taban → [EBP]=boyut → [ESP+0x3c]
  YÜKLEYİCİ okuma → [EBP]=taban — sonra yürüyüş (271 talimat sonra).
- ZİNCİRLEME KANITI: b118 crc'si (0x66daaff7) ve boyutu (0x353a)
  GAP-2 aritmetiğinde görünür → tanımlayıcı[n+1] = F(tanımlayıcı[n]
  bileşenleri, sabit program) — b118→b119 iki kez doğrulandı.
- Y369 güncellemesi: GAP içinde SING dispatch 0 · kuyruk handler 0 —
  üretici SING VM dispatch'inden BAĞIMSIZ düz-çizgi örtülü aritmetik
  (MOB tarafı); Y369'un 'SING VM bytecode ÜRETİYOR' ifadesi 'VM
  yığınına yazan örtülü üretici program' olarak netleştirilir.

## YÖNTEM Y374 — SING HESAPLANMIŞ DISPATCH + KUYRUK SEMANTİĞİ TAM (V428-4)
- Dispatch mekanizması ÇÖZÜLDÜ: add edi,ecx → push edi; ret
  (0x1053b70b/c = push edi;ret) — sonraki handler = EDI + şifre-çözülmüş
  bytecode dword' u. STATİK TABLO YOK (Y369 statik-arama-sıfır ile
  tutarlı).
- Talimat-seviyesi kanıt: ΔEDI==ECX sitelerinde %100 (0x106fb6d6:
  82/82 · 0x1060afea: 83/83 · 0x105d44ad: 82/82 · 0x1054763d: 77/77 ·
  0x10543449: 76/76 · 0x1077542c: 76/76 · 0x105ebafc: 76/76 ·
  0x10b79f82: 67/67 · 0x10b6283d: 61/61).
- Kuyruk handler semantik modeli (6 handler, statik tam blok + 3
  kademe kuyruk): fetch bayt [EBP] → xor al,bl (deşifre) → baharatlama
  (dec?/^0x48/neg/not) → xor bl,al (BAYT anahtar yuvarlanır) →
  mov [esp+eax],ecx (İŞARETÇİ-AKIŞI dword'u bayt-indeksli VM-yığını
  slotuna — MALZEMELEŞTİRİCİ) → dword fetch [EBP]+=4 → xor ecx,ebx →
  not → add ecx,0x4fea55aa → neg → xor ebx,ecx (DWORD anahtar
  yuvarlanır) → add edi,ecx → push edi;ret.
- ÇİFT YUVARLANAN ANAHTAR: BL (bayt-seviye, her fetch) + EBX (dword-
  seviye, her dispatch) — V427 prolog BL kümesi {70,181,57,18,76}
  bunun dış-gövde görünümü.
- EDI İKİLİ ROL: dış-gövde fazında imleç (add edi,1/4 — 581/578
  yürütme) · kuyruk fazında dispatch hedefi. EBP tüketim modu
  +5/dispatch (468/991 = 1 bayt + 1 dword).
- Y366 YORUM DÜZELTMESİ: '6-handler dairesel kuyruk -2 kaydırma'
  statik yapı değil — hesaplanmış atlamaların bytecode-programından
  çıkan EMERGENT desen. Y366'nın ölçümü doğru, yorumu düzeltildi.

## YÖNTEM Y375 — ÖLÇÜM EKSENİ AYRIMI (katalog dersi, x1 sorusu)
- V411 'MOB ~%99,999+ · SING ~%99,5+' ile V412 'MOB %73,8 · SING
  %63,6' FARKLI KATMANLAR: Katman 1 = koruma/loader akışının
  ANLAŞILIRLIĞI (tavan ~%99,9 — V412'de de aynı yükseklikte) ·
  Katman 2 = TAM-RE misyon tamamlanması (payload dahil ağırlıklı
  tablo — V412'de İLK kez ölçüldü, %0 payload ağırlığıyla %69,7'den
  başladı). Düşüş değil, ölçüm kapsamının genişlemesi.
- Tek gerçek geri çekme V412 SING Katman 1 (99,5→99,3): '201 çift→197
  bölge' modeli düzeltmesi — dürüst ölçüm geri adımı (disiplin
  örneği).
- Ders: her yüzdeli rapor hangi katmanı ölçtüğünü açıkça etiketlemeli
  (V412+ raporları 'Katman 1/Katman 2' etiketi taşır; bu ders kataloğa
  sabitlendi).
"""
with open(f'{DL}/Yontemler.md', 'a', encoding='utf-8') as f:
    f.write(YON)
print('Yontemler.md: Y372-Y375 eklendi')

# ---- 2) TotalGuided.md V428 bölümü ----
TG = """
## V428 (2026-12-07) — b118 ÇİFT EKSEN #2, ÜRETİCİ TAM TÜRETİM, SING HESAPLANMIŞ DISPATCH
- Koşu: v428u1 (bütçe 100,6M, iz #100,2M'den 400.000 satır Δ≠1=0) —
  b117 commit sonu + ÜRETİCİ GAP-1 + b118 yürüyüşü + commit + GAP-2 +
  b119 yürüyüş-başı tek pencerede.
- b118 ÇİFT EKSEN KESİN (V428-1): commit @#100.506.091 denklem farkı
  +0 · crc 0x66daaff7 sıfır fark → YASA 118/118 · DENKLEM 38/38 ·
  gövde 16.0000 talimat/bayt (218.016/13.626).
- ZİNCİR DENKLEMİ (Y372): yürüyüş[n+1] = yürüyüş[n] + 16×boyut[n] + 5
  + 39.494 — üç ardışık boşluk tam (+39.494 × 3); bölge konumları
  kapalı zincir.
- İKİLİ-KATMAN ÇAPA: 4 olay-günlüğü çapası + ham-iz örtüşmesi
  200.000/200.000 satır birebir (v427u1.gz öneki ⊂ v428u1).
- ÜRETİCİ TAM TÜRETİMİ (V428-2 / Y373): iki boşluk satır-satır —
  EIP/EDI/EBX/ESI/ESP/EBP %100 özdeş, tek girdi commit crc (adım 0
  ECX), veri yolu EAX/ECX/EDX 126 pencere, VM-yığını makinesi
  ([EBP]=EDX · [EBP+4]=ECX · EDX=[ESP+EAX] · EAX=[EDI]), 1.418 sabit
  akış konumu, 7-olay materializasyon + [ESP+0x3c] yükleyici, b118
  bileşenleri GAP-2'de görünür (zincirleme kanıt).
- SING HESAPLANMIŞ DISPATCH (V428-4 / Y374): add edi,ecx; push edi;
  ret — %100 talimat-seviyesi kanıt; kuyruk semantiği tam (çift
  yuvarlanan anahtar BL/EBX + [ESP+AL] malzemeleştirici + 0x4fea55aa
  sabitli dword boru hattı); Y366 kuyruk-yorumu düzeltildi (emergent).
- b119 keşfi: @#100.545.585 · 0x105bf081 · 31.040 · crc 0x1de9e7e4 ·
  commit @#101.042.230 (V429 iki-eksen-kesin).
- Tamamlanma: MOB 92,0→93,0 · SING 79,0→80,5 · GENEL 86,8→%88,0 ·
  çatlak yok.
"""
with open(f'{DL}/TotalGuided.md', 'a', encoding='utf-8') as f:
    f.write(TG)
print('TotalGuided.md: V428 bölümü eklendi')

# ---- 3) v428_kritik_bulgular.json ----
BULGULAR = {
 'tur': 'V428',
 'b118_cift_eksen': {
   'denklem_konum_farki': b118['b118_testi']['denklem_konum_farki'],
   'crc_fark': b118['b118_testi']['crc_fark'],
   'yasa': '118/118',
   'denklem': '38/38',
   'commit': b118['b118_testi']['gercek']['commit_insn'],
   'capalar': {
     'yazma': b118['capalar']['yazma']['birebir'],
     'okuma': b118['capalar']['okuma']['birebir'],
     'rdtsc': b118['capalar']['rdtsc']['birebir'],
     'keylog': b118['capalar']['keylog']['birebir'],
     'ham_iz_ortusme': b118['capalar']['ham_iz_ortusme'],
   },
   'iz': '400.000 satır Δ≠1=0',
   'govde_hizi': '16.0000 talimat/bayt (218.016/13.626)',
 },
 'zincir_denklemi': {
   'formul': 'yürüyüş-başı[n+1] = yürüyüş-başı[n] + 16×boyut[n] + 5 + 39.494',
   'kanit': 'üç ardışık boşluk tam: b116→b117 (+39.494) · b117→b118 (+39.494) · b118→b119 (+39.494)',
   'b118_b119_tam': '100.288.070 + 218.016 + 5 + 39.494 = 100.545.585 ✓',
 },
 'b119_kesfi': {
   'yuruyus_basi_insn': b118['b119_kesfi']['yuruyus_basi_insn'],
   'taban': b118['b119_kesfi']['taban'],
   'boyut': b118['b119_kesfi']['boyut'],
   'statik_crc': b118['b119_kesfi']['statik_crc'],
   'commit_denklem': b118['b119_kesfi']['commit_denklem'],
   'not': 'V429 testi — iki eksen kesin (yasa + denklem + zincir denklemi üçlü örtüşme)',
 },
 'uretici_tam_turetimi': {
   'talimat_sayisi_ozdes': f"{uretici['talimat_sayisi']['gap1']:,} = {uretici['talimat_sayisi']['gap2']:,}",
   'EIP_dizisi': f"%{uretici['T2_eip_dizisi']['oransal']}",
   'EDI_dizisi': f"%{uretici['T1_edi_dizisi']['oransal']}",
   'EBX_zinciri': f"%{uretici['T4_ebx_zinciri']['oransal']}",
   'tek_dinamik_girdi': 'adım 0 ECX = önceki commit crc (b117 0xc47251fc ↔ b118 0x66daaff7)',
   'veri_yolu': 'EAX %6,2 · ECX %7,1 · EDX %16,2 — 126 hesap penceresi',
   'vm_yigini_makinesi': {
     'yazma': '[EBP]=EDX @0x1055f45f/0x105d6303 · [EBP+4]=ECX @0x105da89a',
     'okuma': 'EDX=[ESP+EAX] @0x1055f44d (slot EAX-indeksli)',
     'akis': 'EAX=[EDI]+EDI+=4 — 1.418 sabit konum (0x105d13ad-0x10bcffff)',
   },
   'son_materializasyon': '7 olay: crc → [ESP+0x1c] okuma → crc → taban[EBP+4] → boyut → [ESP+0x3c] yükleyici → taban',
   'zincirleme': 'b118 crc (0x66daaff7) + boyut (0x353a) GAP-2 aritmetiğinde görünür',
   'sonuc': 'tanımlayıcı[n+1] = F(tanımlayıcı[n], sabit program) — bölge programı zincirleme üretilir',
 },
 'sing_dispatch': {
   'mekanizma': 'add edi,ecx → push edi; ret (0x1053b70b/c)',
   'talimat_seviyesi_kanit': '%100 — 0x106fb6d6: 82/82 · 0x1060afea: 83/83 · 0x1054763d: 77/77 · 0x10543449: 76/76 · 0x105ebafc: 76/76 (+4 site daha)',
   'kuyruk_semantigi': 'fetch→xor al,bl→baharatlama(dec?^0x48 neg not)→BL^=AL→[ESP+AL]=ECX(malzemeleştirici)→dword fetch→^EBX→not→+0x4fea55aa→neg→EBX^=ECX→add edi,ecx→push edi;ret',
   'cift_anahtar': 'BL (bayt, her fetch) + EBX (dword, her dispatch)',
   'edi_ikili_rol': 'dış-gövde imleç (add edi,1/4 · 581/578) ↔ kuyruk dispatch hedefi',
   'ebp_mod': '+5/dispatch (468/991)',
   'y366_duzeltme': 'kuyruk -2 kaydırması emergent — hesaplanmış atlamaların yapısal sonucu',
 },
 'crack': 'YOK',
}
json.dump(BULGULAR, open(f'{DL}/v428_kritik_bulgular.json', 'w'), indent=1,
          ensure_ascii=False)
print('v428_kritik_bulgular.json yazıldı')

# ---- 4) v428_tamamlanma_analizi.json ----
ANALIZ = {
 'tur': 'V428 tamamlanma analizi',
 'mob': {
   'onceki': 92.0, 'yeni': 93.0, 'artis': 1.0,
   'gerekce': [
     'b118 ÇİFT EKSEN KESİN (V428-1): denklem +0 · crc sıfır — YASA 118/118 · DENKLEM 38/38 · gövde 16.0000',
     'ZİNCİR DENKLEMİ: yürüyüş[n+1] = yürüyüş[n]+16×boyut[n]+5+39.494 — üç boşluk tam, konumlar kapalı zincir',
     'ÜRETİCİ TAM TÜRETİMİ (Y373): sabit program (EIP/EDI/EBX %100) · tek girdi commit crc · VM-yığını makinesi · 7-olay materializasyon · zincirleme kanıt',
     'ikili-katman determinizm çapası: 4 olay çapası + ham-iz 200.000/200.000 satır',
     'b119 keşfi üçlü örtüşme (yasa+denklem+zincir)',
   ],
 },
 'sing': {
   'onceki': 79.0, 'yeni': 80.5, 'artis': 1.5,
   'gerekce': [
     'hesaplanmış dispatch ÇÖZÜLDÜ (Y374): add edi,ecx; push edi; ret — talimat-seviyesi %100 kanıt',
     'kuyruk handler semantiği TAM: çift yuvarlanan anahtar (BL/EBX) + [ESP+AL] malzemeleştirici + 0x4fea55aa dword boru hattı',
     'EDI ikili rol çözüldü (imleç ↔ dispatch) · EBP +5/dispatch modu',
     'Y366 kuyruk-yorumu düzeltildi (emergent desen)',
   ],
 },
 'genel': {
   'onceki': 86.8, 'yeni': 88.0,
   'formul': 'MOB %60 + SING %40',
   'hesap': '93.0 × 0,6 + 80.5 × 0,4 = 88.00',
 },
 'crack': 'YOK — çatlak bulunmadı; kanıt disiplini sürüyor',
 'katman_etiketi': 'Katman 2 (TAM-RE) ölçümüdür; Katman 1 (akış anlaşılırlığı) tavan ~%99,9 (Y375)',
 'v429_onerileri': [
   'b119 testi — bütçe ≥101,1M; commit @#101.042.230 (denklem KESİN) · crc 0x1de9e7e4 (yasa KESİN) · zincir denklemi üçlü örtüşme',
   'üretici F fonksiyonunun 126 penceresinin satır-içi çözümü — crc→(taban,boyut) eşlemesinin kapalı formu (Y373 derinleştirme)',
   'SING dış-gövde handler semantiği (prolog sonrası uzunluk-sınıfı gövdeleri) — Y374 modelinin dış gövdeye uygulanması',
   'kampanya sürdürme — shard-0 (165/1303 kontrol-noktası, hit 0, beklenti ~3)',
   'orijinal dosya 15. tur (429 sürerse)',
 ],
}
json.dump(ANALIZ, open(f'{DL}/v428_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print('v428_tamamlanma_analizi.json yazıldı')

# ---- 5) DURUM_RAPORU_V428.md ----
RAPOR = f"""# DURUM RAPORU — V428 (2026-12-07)

## Turun Kanıtlanmış Başlıkları

### b118 ÇİFT EKSEN KESİN #2 + ZİNCİR DENKLEMİ (V428-1 / Y372)
v428u1 (bütçe 100,6M, iz #100,2M'den — 400.000 satır Δ≠1=0):
- commit @#100.506.091 — denklem farkı **+0 TAM** (baş + 16×boyut + 5)
- crc 0x66daaff7 — **sıfır fark** → **YASA 118/118 · DENKLEM 38/38**
- yürüyüş gövdesi: 218.016 talimat / 13.626 bayt = **16.0000 talimat/bayt**
- **YENİ ZİNCİR DENKLEMİ**: yürüyüş-başı[n+1] = yürüyüş-başı[n] +
  16×boyut[n] + 5 + **39.494** — üç ardışık boşluk tam (b116→b117→
  b118→b119); bölge konumları artık KAPALI ZİNCİR
- **İKİLİ-KATMAN DETERMİNİZM ÇAPASI** (ilk kez): 4 olay-günlüğü çapası
  (yazma/okuma/rdtsc/keylog önek birebir) + **ham iz örtüşmesi
  200.000/200.000 satır birebir** (v427u1.gz [100,2M-100,4M] ⊂ v428u1)

### ÜRETİCİ PROGRAMIN TAM TÜRETİMİ (V428-2 / Y373)
İz iki TAM üretici boşluğu içeriyordu; satır-satır karşılaştırma:
- **Program tamamen sabit**: talimat sayısı 39.494 = 39.494 · EIP
  dizisi %100 · EDI dizisi %100 · EBX/ESI/EDI/ESP/EBP %0,00 fark
- **Tek dinamik girdi**: adım 0 ECX = önceki bölgenin commit crc'si
  (0xc47251fc=b117 ↔ 0x66daaff7=b118)
- **Veri yolu dar**: EAX %6,2 · ECX %7,1 · EDX %16,2 fark — 126 kısa
  hesap penceresi
- **VM-yığını makinesi**: [EBP]=EDX · [EBP+4]=ECX · EDX=[ESP+EAX]
  (EAX-indeksli slot) · EAX=[EDI]+4 (1.418 sabit akış konumu)
- **Son materializasyon 7 olay**: crc → [ESP+0x1c] → crc →
  taban[EBP+4] → boyut → **[ESP+0x3c] yükleyici** → taban
- **Zincirleme kanıt**: b118 crc'si ve boyutu GAP-2 aritmetiğinde
  görünür → tanımlayıcı[n+1] = F(tanımlayıcı[n], sabit program)
- Y369 netleştirmesi: üretici SING dispatch'inden bağımsız düz-çizgi
  örtülü aritmetik (GAP içinde dispatch 0)

### SING HESAPLANMIŞ DISPATCH + KUYRUK SEMANTİĞİ (V428-4 / Y374)
- **Dispatch ÇÖZÜLDÜ**: `add edi,ecx → push edi; ret` — sonraki
  handler = EDI + şifre-çözülmüş dword; **statik tablo yok**
- **%100 talimat-seviyesi kanıt**: ΔEDI==ECX sitelerinde 82/82 ·
  83/83 · 77/77 · 76/76 · 76/76 · 67/67 · 61/61 (+4 site)
- **Kuyruk semantiği tam**: fetch → xor al,bl → baharatlama (dec?/
  ^0x48/neg/not) → **BL^=AL** → **[ESP+AL]=ECX (malzemeleştirici)**
  → dword fetch → ^EBX → not → +0x4fea55aa → neg → **EBX^=ECX** →
  add edi,ecx → push edi;ret
- **Çift yuvarlanan anahtar**: BL (bayt) + EBX (dword)
- **EDI ikili rol**: dış-gövde imleç (add edi,1/4) ↔ kuyruk dispatch
- **Y366 yorum düzeltmesi**: kuyruk kaydırması statik yapı değil —
  hesaplanmış atlamaların emergent deseni

### b119 KEŞFİ (V429 öngörüsü — üçlü örtüşme)
@#100.545.585 · taban 0x105bf081 · **31.040 bayt** · crc **0x1de9e7e4**
· commit @#101.042.230 (denklem) — yasa + denklem + zincir denklemi
üçlüsü örtüşüyor.

## Ölçüm Ekseni Ayrımı (Y375 — x1 sorusunun cevabı)
- V411'in %99,9+ sayıları **Katman 1** (akış anlaşılırlığı — tavan,
  V412'de de aynı); V412'nin %69,7'si **Katman 2** (TAM-RE, payload
  dahil ağırlıklı — o tur İLK ölçüldü). Düşüş değil, kapsam genişlemesi.
- Tek gerçek geri çekme V412 SING Katman 1 (99,5→99,3) — model
  düzeltmesi (dürüst ölçüm).

## Tamamlanma
MOB 92,0→**93,0** · SING 79,0→**80,5** · GENEL 86,8→**%88,0** · çatlak yok.

## Canlı Süreçler
- Kampanya shard-0: kontrol-noktası 165 birim tamam (son birim 87 dk —
  pahalı bölge), hit 0, beklenti ~3
- Orijinal dosya 14. tur: 9 deneme arka planda (~9,5 dk aralık)

## V429 Önerisi
1. b119 testi — bütçe ≥101,1M; commit @#101.042.230 · crc 0x1de9e7e4
2. Üretici F'nin 126 penceresinin kapalı-form çözümü (Y373 derinleştirme)
3. SING dış-gövde handler semantiği (Y374 modelinin dışsallaştırılması)
4. Kampanya sürdürme · 5. Orijinal dosya 15. tur

Teslim edilen dosyalar: DURUM_RAPORU_V428.md · v428_kritik_bulgular.json ·
v428_tamamlanma_analizi.json · Yontemler.md (Y372-Y375) · TotalGuided.md
"""
with open(f'{DL}/DURUM_RAPORU_V428.md', 'w', encoding='utf-8') as f:
    f.write(RAPOR)
print('DURUM_RAPORU_V428.md yazıldı')
