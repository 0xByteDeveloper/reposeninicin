#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-7: RAPOR + KATALOG GÜNCELLEMELERİ (Yontemler.md Y376-Y380 ·
TotalGuided.md V429 bölümü · DURUM_RAPORU_V429.md · kritik bulgular +
tamamlanma analizi JSON'ları)."""
import json
import os

W = '/home/z/my-project/work/v393'
DL = '/home/z/my-project/download'

b119 = json.load(open(f'{W}/v429_1_b119_test.json'))
gap3 = json.load(open(f'{W}/v429_2h_gap3.json'))
degismez = json.load(open(f'{W}/v429_3a_degismezler.json'))
varyant = json.load(open(f'{W}/v429_3g_varyant_final.json'))
fornek = json.load(open(f'{W}/v429_2g_f_ornekler.json'))
f2f3 = json.load(open(f'{W}/v429_2h_f2f3_farklar.json'))

# ---- kampanya durumu ----
CKP = f'{W}/v417_1a_ckpt_s0.jsonl'
SING_CKP = f'{W}/v418_2c_ckpt_s0.jsonl'
n_mob = sum(1 for _ in open(CKP)) if os.path.exists(CKP) else 0
n_sing = sum(1 for _ in open(SING_CKP)) if os.path.exists(SING_CKP) else 0

# ---- f-örnek tablosu (REGPIN) ----
def f_satirlar():
    out = []
    for o in fornek:
        if not o['tag'].startswith('v429f'):
            continue
        m = o.get('malzeme', {})
        b = m.get('boyut', {}).get('deger', '—')
        c = m.get('crc', {}).get('deger', '—')
        t = m.get('taban', {}).get('deger', '—')
        out.append(f"| {o['tag']} | 0x{o['eax']:x} | 0x{o['ecx']:x} | "
                   f"{b} | {c} | {t} | {o['yazma_sayisi']} |")
    return '\n'.join(out)

f1_dogru = any(o['tag'] == 'v429f1' and
               o.get('malzeme', {}).get('taban', {}).get('deger') == '0x107763e3'
               for o in fornek)

