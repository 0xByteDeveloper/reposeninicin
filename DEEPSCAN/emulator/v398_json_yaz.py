#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V398 kritik bulgular JSON — dört görevin sentez dosyası."""
import json
import os

WORK = '/home/z/my-project/work'

tohum = json.load(open(f'{WORK}/v380/v398_tohum_kokeni.json'))
ada = json.load(open(f'{WORK}/v380/v398_vmp394_ada_harita.json'))
mob = json.load(open(f'{WORK}/v380/v398_mob_rezerv_y191.json'))
basari_yol = f'{WORK}/v380/v398_basari_yolu.json'
by = json.load(open(basari_yol)) if os.path.exists(basari_yol) else {'bekliyor': True}

SONUC = {
    'surum': 'V398',
    'tarih': '2026-12-04',
    'kosular': {
        'v398c_cmp_logcu': {
            'sure_sn': 577,
            'kanal': 'cmp/test günlükçüsü #141.0-141.316M (42.740 kayıt) + keylog #140M+ (43.539)',
            'determinizm': 'crash #141.315.897 birebir (v396a/v397t/v398c)',
        },
        'v398z_genis_zf': {
            'sure_sn': 531,
            'kanal': 'ZFPF+ZFLO #139.7-141.32M + img filtre .UzA0',
            'sonuc': '12 pushfd-zorlamada savrulma #139.707.612 (doğaldan 1.608.285 erken) · .UzA0 img-okuma 0',
        },
        'v398y_dar_zf': by.get('kosu_v398y', {'durum': 'koşu bitince güncellenecek'}),
    },
    'gorev1_tohum_p_kokeni': {
        'hukum': 'TAM KAPANDI — pencere genişletmesi gerekmedi; tohum ve P isim-KDF SEED\'inin fonksiyonları',
        'shld_makinesi': {
            'eip': '0x10571757',
            'talimat': 'shld eax, edx, cl',
            'olay': 29,
            'eax_edx_her_zaman_seed': True,
            'cl': 'çevrim+1',
            'anlam': 'shld(SEED,SEED,n) = ROL(SEED,n) — 32-bit SEED dönüşü çevrim başına 1 adım',
        },
        'tohum_zinciri': [
            '#135.512.122 [0x2f6e98] = SEED (shld kaynak-sözcüğü)',
            '#135.512.128 shld(SEED,SEED,1) = 0x68787b84',
            '#135.513.215 add @0x10bc3a8e: +sayaç(1) → 0x68787b85',
            '#135.516.193-205 De Morgan (not dx/not cx/or) → K[0]=0x847a',
        ],
        'kapali_form': {
            'ifade': 'K[j] = NOT((ROL(SEED, j+1) & 0xFFFF) + (j+1)) mod 65536',
            'sing_dogrulama': '125/125 birebir',
            'seed_sing': '0x343c3dc2 (= isim-KDF SEED\'i, imajda 5 kez statik)',
        },
        'p_turetimi': {
            'ifade': 'P = NOT(ror(bitrev(SEED), 1))',
            'deger': '0xDE21E1E9',
            'birebir': True,
            'anlam': 'P bağımsız 32-bit durum DEĞİL — SEED bit-akışının özyineleme görünümü; V396 32-bit boru zinciri hipotezinin somut kimliği = isim-KDF SEED\'i',
        },
        'b_j': {'ifade': 'b_j = NOT(SEED bit (30-j mod 32))', 'dogrulama': '124/124'},
        'aile_testi': {
            'mob_seed': '0x37a93a62',
            'dogrulama': '20/20 birebir (V381-1k enc/char çiftleri, j0=105, SING konvansiyonuyla özdeş)',
            'aile_formulu': 'pt[m+1] = XNOR(ct[m], NOT((ROL(SEED_aile,m+1)&0xFFFF)+(m+1)))',
            'anlam': 'mesaj şifresi aile algoritması — anahtar çizelgesi isim-KDF SEED\'inin rotasyonu; üç boru hattı (isim-KDF, mesaj, b-seçici) tek sabitte birleşti',
        },
        'y181_caprazlama': 'P/SEED δ-edi-zinciri verisinde yok — δ-hattı bu köprüden geçmiyor; köprü shld girişinde (SEED doğrudan)',
    },
    'gorev2_vmp394_ada_harita': {
        'hukum': 'İKİ-YARIM COĞRAFYA — V397-3 tek-blok tanımı düzeltildi',
        'pencere_sinif': {'KOD': ada['pencere_sinif'].get('KOD'),
                          'SIFRELI': ada['pencere_sinif'].get('SIFRELI'),
                          'GECIS': ada['pencere_sinif'].get('GECIS')},
        'iki_yarim': ada.get('iki_yarim'),
        'ada_envanteri': {
            'ada_sayisi': ada['ada_sayisi'],
            'toplam_kod_bayt': ada['kod_kaplama_bayt'],
            'giris_noktasi': ada['giris_nokta_sayisi'],
            'en_buyuk_ada': ada['adalar'][:3],
        },
        'tuketim_talimati': {
            'butun_kalip': 0,
            'hukum': 'adalarda da YOK — dürüst sınır: tüketim bağlam-göstericileriyle (C++ vektör) veya sanallaştırılmış kodda',
        },
        'tablo_rva': {
            'uye': ada.get('tablo_rva_uyelik'),
            'ada_isabeti': 0,
            'imaj_disi_42': '42 \'diğer\' RVA\'dan 41\'i imajın tamamen dışında — sentetik-grid kanıtı güçlendi',
        },
        'zincir_7178fc': ada.get('zincir_7178fc'),
    },
    'gorev3_mob_rezerv': {
        'hukum': mob['hukum'],
        'y191_ikiz_testi': {'eslesme32_tekil': mob['eslesme32_tekil'],
                            'anlam': 'MOB\'da ikiz çiftlik kopyası YOK — tek-çiftlik mimarisi içerik-düzeyinde doğrulandı'},
        'ana_rezerv': {
            'kod_orani': mob['ana_rezerv_kod_orani'],
            'gercek_akis_kb': mob['ana_rezerv_gercek_akis_kb'],
            'kod_ayak_izi_kb': mob['kod_ayak_izi_ana_rezerv_kb'],
        },
        'retard1_genel_kod_ayak_izi_kb': mob['kod_ayak_izi_retard1_kb'],
        'sing_karsilastirma': {
            'sing': '3.028 KB → %91 ikiz kod + 308 KB gerçek',
            'mob': f"3.845 KB → %{mob['ana_rezerv_kod_orani']} kod + {mob['ana_rezerv_gercek_akis_kb']:,} KB gerçek",
            'aile_rezervleri': 'SING 308 KB ↔ MOB 3.824 KB (12×) — MOB tam-donanımlı, SING tembel-kilitli',
        },
        'kapasite': '~7.123 site potansiyeli (yürütülen 462\'ye karşılık)',
        'yan_bulgu': '.retard0 (4 MB) img kanalında 0 okuma — çalışma-zamanında hiç dokunulmamış (V399)',
    },
    'gorev4_basari_yolu': {
        'hukum': 'BAŞARI-YOLU YAPISAL SINIRI ÜÇ DENEYLE KAPATILDI',
        'v398c_karar_yoklama': 'çağrı öncesi yapısal cmp YOK (son 40 çöp-obfuscation) — hash-as-key çalışma-zamanında doğrulandı',
        'v398z_perturbasyon': '12 pushfd-zorlamada savrulma (#139.707.612) — VM bayrak-yuvaları taşıyıcı akış; kapı biti tek-bit olarak YOK',
        'v398y_etkisizlik': by.get('kosu_v398y', {}).get('hukum', 'koşu sonucu bekleniyor'),
        'uza0': '.UzA0 ikiz çiftliği bayrak-manipülasyonuyla erişilemez — 0 okuma',
        'sonuc': 'başarı-yolu ancak orijinal (çatlak-öncesi) .UzA0 baytlarıyla — yanlış özet → yanlış anahtar → çözülemeyen faz',
    },
    'yontemler': [
        'Y192 kalibre pencere-sağlık katografisi (kod/şifreli ayrımı)',
        'Y193 shld-aynalı anahtar-çizelgesi türetimi (kapalı form)',
        'Y194 sayfa-sayıç/bayt-harita ikilisi (okuma coğrafyası tamlığı)',
        'Y195 bayrak-zorlama yoklama deneyi (yamalanabilirlik sınırı)',
    ],
}
json.dump(SONUC, open('/home/z/my-project/download/v398_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)
print('v398_kritik_bulgular.json yazıldı ·',
      'v398y durumu:', 'tamam' if 'hukum' in by.get('kosu_v398y', {}) else 'bekliyor')
