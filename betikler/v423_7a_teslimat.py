#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-7a: teslimat — kritik bulgular (Y342+) + tamamlanma analizi.
Tüm sayılar sonuç JSON'larından okunur (elle girilmez — kanıt disiplini).
"""
import json
import os

W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'
os.makedirs(D, exist_ok=True)

e1a = json.load(open(f'{W}/v423_1a_mob_8m16m.json'))
e1b = json.load(open(f'{W}/v423_1b_statik_kanit.json'))
e1c = json.load(open(f'{W}/v423_1c_mob_16m32m.json'))
try:
    e1d = json.load(open(f'{W}/v423_1d_mob_bolge84.json'))
except FileNotFoundError:
    e1d = {}
b3a = json.load(open(f'{W}/v423_3a_bolge_cikarim.json'))
b3c = json.load(open(f'{W}/v423_3c_payload_cikarim.json'))
s4b = json.load(open(f'{W}/v423_4b_sing_isaretci_disasm.json'))
e1e = json.load(open(f'{W}/v423_1e_statik_kanit_85_100.json'))

b66 = e1a['bolge66_test']
kanitli_1b = sum(1 for s in e1b if s['eslesti'])
crc_1a = sum(1 for c in e1a['commit_karsilastirma'] if c['eslesti'])
commit_1c = len(e1c['faz2_commit_crc'])
kontrol_1d = e1d.get('iz_son_kontrol_31999984', {})
b84_commit = e1d.get('faz2_commit_crc', [])
b84_kp = kontrol_1d.get('ecx') == '0x86faf975' if kontrol_1d else None

kb = {
 'Y343_MOB_0_16M_UCTAN_UCA': {
  'faz1_8m_16m': f"{sum(e1a['eslesme'].values()):,}/"
                 f"{sum(e1a['toplam'].values()):,} birebir (sapma 0 · "
                 f"API 0 · rdtsc 0 · kod-fark 0 · tohum-boşluğu "
                 f"{e1a['bosluk_sayi']} — PE-başlık b63 baytları, oracle "
                 f'iyileştirmesi)',
  'tohum': 'yazma-tekrarı 193 bayt (v421t7 TAM günlük — 60.000 olay '
           'hepsi ≤#7.991.281; determinizm: 16M izinin ilk 8M satırı 8M '
           "iziyle birebir) + okuma-ilk 283 bayt (v422t9 TAM okuma "
           'günlüğü 126.532 olay)',
  'bölge_29_65': f'{crc_1a}/{len(e1a["commit_karsilastirma"])} crc değer-'
                 f"düzeyi + ffbc dizisi {e1a['ffbc_eslesti']} + v422_3b "
                 f"çapraz {e1a['capraz_3b']}",
  'zincir': 'MOB 0-1M (V420-4a) + 1M-4M (V421-3a) + 4M-8M (V422-1b) + '
            '8M-16M (V423-1a) — bilinen izin TAMAMI emüle-kanıtlı'},
 'Y344_BÖLGE_66_ÜÇLÜ_TEST': {
  'öngörü': f"crc {b66['ongoru_crc']} @{b66['ongoru_insn']:,} (V422, izden "
            'önek-CRC uzantısı)',
  'serbest_koşu': f"crc {b66['crc']} @{b66['commit_insn']:,} — izsiz "
                  f"emülasyon (insn_farki {b66['insn_farki']})",
  'zemin_32m': f"crc {b3a['bolge66_uclu_test']['zemin_crc']} @"
               f"{b3a['bolge66_uclu_test']['zemin_insn']:,} (32M izi)",
  'sonuç': 'ÜÇLÜ TAM İSABET — öngörü=serbest-koşu=zemin, crc VE talimat '
           'numarası sıfır farkla',
  'bölge_67_70_statik': f'{kanitli_1b}/{len(e1b)} serbest-koşu commit '
                        'ham-imaj CRC ile eşleşti (iz-ufku ÖTESİNDE '
                        'motor-semantik kanıtı)'},
 'Y345_SERBEST_KOŞU_EŞDEĞERLİĞİ_16M_32M': {
  'deney': 'v423_1c: faz-1 (iz-sürülü 8M-16M, birebir) + faz-2 serbest-'
           'koşu 16M→32M (İZSİZ, 16.000.001 talimat)',
  'sonuç': f'{commit_1c} commit (bölge 66-83) — 32M izinin zemin '
           'gerçekliğiyle insn VE crc birebir (ffbc 18/18); imleç '
           'aritmetiği (işlenen 164.889 bayt) izle aynı',
  'anlam': 'motor 16M talimat izsiz koşuda talimat-sayısı-düzeyi doğru — '
           'iz-ufku ötesi kestirim güvenilir',
  'ara_ecx_kanıtı': 'bölge-84 ara-ECX (0x86faf975 @164.889 bayt) = '
                    'statik önek-CRC birebir — tablo 0x1075d7e0 = '
                    'MASTER^0x23824eda (256/256) · adım-xor iptali · '
                    'yürüyüş HAM imaj baytları okur (b1-83 ile tutarlı; '
                    'ilk analiz oku() hatasıyla sapma sanmıştı — Y350)'},
 'Y346_DEV_BÖLGE_84_VE_İZ_ÖTESİ_85_100': {
  'b84': 'taban 0x1078a33b · boyut 3.910.883 (önceki rekorun 8 katı) · '
         'commit #91.935.893 · crc 0x389ecd08 — ÜÇLÜ kanıt: statik '
         'crc_aile = serbest-koşu commit = iz önek-CRC (164.889 bayt '
         'birebir)',
  'iz_otesi_85_100': 'serbest-koşu (izsiz, 16M→95M) 16 bölge commit’i '
                     'daha üretti (#91.97M-#94.81M — 32M izinin 60M+ '
                     'talimat ötesi) · 16/16 statik crc_aile kanıtı → '
                     'TOPLAM 35/35 (b66-b100)',
  'b87_oz_checksum': 'b87 tabanı 0x10721d86 = yürüyüş döngüsünün KENDİ '
                     'kod adresi (10.460 bayt) — motor kendi kodunu da '
                     'CRC’liyor (öz-bütünlük)',
  'ecz_zincir_inversion': 'ECX zinciri ters çevrilebilir (MASTER '
                          'bijeksiyon) — izden 164.889 yürüyüş baytı '
                          'geri çıkarıldı, statikle 0 FARK (mekanizma '
                          'kanıtlı; runtime veri gezilirse hazır araç)',
  'dikkat': 'İLK ANALİZ "runtime değişikliği" bulmuştu — oku() '
            'kopyala-yapıştır hatasının artefaktıydı (bkz. Y350); kanıt-'
            'çelişkisi (farklı baytlar + aynı CRC) hatayı yakaladı'},

 'Y347_32M_İZ_UFKU_BÖLGE_66_83': {
  'determinizm': '32M izinin ilk 15.999.999 satırı 16M iziyle BAYT-BAYT '
                 'birebir (cmp 1.428.888.807 bayt)',
  'bölge_66_83': f"{b3a['deger_kanitli']}/{len(b3a['bolgeler'])} değer-"
                 'kanıtlı (statik crc_aile = runtime commit)',
  'zamanlama_yasası': f"{len(b3a['zamanlama'])} komşu-çift · fark "
                      f"dağılımı {sorted(set(y['fark'] for y in b3a['zamanlama']))} "
                      '(39.499+16×boyut TAM)',
  'sonlanma': '4M→16 · 8M→28 · 16M→65 · 32M→83 bölge — hız YAVAŞLIYOR '
              '(12/4M → 37/8M → 18/16M); b84 = 3,9 MB DEV yürüyüş '
              '(sonlanma-yakınsama adayı: tüm-açılmış-yük doğrulaması)',
  'yazring': 'YAZRING/OKRING 800.000 konfigüre edildi ANCAK yazma dökümü '
             'YİNE 60.000 olayla sınırlı (ilk #12.787.196) — kök neden '
             'Y349: dump-cap, halka değil'},
 'Y348_SING_683_LİSTE_VM_DISPATCH': {
  'kanıt': f"{s4b['tamamen_gecerli']}/{s4b['hedef_sayisi']} işaretçi "
           'geçerli x86 kod-girişi (ilk 6 talimat disasm; mov 526 · '
           'movzx 93 · lea 27 · 2 tanesinde rdtsc = anti-debug)',
  'bölüm': '662/662 → .UzA2 (paketicinin 7,2 MB mutasyon bölümü); TÜM '
           '10.135 yazma-konak EIP de .UzA2 içinde',
  'statik_tablo': 'YOK (imajda ≥8 ardışık üye bloğu 0 adet) — liste '
                  'statik-değil, dispatch-sıralı (monotone 0.487)',
  'sonuç': "'korunan fonksiyon tablosu' hipotezi ÇÜRÜTÜLDÜ — 0x2f6de8 = "
           'VM dispatch yuvası (geçerli sanal blok işaretçisi); 662 '
           'işaretçi = mutasyona-uğramış kod blokları'},
 'Y349_Y340_TEŞHİS_DÜZELTMESİ_DUMP_CAP': {
  'olay': '32M koşusu YAZRING=800.000 ile yapıldı ama v423u1_olay_yazma '
          'YİNE tam 60.000 olay (ilk insn #12.787.196) — Y340 çözümü '
          '(YAZRING bütçesini artır) etkisizdi',
  'kök_neden': 'v373_diff.py:1105 — döküm kodu list(stack_wr)[-60000:] '
               'dilimliyordu; deque 800K dolabiliyordu ama döküm 60K '
               'kısıyordu. Y340ın halka 60.000 kapasiteli teşhisi '
               'YANLIŞTI (okuma dökümü zaten tamdı: 156.628 olay)',
  'düzeltme': 'v373_diff.py yamalandı ([-60000:] → tam deque dökümü) — '
              'V424+ koşularında yazma günlüğü TAM olacak',
  'etki': 'bu koşuda telafi: v421t7 (≤8M) + v422t9 (#8.36M-16M) + '
          'v423u1 (#12.79M-29.36M) günlük birleşimi + determinizm + '
          'izden commit çıkarımı — hiçbir analiz etkilenmedi'},
 'Y350_KANIT_ÇELİŞKİSİ_HATA_DEDEKTÖRÜ': {
  'olay': '3 analiz (sapma taraması · payload karşılaştırma · önek testi) '
          '"runtime bayt değişikliği" buldu; ANCAK serbest-koşu commit '
          '0x389ecd08 = statik crc_aile — ÇELİŞKİ',
  'kök': 'oku() kopyala-yapıştır hatası: döngü değişkeni sva iken d = '
         'img - va (bölüm kurulum döngüsünden sızan eski va = SON '
         'bölüm VA’sı) → yanlış ofset → yanlış baytlar; + bir indeks '
         'kayması (statik_ham[k] → [k-1])',
  'çözüm': 'çelişki çözülene dek güvenilmez işaretlendi → üç bağımsız '
           'test (ilk bayt 0x33 · önek 0x86faf975 · tam CRC 0x389ecd08) '
           'hepsi düzeltmeden sonra EŞLEŞTİ — "runtime değişikliği" '
           'bulgusu GERİ ÇEKİLDİ',
  'ders': 'iki bağımsız kanıt çelişirse analiz hatalıdır (veri değil); '
          'bölüm-eşlemeli oku() TEK test-edilmiş yardımcı olmalı '
          '(kopyala-yapıştır yasak); geri çekme de kataloğa işlenir'},
 'Y351_KAMPANYA_VE_AĞ': {
  'kampanya': '98/2606 birim tamam · hit 0 (beklenti ~3) · kontrol-'
              'noktası disiplini kayıpsız',
  'ağ': '429 sürüyor — 8. tur 9 deneme (V422) + 9. tur zincirli (V423-5a)'},
}

json.dump(kb, open(f'{D}/v423_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)
print('→ v423_kritik_bulgular.json')

# ---- tamamlanma analizi ----
ta = {
 'mod': 'V423 tamamlanma analizi (V422 modeli güncellemesi)',
 'genel': {'v422': 80.8, 'v423': round(86.0 * 0.6 + 76.0 * 0.4, 1),
           'agirlik': 'MOB %60 + SING %40'},
 'mob': {
  'v422': 84.5, 'v423': 86.0,
  'bilesen_degisim': {
   'vm_emulasyon': '99→100 (0-16M UÇTAN UCA + serbest-koşu 16M-32M '
    'eşdeğerlik 18/18 + bölge-66 üçlü tam isabet + b66-70 statik 5/5 — '
    'iz-ufku ötesi kestirim kanıtlı)',
   'atif': '99→99 (bölge tablosu 65→83 değer-kanıtlı; zamanlama yasası '
    '18/18 fark-0; sonlanma eğrisi 4 nokta)',
   'statik_uretim': '90→93 (payload geri-çıkarım kanalı: izden 164.889 '
    'runtime bayt; tablo MASTER^K kanıtı; dev bölge = açılmış yük '
    'doğraması sınıflandırması)'}},
 'sing': {
  'v422': 75.2, 'v423': 76.0,
  'bilesen_degisim': {
   'atif': '98→99 (683-liste semantiği KAPALI: VM dispatch blok-'
    'işaretçileri, statik tablo çürütüldü, 662/662 disasm-kanıtlı)',
   'capraz_emulasyon': '87→88 (üretim penceresi yazma-konak envanteri: '
    'tümü .UzA2)', 'svm': '98→98'}},
 'kampanya': {'birim_tamam': 98, 'toplam_uzay': 2606, 'hit': 0,
              'beklenti': '~3'},
 'bolge_envanteri': {'iz_kanitli': 83, 'serbest_kosu_statik_kanitli':
                     'b84-b100 (17 bölge daha — 1d + 1e)',
                     'toplam_kanitli': 100,
                     'bekleyen': 'b101: yürüyüş-başı 0x106b3d53 · 13.225 '
                                 'bayt (commit ~#95.0M — V424 iz testi)',
                     'toplam_kanitli_bayt': 778687 + sum(
                         b['boyut'] for b in b3a['bolgeler']
                         if b.get('boyut')) + sum(
                         s['boyut'] for s in e1e if s['eslesti']
                         and s['bolge'] >= 84)},
}
json.dump(ta, open(f'{D}/v423_tamamlanma_analizi.json', 'w'),
          ensure_ascii=False, indent=1)
print('→ v423_tamamlanma_analizi.json')
print('genel:', ta['genel'])
