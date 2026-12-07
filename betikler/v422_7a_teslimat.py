#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V422-7a: kritik bulgular + tamamlanma analizi JSON'ları."""
import json

W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'

# ---- kritik bulgular ----
kb = {
 'Y337_MOB_4M_8M_EMULASYON_KAPALI': {
  'sonuc': '4M-8M: 3.999.999/3.999.999 birebir · çözümsüz sapma 0',
  'segmentler': '8×500k segmentin tamamı %100',
  'api_rdtsc_fs_bosluk': '0/0/0/0',
  'bölge_17_28_commit': '12/12 crc + 12/12 ffbc — değer VE talimat düzeyinde',
  'moh_kapanis': 'MOB 0-8M emülasyonu UÇTAN UCA: 0-1M (V420-4a) + 1M-4M '
                 '(V421-3a) + 4M-8M (V422-1b) = 8M/8M, çözümsüz sapma 0',
  'fetch_kanali_dogrulama': '0x10be804f: statik 0xc8 · fetch 0x09 · veri 0xc8 '
   '(bölge-20 yürüyüşü izdeki ESI=0xc8 @#5.043.504) — V418-#9 kod-fark değil '
   'FETCH-KANALI DEŞİFREMESİ; overlay fetch-only düzeltmesiyle sapma 0',
  'veri_kanali_anlami': 'bölge CRC yürüyüşleri HAM (deşifresiz) imaj üzerinden '
   'hesaplanıyor — statik hesap = runtime commit eşleşmesinin açıklaması'},
 'Y338_M1_MOTOR_TALIMAT_SEMANTIGI': {
  'maskeli_faz': 'döngü-B: (ecx>>8) ^ TABLO_M[idx] → MASKELİ ara değer; '
   'xor ecx,0x23824eda → maskesiz (standart) değer',
  'kanıt': '8M-sonu ECX=0x952f3d06 = crc_raw[0:545] ^ 0x23824eda (545. '
   'iterasyon maskeli faza kesildi); #7.999.984 ECX=0xcb5ee112 = '
   'crc_raw[0:544] birebir',
  'final_not': 'commit yazımı ~ECX (final ^FF): bölge-17 crc_aile = '
   '0x84b1e915 = kanıt; crc_raw=0x7b4e16ea',
  'formul': 'CRC-32 init=0 final=^FF (V411); zlib.crc32 KULLANILMAZ '
   '(init=0xFFFFFFFF farklı değer üretir — V422 dersi)'},
 'Y339_16M_IZ_UFKU_BOLGE_29_ONGORU_TESTI': {
  'kosu': 'v422t9: 15.999.999 satır · çökme yok · 175 sn (8M koşusu ile '
   'ilk 7.999.999 satır BİREBİR — determinizm kanıtı)',
  'bölge_29_öngörü': 'V421 kaydı: crc 0x3032dad5 @~#8.133.785',
  'bölge_29_sonuç': 'crc 0x3032dad5 @#8.133.784 BİREBİR (yazma-kancası +1 '
   'geleneğiyle insn da tam isabet) — öngörü-kapı GEÇTİ',
  'bölge_30_65_keşfi': '36 yeni bölge · 36/36 değer-kanıtı (statik '
   'crc_aile = runtime commit)',
  'b63_özelliği': 'PE-başlık bölgesinde 32 bayt (taban 0x100000b8) — '
   'bölüm-eşlemeli okuyucular başlığı kaçırır; dosya-başı okuması gerekir',
  'bölge_1_65_toplam': '778.687 bayt · 65/65 değer-kanıtlı',
  'yasa_doğrulama': 'komşu-commit aralığı = 39.499+16×boyut (b29→b30: '
   '72.299 = 39.499+16×2050 ✓); yürüyüş-başı→commit = 16×boyut+~5'},
 'Y340_YAZMA_HALKASI_RING_DERSİ': {
  'bulgu': 'YAZRING=800000 → 60.000 kayıt kapasitesi; 16M koşusunda döndü — '
   '0-8.36M yazmaları sessizce kayboldu (8M koşusunda 60.000 yazma tam '
   'sınırdı, koşu bitince tam set göründü)',
  'telafi': 'iz-birebir determinizm + previous-line deseni (önceki satır '
   'EIP 0x106141e9 ise şu anki satır ECX=commit) — ring kaybına rağmen '
   '65 commitin tamamı izden çıkarıldı',
  'ders': 'uzun koşularda halka bütçesi iz uzunluğuyla ölçeklenmeli; '
   'kayıp durumunda iz bağımsız kanıt kaynağıdır'},
 'Y341_SING_BÖLGE_FAZ_AYNASI': {
  'sonuç': "SING'de MOB'un bölge-CRC mimarisi YOK (0x2f7b58'e 0 yazma · "
   "MOB commit EIP'leri 0 kez)",
  'sing_üretim_penceresi': '#139.66M-141.31M (kapıya 1.65M kala): 0x2f6de8 '
   'işaretçi akışı 10.135 yazma · 683 benzersiz değer (662 imaj-içi veri '
   'işaretçisi) · medyan 53 talimat aralıkla liste gezme',
  'durum_hücreleri': '0x2f6e96/9a/9c ← 0x43→0xffbc→0x82 (3 tekil imza; '
   "MOB'un ffbc sabiti SING'de de var ama tekil)",
  'kesişim': '662 işaretçiden yalnız 61''i MOB bölgelerine düşer (%9) — iki '
   'katmanın kapsamları büyük ölçüde ayrık'},
 'Y342_KAMPANYA_VE_AĞ': {
  'kampanya': 's0: 50 birim · s1: 48 birim · hit 0 (beklenti ~3) · canavar '
   'birimler (46-84 dk) sürüyor · kontrol noktası disiplini 2 gerçek '
   'geri-dönüşümde kayıpsız kanıtlandı',
  'ağ': '429 sürüyor — 8. tur deneme 3 (169 bayt gövde)'},
}
json.dump(kb, open(f'{D}/v422_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)
print('→ v422_kritik_bulgular.json')

# ---- tamamlanma analizi ----
ta = {
 'mod': 'V422 tamamlanma analizi (V421 modeli güncellemesi)',
 'genel': {'v421': 79.6, 'v422': 80.8, 'agirlik': 'MOB %60 + SING %40'},
 'mob': {
  'v421': 83.0, 'v422': 84.5,
  'bilesen_degisim': {
   'vm_emulasyon': '98→99 (4M-8M KAPALI: 3.999.999/3.999.999 sapma 0; '
    'MOB 0-8M uçtan uca — bilinen iz 0-16M, emüle kanıtlı 0-8M)',
   'atif': '98→99 (bölge tablosu 1-65 TAM değer-düzeyi: 65/65 statik=runtime; '
    'bölge-29 öngörü testi BİREBİR; tiling sıfır-örtüşme)',
   'statik_uretim': '89→90 (M1 talimat-düzeyi semantik: maskeli/maskesiz faz '
    'izle birebir; final=^FF commit noktası; fetch-kanalı deşifreme)'}
 },
 'sing': {
  'v421': 74.6, 'v422': 75.2,
  'bilesen_degisim': {
   'atif': '98→99 (bölge-faz aynası KAPALI: MOB bölge mimarisi SING''de yok; '
    'üretim penceresi karakterize — 683 işaretçilik liste + durum imzaları)',
   'capraz_emulasyon': '87→87', 'svm': '98→98'}
 },
 'kampanya': {'birim': 98, 'hit': 0, 'beklenti': '~3',
  'motor': '2D (2 shard, kontrol-noktalı)'},
 'bolge_envanteri': {'bilinen': 65, 'deger_kanitli': 65,
  'toplam_bayt': 778687,
  'not': 'bölge 1-65 tümü değer-kanıtlı; 16M koşusu bölge-65 commitinden '
   'sonra bölge-66 yürüyüşü ortasında kesildi (V423 testi)'},
}
json.dump(ta, open(f'{D}/v422_tamamlanma_analizi.json', 'w'),
          ensure_ascii=False, indent=1)
print('→ v422_tamamlanma_analizi.json')