# ---- 1) Yontemler.md ekleri ----
YON = f"""
## YÖNTEM Y376 — b119 ÜÇ EKSEN KESİN + b120 KEŞFİ + ÜÇÜNCÜ İKİLİ-KATMAN ÇAPA (V429-1)
- b119: denklem konum farkı +0 (commit @#101.042.230 = 100.545.585 +
  16×31.040 + 5) · crc 0x1de9e7e4 sıfır fark · ZİNCİR fark +0
  (100.506.091 + 39.494 = 100.545.585) — ÜÇ eksen de kesin (ilk kez
  üçlü). YASA 119/119 · DENKLEM 39/39 · ZİNCİR 4/4 boşluk.
- b120 KEŞFİ (üçlü öngörü, V430 testi): yürüyüş-başı @#101.081.724 ·
  taban 0x10595fb2 · 42.737 bayt · statik crc 0x13668c46 · commit
  @#101.765.521 (denklem +0) · zincir öngörüsü 101.042.230 + 39.494
  = 101.081.724 → fark +0 (BEŞİNCİ boşluk da tam — zincir 5/5).
- ÜÇÜNCÜ ikili-katman determinizm çapası: 4 olay-günlüğü çapası önek
  birebir + ham-iz örtüşmesi [100.5M,100.6M] bandı 100.000/100.000
  satır (v428u1.gz ∩ v429u1). Üç ardışık koşu, iki katmanda satır-satır
  özdeş.
- İz: 650.000 satır Δ≠1=0 · gövde 496.640/31.040 = 16.0000 talimat/bayt.
- GAP-3 malzeme kanıtı (V429-2 çapraz): b120 üç bileşeni de GAP-3
  malzeme sitelerinde (boyut@satır 34.051 eip 0x1059f407 · crc@35.750
  0x106db47f · taban@39.223 0x105da89a) ECX'te birebir göründü — iz
  düzeyinde bağımsız doğrulama.

## YÖNTEM Y377 — ÜRETİCİ F'İN GİRDİ KANALI + AMPİRİK TERSİNE ÇEVİRME (V429-2)
- GİRDİ KANALI ÇÖZÜLDÜ (iki eksenli test): boşluğa iki yazmaç farklı
  girer — ECX = önceki bölgenin commit crc'si · EAX = bölge
  son-işaretçisi = taban[n] + boyut[n] (4/4 doğal örnekte TAM:
  b116 0x10b9262f+0x1398c=0x10ba5fbb · b117 0x1061a31c+0xacdf=0x10624ffb
  · b118 0x107763e3+0x353a=0x1077991d · b119 0x105bf081+0x7940=0x105c69c1).
  ANCAK v429f4 (EAX +0x20 kaydırılmış, doğal crc) b118'i YİNE birebir
  üretti → **EAX çıktıya ETKİSİZ; tek ETKİN dinamik girdi ECX=crc[n]**
  (V428-2'nin 'tek girdi' özgün iddiası ampirik sağlandı).
- REGPIN AMPİRİK KANALI (motor eklentisi, varsayılan kapalı, prob 4/4
  ile soy-korunmuş): V373_REGPIN='REG@insn=deger' — b117 commit satırı
  (#100.248.576) EAX/ECX sabitlenerek F(x) herhangi bir girdiyle
  ölçülebilir. KONTROL KOŞUSU (v429f1: doğal girdiler) b118
  tanımlayıcısını BİREBİR yeniden üretti (0x353a · 0x66daaff7 ·
  0x107763e3) — pin kanalı sadık, (EAX,ECX) tek dinamik girdi çifti
  KANITLANDI.
- STATİK/DİNAMİK AYRIŞIM (yeni): yanlış crc girdilerinde (v429f2:
  ECX=0 · f3: bit0 · f5: bit30) boyut (0x353a) ve crc (0x66daaff7)
  YİNE malzemeleşiyor — bunlar girdi-bağımsız STATİK (bölge öz-imzası,
  Y361 yasasıyla tutarlı). Girdiye bağımlı olan tek bileşen TABAN
  hesabı; her yanlış crc'de taban malzeme yazması hiç gerçekleşmiyor
  (geçerlilik kapısı — crc bit-uzayında genel) — F'in dinamik
  çekirdeği G(crc[n]) → taban[n+1].
- f2↔f3 yapısı: adres dizisi 1733/1733 özdeş (program aynı) · yalnız
  38 yazmanın DEĞERİ farklı — girdi crc aritmetikte işleniyor ama taban
  geçersiz çıkıyor. Doğal boşluklarda 323 değer-farklı yazma (tam
  hesap çalışır) · yanlış girdide erken sapma.
- DERS (çıkarım disiplini): sabit-DİZİN çıkarımı program akışı
  saparsa yanlış yazmayı okur (f2/f3'te 1733≠1736 yazma — ilk
  okumam 'yaban çıktılar' raporladı). Doğru yöntem: malzeme
  SİTELERİNE (EIP) göre çapalama. Bu ders kataloğa sabitlendi.
- Bellek-izomorfizmi (doğal GAP-1↔GAP-2): 1.736/1.736 yazma ·
  1.671/1.671 okuma · adres dizileri %100 · 323 değer-farklı yazma ·
  çıkış malzeme dizinleri 1492 (boyut) / 1566 (crc) / 1726 (taban) —
  hepsi yuva 0x2f7b58'e.
- NOT(crc) erken adım: ~crc ilk 100 satır içinde üretiliyor (0x3b8dae03
  GAP-1'de görüldü); girdi crc'nin 22 birebir kopyası belleğe yazılıyor.

## YÖNTEM Y378 — SING DIŞ-GÖVDE KAPALI FORMLARI + DIŞSALLAŞTIRILMIŞ MODEL (V429-3)
- ÇAPRAZ DEĞİŞMEZ (iz-genel): EBX_yeni = EBX_eski ^ (EDI_yeni −
  EDI_eski) — 680/680 %100 (9 add-site, 1,65M satırlık SING izinin
  tamamı). Dispatch eden ECX_final aynı zamanda EBX anahtarını
  yuvarlıyor — Y374'ün iki ayrı kanıtı tek denklemde birleşti.
- DWORD BORUSU TAM KAPALI FORM (iki varyant, site-mükemmel-eşlemeli):
  A1 (7 site, 552 ateşleme): ECX_final = 0x4fea55aa − fetched
  (statik dizi not→add K→neg→dec→neg; net −f+K).
  X2 (2 site — 0x10b6283d/0x10b79f82, 128 ateşleme):
  ECX_final = (ror17(−fetched) − 1) ^ 0x271E77E2
  (neg→ror17→dec→xor sabit).
  680/680 çözüldü — dağılım %81,2 / %18,8, site×varyant ikili haritası
  kusursuz (her site tek varyant kullanıyor).
- BAYT BORUSU KAPALI FORM (pencere kanıtı #139765265): AL_final =
  ((raw ^ BL_eski) ^ 0x48) − 1 · BL_yeni = BL_eski ^ AL_final —
  statik dizi dec→xor 0x48→neg→not (net (x^0x48)−1). Baharatlama
  sabitleri site-spesifik (0x48 bu handler; 0x80/0x3c ailesi Y374).
- DIŞSALLAŞTIRILMIŞ MODEL: scripts/v429_3h_sing_disgovde_modeli.py —
  SingDisGovdeModeli sınıfı (çift-yuvarlanan anahtar BL/EBX ·
  [ESP+AL] malzemeleştirici · iki dword varyantı · bayt borusu) +
  öz-doğrulama (pencere değerleriyle 4/4 ✓). Y374'ün betimsel modeli
  ÇALIŞIR koda dönüştü — dış-gövde artık izden bağımsız simüle
  edilebilir.
- Y374 güncellemesi: 'xor ecx,ebx → not → +K → neg → dec?' boru
  tanımı VARYANTLARMIIŞ: A1'de xor YOK (EBX yalız son yuvarlamada),
  X2'de ror17+xor-sabit var. Model iki varyantla kesinleşti.

## YÖNTEM Y379 — MOB 3-BAYT KAMPANYASI KAPANDI (negatif sonuç) + SING SÜRÜYOR (V429-4)
- MOB 3-bayt kesin tarama (v417_1a, 100-bayt uzay [0x10615b67,
  0x10615bca], hedef k=0x79d9bb98, iniş-budalı Y293 modeli):
  shard-0 165/165 + shard-1 165/165 TAMAM · HIT 0 (lane 4,6e10 +
  5,1e10). SONUÇ: bu uzayda 3-bayt yama crack'e ulaşmıyor — crack
  ya daha çok bayt ya başka uzayda. Negatif sonuç kataloglandı.
- SING 3-bayt kampanyası (v418_2c, 2.606-bayt atfüzyon uzayı, hedef
  k=0x0702c7c1, beklenti ~3 hit): shard-0 206/1303'ten sürüyor —
  v429 koşusunda 211+ birime ulaşıldı, hit 0.
- v414k1 iz dosyası geri-dönüşümde silinmişti: DETERMİNİSTİK YENİDEN
  ÜRETİM (bütçe 128,07M, iz #128,05M'den) — MessageBoxW olayı
  @#128.141.565 birebir (arşiv v414k1_ozet ile), koşu 128.178.817
  talimat birebir. Kampanya motoru (boru hattı 360/360 adım
  doğrulanmış) yeniden üretimden besleniyor — determinizm disiplini
  arşiv silsilesinin yerini tuttu.

## YÖNTEM Y380 — KURTARMA #3 + MOTOR GENİŞLETMESİ (V429-0)
- Sandbx geri-dönüşümü #3: pip modülleri (unicorn/capstone/pefile) +
  paketli DLL + yerel izler silindi. Kurtarma zinciri: v427_0b modül
  zinciri (3 çekirdek modül repo'dan blob-sha doğrulamalı) · pip
  yeniden kurulum · PARTIAL_REVERSED/orijinal/metin2-mobware-v3.dll
  blob indirme (git blob sha 26b4a3b6 ✓) · motor probu 4/4 (34.695
  yazma · 32.900 okuma · 30 rdtsc · 28.067 keylog birebir).
- MOTOR GENİŞLETMESİ: V373_REGPIN (REG@insn=deger) —REGPIN boşsa
  sıfır davranış değişikliği (prob 4/4 ile doğrulandı). Deney
  kanalları motor çekirdeğini değiştirmeden eklenir (Y368 deseninin
  sürümü).
"""
with open(f'{DL}/Yontemler.md', 'a', encoding='utf-8') as f:
    f.write(YON)
