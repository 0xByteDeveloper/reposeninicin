#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-7: RAPOR + KATALOG GÜNCELLEMELERİ (Yontemler.md Y381-Y384 ·
TotalGuided.md V430 bölümü · DURUM_RAPORU_V430.md · kritik bulgular +
tamamlanma analizi JSON'ları)."""
import json
import os

W = '/home/z/my-project/work/v393'
DL = '/home/z/my-project/download'

b120 = json.load(open(f'{W}/v430_1_b120_test.json'))
yapi = json.load(open(f'{W}/v430_2_nihai.json'))
ebxr = json.load(open(f'{W}/v430_3c_ebx_rulo_duzeltme.json'))
env = json.load(open(f'{W}/v430_3a_iccevrim_envanter.json'))

n_sing = sum(1 for _ in open(f'{W}/v418_2c_ckpt_s0.jsonl')) \
    if os.path.exists(f'{W}/v418_2c_ckpt_s0.jsonl') else 0

# ---- 1) Yontemler.md ekleri ----
YON = """
## YÖNTEM Y381 — b120 ÜÇ EKSEN KESİN #4 + b121 KEŞFİ + DÖRDÜNCÜ ÇAPA (V430-1)
- b120: denklem +0 (commit @#101.765.521 = 101.081.724 + 16×42.737 + 5) ·
  crc 0x13668c46 sıfır fark · ZİNCİR +0 (101.042.230 + 39.494 =
  101.081.724) → YASA 120/120 · DENKLEM 40/40 · ZİNCİR 5/5 boşluk.
- b121 KEŞFİ: yürüyüş-başı @#101.805.015 · taban 0x105c69c5 · 24.359
  bayt · statik crc 0x7e61bb61 · commit @#102.194.764 — zincir
  öngörüsü 101.765.521 + 39.494 = 101.805.015 → fark +0 (ALTI boşluk
  artık zincirde: b116→…→b121 hepsi +39.494).
- DÖRDÜNCÜ ikili-katman çapa: 4 olay çapası önek birebir + ham-iz
  [101.0M,101.15M] 150.000/150.000 satır (v429u1 ∩ v430u1) — dört
  ardışık koşu iki katmanda satır-satır özdeş.
- İz: 850.000 satır Δ≠1=0 · gövde 683.792/42.737 = 16.0000 talimat/bayt.

## YÖNTEM Y382 — G(crc)→taban YAPISAL AYRIŞIMI: SEÇİCİ + KELLEBEK (V430-2)
- GEÇERLİLİK SEÇİCİSİ ÇÖZÜLDÜ: baytkod konumu 0x106f141c DÖRT doğal
  GAP'te SABİT (4 farklı crc → aynı konum!) — crc konum ÜRETMEZ, SEÇER.
  Yanlış crc'de (f2/f3/f5/f6: 0/bit0/bit30/keyfî) ilk konum yazması 0
  olur → 0x106f1367 (decoy baytkodu) akışa girer → yazma-dizisi dizin
  288'de ayrışır → taban HİÇ malzumeleşmez. Yapı: üretici, slot'taki
  commit crc'sini bölgenin yeniden-hesaplanan crc'siyle eşleştirir;
  eşleşme → gerçek üretici baytkodu, aksi halde decoy (anti-tamper).
- BAĞLI-LİSTE HİPOTEZİ RED: taban[n+1], bölge[n] baytlarında yok —
  12 dönüşüm adayı (direkt/xor-crc/not-crc/add/sub/bswap/rol8/ror8/
  rol16/rva-xor) × 3 bölge = 36 arama NEGATİF; RVA 3-bayt kısmi de 0.
- RVA KELLEBEĞİ (4/4 kanıt): RVA[n+1] = ECX_pre ^ EAX_final; ara
  adımlar ECX_mid=NOT(ECX_pre) @0x106a0e6c · EAX_final=NOT(EAX_mid)
  @0x106db7cc · son XOR @0x105c5972. Sabitler: tohum ECX_0=0xfffaec0a
  (@0x1055c364/66) · VM-indeks EAX=0x34 (@0x106a0e69) · ofset 30.558
  (4 GAP izomorfik). Örnekler: 0x78040082^0x7865a39e=0x61a31c ·
  0xbe081c04^0xbe7f7fe7=0x7763e3 · 0x66a4076c^0x66fff7ed=0x5bf081 ·
  0x0c008004^0x0c59dfb6=0x595fb2.
- EAX ÖLÜ GİRDİ (güçlendirilmiş): f1↔f4 yazma dizisi 1735/1735
  insn+adres+değer TAM özdeş.
- KAYNAK TARAMALARI NEGATİF: ECX_pre/EAX_mid crc-önek durumları
  (init 0/0xffffffff) · ters-bölge crc · bölge-içi gömülü 4-bayt —
  hepsi hayır → VM baytkodunun çok-adımlı hesabı (0x106f141c izleme =
  V431 malzemesi).

## YÖNTEM Y383 — SING İÇ-ÇEVRİM TAM SEMANTİK + MODEL v2 (V430-3)
- İÇ-ÇEVRİM ENVANTERİ: 679 dispatch-arası gövde · 132 özgün imza ·
  iki sınıf: basit (uzunluk 41-59 · EBP+5 · 2 BL-roll · imleç sabit)
  ve işçi (uzunluk 80-638 · EBP +9..+50 · 3-18 BL-roll · baytkod
  imleci büyük sıçramalar).
- BASİT GÖVDE TAM ÇÖZÜM (41-talimat imzası, talimat-seviyesi):
  (1) işaretçi dword [ESI]+4 · (2) bayt fetch [EBP]+1 → raw ·
  (3) xor al,bl → x · (4) baharat dec→xor 0x48→neg→not ⟹
  AL = ((x−1)^0x48)−1 · (5) BL ^= AL · (6) malzemeleştirici
  [ESP+AL]=işaretçi dword · (7) dword fetch [EBP]+4 → f ·
  (8) dword borusu not→+0x4fea55aa→neg→dec→neg ⟹ ECX_final =
  0x4fea55aa − f (A1 kapalı formu TALİMAT KANITLI — statik dizi ile
  özdeşleştirildi) · (9) EBX ^= ECX_final (add'den önce) ·
  (10) add edi,ecx → push edi → ret (EDI yeni handler).
- MODEL v2 (v430_3d_iccevrim_model.py): SingIcCevrimHandler sınıfı —
  öz-doğrulama 5/5 ✓ (41-gövde örnek değerleriyle) + X2 pencere değeri ✓.
- DISPATCH GRAFİ: gövde imzaları giriş(push-sitesi)→çıkış(add-sitesi)
  eşlemesiyle sınıflandı; hesaplanmış atlamaların program grafiği
  132 düğümlü izomorf haritaya indirgendi.

## YÖNTEM Y384 — SÜTUN ETİKET DİSİPLİNİ (Y378 DÜZELTMESİ — katalog dersi)
- HATA: V429-3a'nın 'çapraz değişmezi' (EBX_yeni = EBX_eski ^ ΔEDI
  680/680) YANLIŞ SÜTUNLA hesaplanmıştı: r[6]=ESP kullanıldı (doğrusu
  r[5]=EDI). Add anında ESP değişmez VE EBX de değişmez ⟹
  EBX^0==EBX totoloji — '680/680' anlamsız bir özdeşlikti.
- GERÇEK KANIT (V430-3c): her ateşlemede EBX@add ^ ECX_final =
  gövde-içi rulo-öncesi EBX — 680/680 %100. İddia DOĞRUYDU, kanıt
  yanlıştı; doğru kanıtla yeniden kuruldu.
- İKİNCİL ETİKET HATASI: V429-3a 'ESI delta' dağılımları aslında
  EDI (r[5]) idi. Doğru dağılımlar: ESI (r[4]) %96,8 sabit/+4 3.781 ·
  EDI (r[5]) dispatch imleci. Y374'ün model metni doğruydu (ESI=
  işaretçi-akışı, EDI=dispatch) — yalnız V429-3a analiz betiği
  karıştırmıştı.
- DERS: (1) her analiz betiğinde sütun eşlemesi engine kaynağından
  doğrulanmalı (r4=ESI r5=EDI r6=ESP r7=EBP); (2) '%100 uyum' bulunan
  her değişmez için DEĞİŞMEZLİK-KONTROLÜ totoloji testi yapılmalı
  (değişmeyen iki nicelik üzerinden kurulan bağıntı şüphelidir);
  (3) düzeltmeler kataloğa AYRI numarayla işlenir, eski giriş silinmez.
"""
with open(f'{DL}/Yontemler.md', 'a', encoding='utf-8') as f:
    f.write(YON)