print('Yontemler.md: Y376-Y380 eklendi')

# ---- 2) TotalGuided.md V429 bölümü ----
TG = f"""
## V429 (2026-12-07/08) — b119 ÜÇ EKSEN KESİN, ÜRETİCİ F GİRDİ KANALI, SING DIŞ-GÖVDE KAPALI FORM
- Kurtarma #3 (Y380): pip modülleri + paketli DLL + izler silindi →
  modül zinciri + blob indirme + v414k1 deterministik yeniden üretim
  (MessageBoxW @#128.141.565 birebir) · motor probu 4/4.
- Koşu v429u1 (bütçe 101,15M, iz #100,5M'den 650.000 satır Δ≠1=0).
- b119 ÜÇ EKSEN KESİN (Y376): denklem +0 · crc sıfır fark · zincir +0
  → YASA 119/119 · DENKLEM 39/39 · ZİNCİR 4/4. Üçüncü ikili-katman
  çapa: 100.000/100.000 ham-iz satırı birebir.
- b120 KEŞFİ: @#101.081.724 · 0x10595fb2 · 42.737 bayt · crc
  0x13668c46 · commit @#101.765.521 — denklem + zincir + yasa üçlüsü
  (V430 testi).
- ÜRETİCİ F (Y377): girdi kanalı (ECX=crc[n], EAX=taban[n]+boyut[n]
  4/4) · REGPIN ampirik kanalı (kontrol koşusu b118'i birebir üretti)
  · statik/dinamik ayrışım (boyut+crc girdi-bağımsız, TABAN dinamik
  çekirdek; yanlış crc → taban malzemeleşmiyor, 38 yazmalık erken
  sapma) · bellek izomorfizmi 1.736/1.736.
- SING DIŞ-GÖVDE (Y378): çapraz değişmez 680/680 (EBX^ΔEDI) · A1
  varyantı 0x4fea55aa−fetched (7 site/552) · X2 varyantı
  (ror17(−f)−1)^0x271E77E2 (2 site/128) · bayt borusu
  ((raw^BL)^0x48)−1 · dışsallaştırılmış model modülü 4/4 öz-doğrulama.
- MOB 3-bayt kampanyası KAPANDI: 2×165 birim, hit 0 (negatif sonuç).
  SING kampanyası 206→211+/1303, hit 0.
- Tamamlanma: MOB 93,0→94,0 · SING 80,5→82,0 · GENEL 88,0→%89,2 ·
  çatlak yok.
"""
with open(f'{DL}/TotalGuided.md', 'a', encoding='utf-8') as f:
    f.write(TG)