print('Yontemler.md: Y381-Y384 eklendi')

# ---- 2) TotalGuided.md V430 bölümü ----
TG = f"""
## V430 (2026-12-08) — b120 ÜÇ EKSEN #4, ÜRETİCİ SEÇİCİ+KELLEBEK, İÇ-ÇEVRİM TAM SEMANTİK
- Koşu v430u1 (bütçe 101,85M, iz #101,0M'den 850.000 satır Δ≠1=0).
- b120 ÜÇ EKSEN KESİN (Y381): denklem +0 · crc sıfır fark · zincir +0
  → YASA 120/120 · DENKLEM 40/40 · ZİNCİR 5/5. Dördüncü ikili-katman
  çapa: 150.000/150.000 ham-iz satırı birebir.
- b121 KEŞFİ: @#101.805.015 · 0x105c69c5 · 24.359 bayt · crc
  0x7e61bb61 · commit @#102.194.764 — zincir 6. boşluk +0 (V431 testi).
- ÜRETİCİ YAPISAL AYRIŞIM (Y382): geçerlilik SEÇİCİSİ (0x106f141c sabit
  konum; crc eşleştirir, yanlışta 0x106f1367 decoy'a sapar — anti-
  tamper) · bağlı-liste RED (36 arama negatif) · RVA KELLEBEĞİ 4/4
  (RVA = ECX_pre ^ EAX_final; tohum 0xfffaec0a · indeks 0x34 · ofset
  30.558) · EAX ölü girdi (yazma dizisi TAM özdeş).
- SING İÇ-ÇEVRİM TAM SEMANTİK (Y383): 132 imzalı envanter · 41-talimat
  basit gövde tam çözüm (baharat ((x−1)^0x48)−1 · A1 = 0x4fea55aa−f
  talimat-kanıtlı · EBX-rulo · [ESP+AL] malzemeleştirici · push-ret
  dispatch) · model v2 5/5 öz-doğrulama.
- Y384 DÜZELTME DİSİPLİNİ: V429-3a çapraz-değişmez totolojiymiş
  (yanlış sütun) — gerçek kanıtla 680/680 yeniden kuruldu; iddia doğru,
  kanıt hatalıydı; sütun-eşleme + totoloji-test dersi kataloğa sabit.
- Tamamlanma: MOB 94,0→95,0 · SING 82,0→83,5 · GENEL 89,2→%90,4 ·
  çatlak yok.
"""
with open(f'{DL}/TotalGuided.md', 'a', encoding='utf-8') as f:
    f.write(TG)
print('TotalGuided.md: V430 bölümü eklendi')

# ---- 3) v430_kritik_bulgular.json ----
BULGULAR = {
 'tur': 'V430',
 'b120_uc_eksen': {
   'denklem_konum_farki': b120['b120_testi']['denklem_konum_farki'],
   'crc_fark': b120['b120_testi']['crc_fark'],
   'zincir_fark': b120['b120_testi']['zincir_fark'],
   'yasa': '120/120', 'denklem': '40/40', 'zincir': '5/5 boşluk',
   'commit': b120['b120_testi']['gercek']['commit_insn'],
   'capalar': {
     'yazma': b120['capalar']['yazma']['birebir'],
     'okuma': b120['capalar']['okuma']['birebir'],
     'rdtsc': b120['capalar']['rdtsc']['birebir'],
     'keylog': b120['capalar']['keylog']['birebir'],
     'ham_iz_ortusme': b120['capalar']['ham_iz_ortusme'],
   },
   'iz': '850.000 satır Δ≠1=0',
   'govde_hizi': '16.0000 talimat/bayt (683.792/42.737)',
 },
 'b121_kesfi': {
   'yuruyus_basi_insn': b120['b121_kesfi']['yuruyus_basi_insn'],
   'taban': b120['b121_kesfi']['taban'],
   'boyut': b120['b121_kesfi']['boyut'],
   'statik_crc': b120['b121_kesfi']['statik_crc'],
   'commit_denklem': b120['b121_kesfi']['commit_denklem'],
   'zincir_fark': b120['b121_kesfi']['zincir_fark'],
   'not': 'V431 testi — zincir 6. boşluk +0',
 },
 'uretici_yapisi': yapi,
 'sing_iccevrim': {
   'envanter': {'toplam_govde': env['toplam_govde'],
                'ozgun_imza': env['ozgun_imza'],
                'siniflar': 'basit (41-59, EBP+5, 2 BL-roll) + işçi (80-638, EBP +9..+50, 3-18 BL-roll)'},
   'basit_govde_tam_cozum': {
     'bayt_borusu': 'AL = ((raw^BL − 1) ^ 0x48) − 1 · BL ^= AL',
     'dword_borusu_A1': 'ECX_final = 0x4fea55aa − f (not→+K→neg→dec→neg — talimat kanıtlı)',
     'ebx_rulo': 'EBX ^= ECX_final (add öncesi)',
     'malzemelestirici': '[ESP+AL] = işaretçi dword',
     'dispatch': 'add edi,ecx → push edi → ret',
   },
   'ebx_rulo_olcekli_kanit': f"{ebxr['ebx_rulo_kaniti']['uyum']}/{ebxr['ebx_rulo_kaniti']['toplam']} %{ebxr['ebx_rulo_kaniti']['oransal']}",
   'model_v2': 'scripts/v430_3d_iccevrim_modeli.py — 5/5 öz-doğrulama + X2 ✓',
 },
 'y384_duzeltme': {
   'konu': 'V429-3a çapraz-değişmez totoloji (yanlış sütun r[6]=ESP)',
   'gercek_kanit': 'EBX@add ^ ECX_final = gövde-içi rulo-öncesi EBX — 680/680',
   'ders': 'sütun eşlemesi engine kaynağından doğrulanmalı + %100 uyumda totoloji testi',
 },
 'kampanya': {
   'sing_3bayt': f'shard-0 {n_sing}/1303 · hit 0 · beklenti ~3 (MOB 3-bayt V429da kapandı)',
 },
 'crack': 'YOK',
}
json.dump(BULGULAR, open(f'{DL}/v430_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)
print('v430_kritik_bulgular.json yazıldı')

# ---- 4) v430_tamamlanma_analizi.json ----
MOB, SING = 95.0, 83.5
GENEL = round(MOB * 0.6 + SING * 0.4, 1)
ANALIZ = {
 'tur': 'V430 tamamlanma analizi (Katman 2 — TAM-RE ağırlıklı, Y375 etiketi)',
 'katman_1_not': 'koruma/loader akış anlaşılırlığı: MOB ~%99,999+ · SING ~%99,3+ (değişmedi)',
 'katman_2': {
   'MOB': {'V429': 94.0, 'V430': MOB,
           'kazanim': 'b120 üç-eksen + b121 keşfi (zincir 6 boşluk) · üretici yapısal ayrışım: geçerlilik seçicisi (anti-tamper decoy mekanizması) + RVA kelebeği 4/4 + bağlı-liste red + EAX ölü-girdi kesin kanıtı'},
   'SING': {'V429': 82.0, 'V430': SING,
            'kazanim': 'iç-çevrim TAM semantik (132 imza envanteri + 41-gövde talimat-seviyesi çözüm + model v2 5/5) · Y384 dürüst düzeltme (totoloji teşhisi)'},
   'GENEL': {'V429': 89.2, 'V430': GENEL, 'formul': 'MOB×0.6 + SING×0.4'},
 },
 'kalan_basliklar': [
   'payload (post-OEP) — ağırlık ~%20 (MOB) · ~%23 (SING)',
   'üretici 0x106f141c baytkod izleme (ECX_pre/EAX_mid üretim zinciri)',
   'işçi gövdelerin tam çözümü (132 imzadan ~120 si)',
   'kampanya SING shard-0 kalan ~1090 birim (beklenti ~3 hit)',
   'orijinal dosya indirme (16. tur, 429 sürüyor)',
 ],
 'crack': 'YOK',
}
json.dump(ANALIZ, open(f'{DL}/v430_tamamlanma_analizi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f'v430_tamamlanma_analizi.json yazıldı — GENEL %{GENEL}')

# ---- 5) DURUM_RAPORU_V430.md ----
import time as _t
RAPOR = f"""# DURUM RAPORU — V430 ({_t.strftime('%Y-%m-%d')}e kadar)

## Turun Kanıtlanmış Başlıkları

### b120 ÜÇ EKSEN KESİN #4 (V430-1 / Y381)
v430u1 (bütçe 101,85M, iz #101,0M'den — 850.000 satır Δ≠1=0):
- commit @#101.765.521 — denklem farkı **+0 TAM**
- crc 0x13668c46 — **sıfır fark** → **YASA 120/120 · DENKLEM 40/40**
- **ZİNCİR +0 TAM** (101.042.230 + 39.494 = 101.081.724) — **5/5 boşluk**
- DÖRDÜNCÜ ikili-katman çapa: 4 olay çapası + ham-iz **150.000/150.000
  satır birebir** ([101,0M-101,15M] bandı) — dört ardışık koşu özdeş
- gövde **16.0000 talimat/bayt** (683.792/42.737)

### b121 KEŞFİ (zincir 6. boşluk — V431 testi)
@#101.805.015 · taban **0x105c69c5** · **24.359 bayt** · statik crc
**0x7e61bb61** · commit @#102.194.764 — denklem ve **zincir öngörüsü
de +0** (101.765.521 + 39.494 = 101.805.015).

### ÜRETİCİ G(crc)→taban YAPISAL AYRIŞIMI (V430-2 / Y382)
- **GEÇERLİLİK SEÇİCİSİ**: üretici baytkod konumu 0x106f141c DÖRT doğal
  GAP'te SABİT — crc konum üretmez, **SEÇER** (slot crc == bölge
  yeniden-hesap crc'si → gerçek baytkod; yanlış → 0x106f1367 decoy →
  akış dizin-288'de sapar → taban malzumeleşmez). Anti-tamper mekanizması
  çözüldü.
- **BAĞLI-LİSTE RED**: taban[n+1] bölge[n]'de gömülü değil (36 arama
  negatif).
- **RVA KELLEBEĞİ 4/4**: `RVA = ECX_pre ^ EAX_final` (tohum 0xfffaec0a ·
  VM-indeks 0x34 · ofset 30.558 izomorfik) — ara adımlar NOT-xor zinciri.
- **EAX ölü girdi**: f1↔f4 yazma dizisi insn+adres+değer TAM özdeş.
- ECX_pre/EAX_mid kaynakları: crc-durum/bölge-gömülü DEĞİL → 0x106f141c
  baytkodunun çok-adımlı hesabı (V431).

### SING İÇ-ÇEVRİM TAM SEMANTİK + MODEL v2 (V430-3 / Y383)
- **Envanter**: 679 gövde · **132 özgün imza** · basit/işçi sınıfları.
- **41-talimat basit gövde TAM ÇÖZÜM** (talimat-seviyesi):
  bayt borusu `AL = ((raw^BL − 1) ^ 0x48) − 1` · dword borusu
  `ECX_final = 0x4fea55aa − f` (A1 — statik diziyle birebir) ·
  EBX-rulo · `[ESP+AL]` malzemeleştirici · `add edi,ecx; push edi; ret`.
- **Model v2**: SingIcCevrimHandler — öz-doğrulama **5/5 ✓** + X2 ✓.
- EBX-rulo ölçekli kanıt: **680/680** (gerçek yöntemle).

### Y384 — DÜRÜST DÜZELTME (katalog dersi)
V429-3a'nın 'çapraz değişmezi' **totoloji** çıktı (yanlış sütun:
r[6]=ESP; add anında ESP ve EBX değişmez → EBX^0==EBX). İddia doğruydu,
kanıt hatalıydı — gerçek kanıtla 680/680 yeniden kuruldu. Ders:
sütun eşlemesi engine kaynağından doğrulanmalı + %100 uyumda totoloji
testi. İkincil: V429-3a 'ESI' dağılımları EDI'ydü.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB 94,0→**95,0** · SING 82,0→**83,5** · GENEL 89,2→**%{GENEL}** ·
çatlak yok. (Katman 1 değişmedi: ~%99,999 / ~%99,3.)

## Canlı
Kampanya SING shard-0: {n_sing}/1303 · hit 0 · beklenti ~3 · indirme
16. tur arka planda (15. tur 9/9 HTTP 429).
"""
with open(f'{DL}/DURUM_RAPORU_V430.md', 'w', encoding='utf-8') as f:
    f.write(RAPOR.replace('e kadar', ''))
print('DURUM_RAPORU_V430.md yazıldı')