print('TotalGuided.md: V429 bölümü eklendi')

# ---- 3) v429_kritik_bulgular.json ----
BULGULAR = {
 'tur': 'V429',
 'b119_uc_eksen': {
   'denklem_konum_farki': b119['b119_testi']['denklem_konum_farki'],
   'crc_fark': b119['b119_testi']['crc_fark'],
   'zincir_fark': b119['b119_testi']['zincir_fark'],
   'yasa': '119/119',
   'denklem': '39/39',
   'zincir': '4/4 boşluk (b116→b117→b118→b119)',
   'commit': b119['b119_testi']['gercek']['commit_insn'],
   'capalar': {
     'yazma': b119['capalar']['yazma']['birebir'],
     'okuma': b119['capalar']['okuma']['birebir'],
     'rdtsc': b119['capalar']['rdtsc']['birebir'],
     'keylog': b119['capalar']['keylog']['birebir'],
     'ham_iz_ortusme': b119['capalar']['ham_iz_ortusme'],
   },
   'iz': '650.000 satır Δ≠1=0',
   'govde_hizi': '16.0000 talimat/bayt (496.640/31.040)',
 },
 'b120_kesfi': {
   'yuruyus_basi_insn': b119['b120_kesfi']['yuruyus_basi_insn'],
   'taban': b119['b120_kesfi']['taban'],
   'boyut': b119['b120_kesfi']['boyut'],
   'statik_crc': b119['b120_kesfi']['statik_crc'],
   'commit_denklem': b119['b120_kesfi']['commit_denklem'],
   'zincir_fark': b119['b120_kesfi']['zincir_fark'],
   'gap3_malzeme_kaniti': {
     'boyut': {'satir': 34051, 'eip': '0x1059f407',
               'ecx': gap3['malzeme']['boyut']['ECX'],
               'uyum': gap3['malzeme']['boyut']['ecx_uyum']},
     'crc': {'satir': 35750, 'eip': '0x106db47f',
             'ecx': gap3['malzeme']['crc']['ECX'],
             'uyum': gap3['malzeme']['crc']['ecx_uyum']},
     'taban': {'satir': 39223, 'eip': '0x105da89a',
               'ecx': gap3['malzeme']['taban']['ECX'],
               'uyum': gap3['malzeme']['taban']['ecx_uyum']},
   },
   'not': 'V430 testi — üçlü öngörü (yasa + denklem + zincir)',
 },
 'uretici_F': {
   'girdi_kanali': {
     'ecx': 'önceki bölgenin commit crc — TEK ETKİN dinamik girdi (f4: EAX kaydırması çıktıyı değiştirmedi)',
     'eax': 'taban[n] + boyut[n] (bölge son-işaretçisi, 4/4 TAM) — çıktıya ETKİSİZ (v429f4 kanıtı)',
   },
   'regpin_ampirik_kanali': {
     'mekanizma': 'V373_REGPIN=REG@insn=deger (motor eklentisi, prob 4/4 soy-korunmuş)',
     'kontrol_kosusu': 'v429f1 (doğal girdiler) → b118 tanımlayıcısı BİREBİR (0x353a · 0x66daaff7 · 0x107763e3)',
     'kanit': f1_dogru,
   },
   'statik_dinamik_ayrisim': {
     'statik': 'boyut[n+1] + crc[n+1] — girdi-bağımsız (yanlış crcde de malzemeleşiyor; Y361 öz-imza)',
     'dinamik': 'taban[n+1] = G(crc[n]) — tek girdi-bağımlı bileşen',
     'yanlis_crc_davranisi': 'taban malzeme yazması gerçekleşmiyor (geçerlilik kapısı — f2/f3/f5: ECX=0/bit0/bit30) · adres dizisi 1733/1733 özdeş, 38 değer farkı',
   },
   'bellek_izomorfizmi': {
     'yazma': '1736/1736 · okuma 1671/1671 · adres dizileri %100',
     'deger_farkli_yazma': 323,
     'malzeme_dizinleri': '1492 (boyut) · 1566 (crc) · 1726 (taban) — yuva 0x2f7b58',
   },
   'f_ornekleri': fornek,
   'f2f3_fark_yapisi': {
     'adet': len(f2f3),
     'yapi': 'girdi crc birebir kopyaları + yeniden hesaplanan doğal crc görünümü (0xc47251fc f2de) + türetilmiş bayt değerleri (0x86/0x97 ailesi)',
   },
 },
 'sing_disgovde': {
   'capraz_degismez': {
     'formul': 'EBX_yeni = EBX_eski ^ (EDI_yeni − EDI_eski)',
     'kanit': f"{degismez['toplam']['uyum']}/{degismez['toplam']['toplam']} %100 (9 add-site, iz #139,66M-141,31M)",
   },
   'dword_borusu': {
     'A1': 'ECX_final = 0x4fea55aa − fetched — 7 site, 552/552',
     'X2': 'ECX_final = (ror17(−fetched) − 1) ^ 0x271E77E2 — 2 site (0x10b6283d/0x10b79f82), 128/128',
     'cozum': f"{varyant['dagilim'].get('A1_ana', 0) + varyant['dagilim'].get('X2_istisna', 0)}/680 %100",
     'site_varyant_eslemesi': varyant['site_varyant'],
   },
   'bayt_borusu': 'AL_final = ((raw ^ BL_eski) ^ 0x48) − 1 · BL_yeni = BL_eski ^ AL_final (pencere #139765265)',
   'dissallastirilmis_model': 'scripts/v429_3h_sing_disgovde_modeli.py — öz-doğrulama 4/4 ✓',
   'y374_guncelleme': 'dword borusu VARYANTLI: A1 xor-YOK (not→addK→neg→dec→neg), X2 (neg→ror17→dec→xor 0x271E77E2)',
 },
 'kampanya': {
   'mob_3bayt': 'KAPANDI — shard-0 165/165 + shard-1 165/165 · hit 0 (negatif sonuç)',
   'sing_3bayt': f'shSürd-0 {n_sing}/1303 · hit 0 · beklenti ~3',
 },
 'kurtarma': 'Y380 — #3: modüller+DLL+izler → zincir kurtarma · prob 4/4 · v414k1 yeniden üretim birebir',
 'crack': 'YOK',
}
json.dump(BULGULAR, open(f'{DL}/v429_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)
print('v429_kritik_bulgular.json yazıldı')

# ---- 4) v429_tamamlanma_analizi.json ----
MOB, SING = 94.0, 82.0
GENEL = round(MOB * 0.6 + SING * 0.4, 1)
ANALIZ = {
 'tur': 'V429 tamamlanma analizi (Katman 2 — TAM-RE ağırlıklı, Y375 etiketi)',
 'katman_1_not': 'koruma/loader akış anlaşılırlığı: MOB ~%99,999+ · SING ~%99,3+ (V412 düzeyi, değişmedi)',
 'katman_2': {
   'MOB': {'V428': 93.0, 'V429': MOB,
           'kazanim': 'üretici F girdi kanalı çözüldü (REGPIN ampirik kanal + kontrol birebir) · statik/dinamik ayrışım (taban tek dinamik) · b119 üç-eksen + b120 keşfi · MOB 3-bayt kampanya kapanışı (negatif sonuç bilgi)'},
   'SING': {'V428': 80.5, 'V429': SING,
            'kazanim': 'dış-gövde TAM KAPALI FORM (680/680 çapraz değişmez + A1/X2 varyantları + bayt borusu) · dışsallaştırılmış model (çalışır kod, 4/4 öz-doğrulama)'},
   'GENEL': {'V428': 88.0, 'V429': GENEL, 'formul': 'MOB×0.6 + SING×0.4'},
 },
 'kalan_basliklar': [
   'payload (post-OEP) — ağırlık ~%23-20 (MOB) · ~%25-23 (SING)',
   'üretici G(crc,son)→taban tam kapalı formu (38-yazma çekirdeğinin cebiri)',
   'SING iç-çevrim handler semantiği (prolog sonrası faz)',
   'kampanya SING shard-0 kalan ~1090 birim (beklenti ~3 hit)',
   'orijinal dosya indirme (15. tur, 429 sürüyor)',
 ],
 'crack': 'YOK',
}
json.dump(ANALIZ, open(f'{DL}/v429_tamamlanma_analizi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f'v429_tamamlanma_analizi.json yazıldı — GENEL %{GENEL}')

# ---- 5) DURUM_RAPORU_V429.md ----
RAPOR = f"""# DURUM RAPORU — V429 ({__import__('time').strftime('%Y-%m-%d')})

## Turun Kanıtlanmış Başlıkları

### b119 ÜÇ EKSEN KESİN (V429-1 / Y376)
v429u1 (bütçe 101,15M, iz #100,5M'den — 650.000 satır Δ≠1=0):
- commit @#101.042.230 — denklem farkı **+0 TAM**
- crc 0x1de9e7e4 — **sıfır fark** → **YASA 119/119 · DENKLEM 39/39**
- **ZİNCİR +0 TAM** (100.506.091 + 39.494 = 100.545.585) — üç eksen
  birden kesin (ilk kez üçlü) · zincir 4/4 boşluk
- ÜÇÜNCÜ ikili-katman çapa: 4 olay-günlüğü çapası + ham-iz örtüşmesi
  **100.000/100.000 satır birebir** ([100,5M-100,6M] bandı)
- gövde **16.0000 talimat/bayt** (496.640/31.040)

### b120 KEŞFİ (üçlü öngörü — V430 testi)
@#101.081.724 · taban **0x10595fb2** · **42.737 bayt** · statik crc
**0x13668c46** · commit @#101.765.521 — denklem +0 · **zincir öngörüsü
de +0** (101.042.230 + 39.494 = 101.081.724 — BEŞİNCİ boşluk). GAP-3
malzeme sitelerinde üç bileşen ECX'te birebir doğrulandı.

### ÜRETİCİ F GİRDİ KANALI + AMPİRİK TERSİNE ÇEVİRME (V429-2 / Y377)
- **İki giriş-yazmacı, tek etkin girdi**: ECX = commit crc[n]
  (ETKİN) · EAX = taban[n]+boyut[n] (görünür ama ETKİSİZ — f4: +0x20
  kaydırma b118'i değiştirmedi) · taban+boyut özdeşliği 4/4 TAM
- **REGPIN ampirik kanalı** (motor eklentisi, soy-korunmuş prob 4/4):
  kontrol koşusu doğal girdilerle b118 tanımlayıcısını **BİREBİR**
  üretti — F(0x10624ffb, 0xc47251fc) = (0x107763e3, 0x353a, 0x66daaff7)
- **Statik/dinamik ayrışım**: boyut+crc girdi-bağımsız (yanlış crc'de
  bile malzemeleşiyor — Y361 öz-imza) · **taban tek dinamik bileşen**;
  yanlış crc → taban hiç malzemeleşmiyor (geçerlilik kapısı) ·
  f2↔f3: 1733/1733 adres özdeş, 38 değer farkı
- Bellek izomorfizmi: 1.736/1.736 yazma · 1.671/1.671 okuma ·
  malzeme dizinleri 1492/1566/1726 (yuva 0x2f7b58)

### SING DIŞ-GÖVDE KAPALI FORMU + MODEL (V429-3 / Y378)
- **Çapraz değişmez 680/680 %100**: EBX_yeni = EBX_eski ^ (ΔEDI) —
  dispatch eden ECX aynı zamanda anahtarı yuvarlıyor (iz-geniş, 9 site)
- **İki dword varyantı (site-mükemmel-eşlemeli)**:
  A1 (7 site, 552): `ECX_final = 0x4fea55aa − fetched`
  X2 (2 site, 128): `ECX_final = (ror17(−fetched) − 1) ^ 0x271E77E2`
- **Bayt borusu**: `AL = ((raw ^ BL) ^ 0x48) − 1 · BL ^= AL`
- **Dışsallaştırılmış model** (v429_3h_sing_disgovde_modeli.py):
  çalışır Python sınıfı, öz-doğrulama 4/4 ✓ — Y374 betimsel modeli
  koda dönüştü

### MOB 3-BAYT KAMPANYASI KAPANDI (V429-4 / Y379)
shard-0 165/165 + shard-1 165/165 · **hit 0** — 100 baytlık uzayda
3-bayt yama crack'e ulaşmıyor (negatif sonuç, kataloglandı). SING
kampanyası 206→{n_sing}/1303 sürüyor · hit 0 · beklenti ~3.

### Kurtarma #3 + v414k1 Yeniden Üretim (Y380)
Geri-dönüşüm pip modülleri + paketli DLL + izleri sildi → zincir
kurtarma (modüller + blob-sha DLL + pip) · **motor probu 4/4** ·
v414k1 izi deterministik yeniden üretildi (MessageBoxW @#128.141.565
birebir) — kampanya motoru yeniden üretimden besleniyor.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB 93,0→**94,0** · SING 80,5→**82,0** · GENEL 88,0→**%{GENEL}** ·
çatlak yok. (Katman 1 değişmedi: ~%99,999 / ~%99,3.)

## REGPIN Örnek Tablosu
| koşu | EAX | ECX | boyut | crc | taban | #yazma |
|---|---|---|---|---|---|---|
{f_satirlar()}
(Kontrol v429f1 = doğal girdiler → b118 birebir. f2/f3: yanlış crc →
boyut/crc statik malzemeleşir, taban malzemeleşmez.)
"""
with open(f'{DL}/DURUM_RAPORU_V429.md', 'w', encoding='utf-8') as f:
    f.write(RAPOR)
print('DURUM_RAPORU_V429.md yazıldı')
